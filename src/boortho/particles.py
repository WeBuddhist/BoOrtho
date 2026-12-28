"""Particle fixing: the apply engine. Replacement only.

A particle is swapped for the form the final letter of the syllable before it calls for. The rules
are in `rules.py`, each with a persistent id; this module applies them.

    genitive   ཀྱི གྱི གི and ཀྱིས གྱིས གིས    ག ང -> གི;  ད བ ས -> ཀྱི;  ན མ ར ལ -> གྱི;  a vowel sign -> ཡི
    quote      ཅེས ཞེས                         ག ད -> ཅེས;  ང ན མ ར ས -> ཞེས  (suggested: བ -> ཅེས)
    inclusive  ཀྱང ཡང                          ག -> ཀྱང;  ང མ -> ཡང;  གྱང after any letter
    ending     གོ ངོ དོ ནོ བོ མོ རོ ལོ སོ       the form that repeats the letter, last syllable before a shad
    question   ནམ དམ སམ (also looks for འམ གམ ཏམ)   ན -> ནམ;  ད -> དམ;  ས -> སམ
    ladon      དུ ཏུ (and སུ after ས)           ག བ -> ཏུ;  ང ད ན ར ལ མ -> དུ;  ས -> སུ
    connective ཏེ སྟེ (དེ)                      ས ན ར ལ -> ཏེ;  ང ག བ -> སྟེ  (suggested: ད -> དེ)
    converb    ཅིང ཤིང                          ས -> ཤིང;  ད ག བ -> ཅིང
    indefinite ཅིག ཞིག ཤིག                       ད -> ཅིག;  མ -> ཞིག

Guarantees:
  * Replacement only: an existing particle is swapped, a particle is never inserted or deleted,
    and nothing else in the text changes.
  * Ambiguous particles (ལ དུ ཏུ ར, single letters) are left to the model.
  * A syllable of one letter ("ང་", "ག་", "མ་") has no suffix, so it never decides the form.
  * Anything overlapping a fixed expression (the `fixed-expressions` word list) is left alone.

A particle is only touched when the segmenter tags it as a standalone particle (pos PART) that
directly follows a word token in the same chunk, so a syllable that belongs to a longer word (a
name, དུ་མ་, ཤིན་ཏུ་) is never mistaken for the particle. The segmenter is BoOrtho's own
(`boortho.segment`): inject any `TaggedSegmenter`, or leave it out for the default backend
(botok-rs, else python-botok). With no backend importable `SegmenterUnavailableError` is raised;
there is no silent fallback.

Provenance: absorbed from the `tibetan-particles` package of buda-base/BoSpell
(packages/tibetan-particles), commit 76eb6ef7e68d4f523a806a7357c837a4b5991c22
("Add corpus-learned particle exceptions and the optimized byT5 tooling"). The rules (rules.py),
protection layer (protect.py) and data/ambiguous.json are ported unchanged; this module is the
apply engine with its own segmenter (segment.py), its string-rule path and its CLI removed.
Upstream is MIT licensed, as is BoOrtho (see the LICENSE file).
"""
from __future__ import annotations

import json
import re
from collections import namedtuple
from collections.abc import Collection
from dataclasses import dataclass, replace
from importlib import resources
from typing import Iterable

from boortho.changelog import APPLIED, SUGGESTED, RuleRef
from boortho.protect import protected_spans
from boortho.rules import (
    AGENTIVE, DA_DRAG, DEFAULT_GROUPS, GROUP_SPECS, GROUPS, OLD_INCLUSIVE, SAFE_WHITELIST,
)
from boortho.segment import Segmenter, TaggedSegmenter, Token, default_segmenter

TSHEG = "་"

Edit = namedtuple("Edit", "start end found expected")
Report = namedtuple("Report", "text applied skipped")


@dataclass(frozen=True)
class ParticleLists:
    """The word lists the particle rules consult (see `boortho.word_lists`)."""

    da_drag: Collection[str] = DA_DRAG
    fixed_expressions: Collection[str] = SAFE_WHITELIST


