"""`Normalizer`: which rules run, set up once and used on many texts.

It holds the whole configuration: the passes, the lexicons and word lists, and
the rules that are switched off. The public functions (`normalize`,
`find_matches`, `lookup`, `fix_particles`, ...) each build one and call it, so
they all read their arguments the same way.
"""

from __future__ import annotations

import os
from collections.abc import Iterable, Mapping
from functools import partial

from boortho.canonical import canonicalize
from boortho.changelog import SUGGESTED, ChangeRecord
from boortho.grammar import grammar_proposals
from boortho.homophones import SpellingModel, homophone_proposals
from boortho.lexicon import LexiconPath, lexicons_for, load_lexicon
from boortho.lexicon_format import as_paths, strip_tsheg
from boortho.matching import Matcher, segmenter_provider
from boortho.old_tibetan import OLD_TIBETAN_RULES, OldTibetanRule, rewritten
from boortho.lookalikes import SyllableModel, lookalike_proposals
from boortho.order import (
    DEFAULT_TYPES,
    GRAMMAR,
    HOMOPHONE,
    LOOKALIKE,
    OLD_TIBETAN,
    PARALLEL,
    PARTICLE,
    REPLACEMENT_TYPES,
    TSHEGS,
    VISARGA,
    in_pass_order,
)
from boortho.origins import OriginMap
from boortho.parallels import Passages, parallel_proposals
from boortho.particles import ParticleLists, Swap, find_swaps, resolve_groups
from boortho.passes import (
    Proposal,
    Round,
    find_entries,
    lexicon_proposals,
    rewrite,
    syllable_proposals,
)
from boortho.results import (
    LookupMatch,
    LookupResult,
    NormalizationResult,
    ParticleEdit,
    TextMatch,
)
from boortho.segment import Segmenter
from boortho.tshegs import TshegModel, tsheg_proposals
from boortho.visarga import visarga_proposals
from boortho.word_lists import (
    DA_DRAG,
    FINAL_SA,
    FIXED_EXPRESSIONS,
    VISARGA_WORDS,
    check_names,
    word_list,
)

Paths = LexiconPath | Iterable[LexiconPath]