@dataclass(frozen=True)
class Swap:
    """One swap a rule wants: `text[start:end]` reads `found`, the rule wants `expected`."""

    start: int
    end: int
    found: str
    expected: str
    rule: RuleRef
    status: str = APPLIED


def _load_ambiguous():
    """Syllables after which a particle form varies in real text, learned from BoCorpus.
    The second-suffix-ད syllables are handled in rules.py (DA_DRAG). Missing file = empty."""
    try:
        raw = (resources.files("boortho") / "data" / "ambiguous.json").read_text(encoding="utf-8")
    except OSError:
        return {}
    return {k: frozenset(v) for k, v in json.loads(raw).items() if k != "second_suffix_da"}


AMBIGUOUS = _load_ambiguous()
IMPERATIVE_NEXT = frozenset({"ཤིག", "ཞིག", "ཅིག"})      # X་གྱིས་ཤིག: གྱིས is the imperative of བྱེད, not the agentive
# The tagger calls these particles; after a word they are, but a particle that follows them treats them as a word.
DEMONSTRATIVES = frozenset({"དེ", "འདི"})
# An agentive follows a noun (the agent). Right after a verb, or a word the tagger does not know,
# གྱིས is the imperative of བྱེད (བླང་གྱིས་ཏེ, འཇུག་གྱིས་དང་), so it is left alone.
NOT_AN_AGENT = frozenset({"VERB", "NO_POS"})


def _family(group, found):
    return "agentive" if found in AGENTIVE else group


def _unsafe(text, group, found, prev_syllable, end):
    """True when a swap here would change something that is not a mistake: a syllable whose particle
    varies in the corpus, the imperative གྱིས ཤིག, and ཡང་དག ("genuine"), where ཡང is not a particle."""
    if prev_syllable in AMBIGUOUS.get(_family(group, found), ()):
        return True
    following = re.match("་([^་།\\s]+)", text[end:])
    nxt = following.group(1) if following else ""
    if found in AGENTIVE and (nxt in IMPERATIVE_NEXT or nxt == ""):    # an agentive never ends a clause: ཤེས་གྱིས། is imperative
        return True
    return found in ("ཡང", "ཀྱང") and nxt == "དག"


def _fixed_spans(text, expressions):
    return [m.span() for w in expressions for m in re.finditer(re.escape(w), text)]


def _is_old_inclusive(base, prev):
    """The tagger only knows གྱང as the noun "wall". It is the particle right after a verb, a word the
    tagger does not know (ཡིན་གྱང), or a demonstrative."""
    return base in OLD_INCLUSIVE and (prev.pos in NOT_AN_AGENT or _is_demonstrative(prev))


def _is_demonstrative(tok):
    return tok.text.rstrip(TSHEG) in DEMONSTRATIVES


def _overlaps(start, end, spans):
    return any(start < e and s < end for s, e in spans)


def resolve_groups(groups: Iterable[str] | None) -> tuple[str, ...]:
    """The groups to run. No `groups` means every rule."""
    if groups is None:
        return DEFAULT_GROUPS
    names = tuple(groups)
    unknown = [g for g in names if g not in GROUP_SPECS]
    if unknown:
        raise ValueError(f"unknown particle group(s) {unknown}; choose from {list(GROUPS)}")
    return names


def _tokens(text: str, segmenter: Segmenter | None) -> list[Token]:
    seg = default_segmenter() if segmenter is None else segmenter     # raises SegmenterUnavailableError
    if not isinstance(seg, TaggedSegmenter):
        raise TypeError(f"{type(seg).__name__} cannot fix particles: it needs a tokens() method "
                        "returning tagged tokens (see boortho.segment.TaggedSegmenter)")
    return seg.tokens(text)