class Normalizer:
    """BoOrtho with one configuration.

    `types` are the passes to run (a name or several); whatever order they are
    given in, they run in `boortho.PASS_ORDER`.

    `lexicons` maps a type to the user's own lexicon file or files, which
    extend the bundled lexicon (on a clash of source the last one wins), or are
    used alone when `replace` is set. `word_lists` does the same for the lists
    named in `boortho.word_lists`. Every file given is loaded, even for a pass
    that does not run, so a missing or broken file is always an error.

    `disable` are the ids of rules to switch off. An id that names no rule of
    this configuration is a ValueError, unless it is that of a retired rule.

    `segmenter` finds words (see `boortho.segment`); when it is left out the
    default backend is built the first time a rule needs one. `groups` and
    `protect` belong to the particle pass: see `boortho.fix_particles`.

    `spelling_model` is what the homophone pass asks (see `boortho.homophones`);
    when it is left out, the default one is loaded the first time that pass runs.
    `tsheg_model` is the same for the tsheg pass (see `boortho.tshegs`).

    `syllable_model` is the same for the look-alike pass (see `boortho.lookalikes`).

    `passages` is what the parallel pass compares the text with: an index of your own
    corpus, or its directory (see `boortho.passage_index`). That pass has no default
    and needs it.

    `from_ocr` says that the text comes out of OCR. The tsheg pass then applies the
    changes it is sure of, instead of only suggesting them.
    """

    def __init__(
        self,
        types: str | Iterable[str] = DEFAULT_TYPES,
        lexicons: Mapping[str, Paths] | None = None,
        replace: bool = False,
        segmenter: Segmenter | None = None,
        *,
        disable: Iterable[str] = (),
        word_lists: Mapping[str, Paths] | None = None,
        groups: Iterable[str] | None = None,
        protect: bool = False,
        spelling_model: SpellingModel | None = None,
        tsheg_model: TshegModel | None = None,
        from_ocr: bool = False,
        syllable_model: SyllableModel | None = None,
        passages: Passages | str | os.PathLike[str] | None = None,
    ) -> None:
        self.types = in_pass_order(types)
        self._segmenter = segmenter
        self._spelling_model = spelling_model
        self._tsheg_model = tsheg_model
        self._from_ocr = from_ocr
        self._syllable_model = syllable_model
        self._passages = self._open_passages(passages)
        self._protect = protect
        self._groups = resolve_groups(groups)
        self._disabled = frozenset([disable] if isinstance(disable, str) else disable)

        lexicons = dict(lexicons or {})
        for name in lexicons:
            if name not in REPLACEMENT_TYPES:
                raise ValueError(f"unknown replacement type: {name!r}")
        self._matchers: dict[str, Matcher] = {}  # in pass order
        user_ids: set[str] = set()
        for name in REPLACEMENT_TYPES:
            if name in self.types:
                loaded = lexicons_for(name, lexicons.get(name), replace)
                entries = [entry for lexicon in loaded for entry in lexicon.entries]
                user_ids.update(entry.id for entry in entries)
                self._matchers[name] = Matcher(entries, self._disabled)
            else:
                for path in as_paths(lexicons.get(name)):
                    user_ids.update(entry.id for entry in load_lexicon(path).entries)
        self._check_disabled(user_ids)

        word_lists = dict(word_lists or {})
        check_names(word_lists)
        self._particle_lists = ParticleLists(
            da_drag=word_list(DA_DRAG, word_lists.get(DA_DRAG), replace),
            fixed_expressions=word_list(
                FIXED_EXPRESSIONS, word_lists.get(FIXED_EXPRESSIONS), replace
            ),
        )

        self._final_sa = word_list(FINAL_SA, word_lists.get(FINAL_SA), replace)
        self._visarga_words = word_list(
            VISARGA_WORDS, word_lists.get(VISARGA_WORDS), replace
        )

    def _check_disabled(self, known: set[str]) -> None:
        unknown = self._disabled - known
        if unknown:
            from boortho.catalogue import all_ids

            unknown -= all_ids()
        if unknown:
            raise ValueError(f"unknown rule id: {', '.join(sorted(unknown))}")

    def normalize(self, text: str) -> NormalizationResult:
        """Run the passes on `text`, each on what the pass before it wrote."""
        change_log: list[ChangeRecord] = []
        origins = OriginMap(len(text))
        rounds = [(name, run) for name in self.types for run in self._rounds(name)]
        for name, run in rounds:
            proposals = run(text)
            first_id = len(change_log) + 1
            edits = [p.edit(first_id + i) for i, p in enumerate(proposals)]
            for edit, proposal, origin in zip(edits, proposals, origins.apply(edits)):
                change_log.append(proposal.change_record(edit.record_id, origin, name))
            text = rewrite(text, proposals)
        return NormalizationResult(text, change_log)

    def _rounds(self, name: str) -> list[Round]:
        """What one pass runs, in order: the coded rules, then the lexicon."""
        if name == VISARGA:
            return [
                partial(
                    visarga_proposals,
                    words=self._visarga_words,
                    disabled=self._disabled,
                )
            ]
        if name == PARTICLE:
            return [self._particle_proposals]
        if name == HOMOPHONE:
            return [self._homophone_proposals]
        if name == TSHEGS:
            return [self._tsheg_proposals]
        if name == PARALLEL:
            return [self._parallel_proposals]
        if name == GRAMMAR:
            return [partial(grammar_proposals, disabled=self._disabled)]
        if name == LOOKALIKE:
            return [self._lookalike_proposals]
        rounds: list[Round] = [
            partial(syllable_proposals, rule=rule, final_sa=self._final_sa)
            for rule in self._coded_rules(name)
        ]
        lexicon = partial(
            lexicon_proposals,
            matcher=self._matchers[name],
            segmenter=segmenter_provider(self._segmenter),
            gated=name != OLD_TIBETAN,
            fixed=self._particle_lists.fixed_expressions,
        )
        return [*rounds, lexicon]

    def _coded_rules(self, name: str) -> list[OldTibetanRule]:
        if name != OLD_TIBETAN:
            return []
        return [rule for rule in OLD_TIBETAN_RULES if rule.id not in self._disabled]

    def _tsheg_proposals(self, text: str) -> list[Proposal]:
        if self._tsheg_model is None:
            from boortho.tsheg_model import load

            self._tsheg_model = load()
        return tsheg_proposals(text, self._tsheg_model, self._disabled, self._from_ocr)

    def _open_passages(
        self, passages: Passages | str | os.PathLike[str] | None
    ) -> Passages | None:
        if PARALLEL not in self.types:
            return None
        if passages is None:
            raise ValueError(
                "the parallel pass needs `passages`: an index of the texts to compare "
                "with, made by `boortho index`"
            )
        if isinstance(passages, (str, os.PathLike)):
            from boortho.passage_index import PassageIndex

            return PassageIndex(passages)
        return passages

    def _parallel_proposals(self, text: str) -> list[Proposal]:
        assert self._passages is not None  # _open_passages saw to it
        return parallel_proposals(text, self._passages, self._disabled)

    def _lookalike_proposals(self, text: str) -> list[Proposal]:
        if self._syllable_model is None:
            from boortho.lookalike_model import load

            self._syllable_model = load()
        return lookalike_proposals(text, self._syllable_model, self._disabled)

    def _homophone_proposals(self, text: str) -> list[Proposal]:
        if self._spelling_model is None:
            from boortho.homophone_model import load

            self._spelling_model = load()
        return homophone_proposals(text, self._spelling_model, self._disabled)

    def _particle_proposals(self, text: str) -> list[Proposal]:
        return [
            Proposal(s.start, s.end, s.found, s.expected, s.status, s.rule)
            for s in self._swaps(text)
        ]

    def _swaps(self, text: str) -> list[Swap]:
        return find_swaps(
            text,
            self._segmenter,
            self._groups,
            self._protect,
            self._particle_lists,
            self._disabled,
        )

    def find_matches(self, text: str) -> list[TextMatch]:
        """What the passes that have a lexicon recognize in `text` as it stands,
        ordered by position, then in pass order."""
        provider = segmenter_provider(self._segmenter)
        matches = [
            TextMatch(
                replacement_type=name,
                target=proposal.target,
                ambiguous=proposal.status == SUGGESTED,
                entry=proposal.rule,
                reference=rule.reference,
                note=rule.note,
                start=proposal.start,
                end=proposal.end,
                source=proposal.source,
                applicable=True,
            )
            for name in self._matchers
            for rule in self._coded_rules(name)
            for proposal in syllable_proposals(text, rule, self._final_sa)
        ]
        matches += [
            TextMatch(
                replacement_type=name,
                target=match.entry.target,
                ambiguous=match.entry.ambiguous,
                entry=match.entry.ref,
                reference=match.entry.reference,
                note=match.entry.note,
                start=match.start,
                end=match.end,
                source=match.source,
                applicable=match.applicable,
            )
            for name, matcher in self._matchers.items()
            for match in find_entries(
                text,
                matcher,
                provider,
                name != OLD_TIBETAN,
                self._particle_lists.fixed_expressions,
            )
        ]
        order = {name: i for i, name in enumerate(self._matchers)}
        return sorted(matches, key=lambda m: (m.start, order[m.replacement_type]))

    def lookup(self, form: str) -> LookupResult:
        """What the passes that have a lexicon make of `form` as a whole."""
        syllable = canonicalize(strip_tsheg(form))
        matches = [
            LookupMatch(
                replacement_type=name,
                target=target,
                ambiguous=rule.status == SUGGESTED,
                entry=rule.ref,
                reference=rule.reference,
                note=rule.note,
            )
            for name in self._matchers
            for rule in self._coded_rules(name)
            if (target := rewritten(rule, syllable, self._final_sa)) is not None
        ]
        matches += [
            LookupMatch(
                replacement_type=name,
                target=entry.target,
                ambiguous=entry.ambiguous,
                entry=entry.ref,
                reference=entry.reference,
                note=entry.note,
            )
            for name, matcher in self._matchers.items()
            if (entry := matcher.entry_for(form)) is not None
        ]
        order = {name: i for i, name in enumerate(self._matchers)}
        matches.sort(key=lambda m: order[m.replacement_type])
        return LookupResult(in_set=bool(matches), matches=matches)

    def particle_edits(self, text: str) -> list[ParticleEdit]:
        """What the particle pass proposes on `text` as it stands."""
        return [
            ParticleEdit(
                s.start, s.end, s.found, s.expected, s.rule.group, s.status, s.rule.id
            )
            for s in self._swaps(text)
        ]