def _group_swaps(text, toks, group, lists):
    protected = _fixed_spans(text, lists.fixed_expressions)
    out = []
    for i in range(1, len(toks)):
        tok, prev = toks[i], toks[i - 1]
        base = tok.text.rstrip(TSHEG)
        if tok.chunk != "TEXT" or not (tok.pos == "PART" or _is_old_inclusive(base, prev)):
            continue
        variant = next((v for v in group.variants if base in v.forms), None)
        if variant is None:
            continue
        if group.clause_final and i + 1 < len(toks) and toks[i + 1].chunk == "TEXT":
            continue
        # directly after a word token: no shad or space in between, previous is not itself a particle
        if prev.chunk != "TEXT" or (prev.pos == "PART" and not _is_demonstrative(prev)) or prev.end != tok.start or not prev.text.endswith(TSHEG):
            continue
        last = prev.text.rstrip(TSHEG).split(TSHEG)[-1]
        called_for = variant.expected(last[-1])
        if len(last) < 2 or called_for is None:
            continue
        if _overlaps(prev.start, tok.end, protected):
            continue
        expected, suggested = called_for
        # ཤིང is also the noun "tree, wood" (བྱང་ཆུབ་ཤིང་, ཕྱག་ཤིང་), and the tagger marks both as PART.
        # Rewriting an existing ཤིང is only safe right after a verb; otherwise leave it.
        if base == "ཤིང" and expected != base and prev.pos != "VERB":
            continue
        # དེ is also "that" (དཔེ་དེབ་དེ་), which some versions of the tagger mark as PART. The connective follows a verb.
        if base == "དེ" and prev.pos != "VERB":
            continue
        if base in AGENTIVE and prev.pos in NOT_AN_AGENT:
            continue
        if base not in variant.accepted(last, last[-1], lists.da_drag) \
                and not _unsafe(text, group.name, base, last, tok.start + len(base)):
            rule = RuleRef(group.name, variant.rule_id(expected, suggested))
            status = SUGGESTED if suggested else APPLIED
            out.append(Swap(tok.start, tok.start + len(base), base, expected, rule, status))
    return out


def find_swaps(text: str, segmenter: Segmenter | None = None, groups: Iterable[str] | None = None,
               protect: bool = False, lists: ParticleLists = ParticleLists(),
               disabled: Collection[str] = ()) -> list[Swap]:
    """Every swap the rules want in `text`, in text order.

    segmenter: a TaggedSegmenter; None = BoOrtho's default backend (raises SegmenterUnavailableError
    when none is importable). groups: names from GROUPS to run; default is every rule. disabled: ids of
    rules to leave out. A swap is APPLIED, unless its rule is only a suggestion or, with protect=True,
    it is inside a protected span (mantra clause or bracket quote, see protect.py): then it is SUGGESTED."""
    names = resolve_groups(groups)
    toks = _tokens(text, segmenter)
    swaps = [s for name in names for s in _group_swaps(text, toks, GROUP_SPECS[name], lists)
             if s.rule.id not in disabled]
    swaps.sort(key=lambda s: s.start)
    spans = [(s.start, s.end) for s in protected_spans(text)] if protect and swaps else []
    return [replace(s, status=SUGGESTED) if _overlaps(s.start, s.end, spans) else s for s in swaps]


def particle_edits(text: str, segmenter: Segmenter | None = None, groups: Iterable[str] | None = None) -> list[Edit]:
    """The swaps the engine would make, as Edit(start, end, found, expected), in text order."""
    return [Edit(s.start, s.end, s.found, s.expected) for s in find_swaps(text, segmenter, groups)
            if s.status == APPLIED]


def apply_particles(text: str, segmenter: Segmenter | None = None, groups: Iterable[str] | None = None,
                    protect: bool = False) -> Report:
    """Fix particles in `text` and say what was done: Report(text, applied, skipped).

    applied: the Edit swaps made. Offsets are into the input `text`.
    skipped: swaps the rules wanted but that are only suggested (see `find_swaps`)."""
    swaps = find_swaps(text, segmenter, groups, protect)
    applied = [Edit(s.start, s.end, s.found, s.expected) for s in swaps if s.status == APPLIED]
    skipped = [Edit(s.start, s.end, s.found, s.expected) for s in swaps if s.status == SUGGESTED]
    for e in reversed(applied):
        text = text[:e.start] + e.expected + text[e.end:]
    return Report(text, applied, skipped)
