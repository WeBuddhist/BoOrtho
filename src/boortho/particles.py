"""Particle fixing: the apply engine. Replacement only.

A particle is swapped for the form the final letter of the syllable before it calls for. The rules
are in `rules.py`, each with a persistent id; this module applies them.

    genitive   ཀྱི གྱི གི and ཀྱིས གྱིས གིས    ག ང -> གི;  ད བ ས -> ཀྱི;  ན མ ར ལ -> གྱི
                                                  (suggested: a vowel sign -> འི, or ཡི where the metre needs a syllable)
    quote      ཅེས ཞེས                         ག ད -> ཅེས;  ང ན མ ར ས -> ཞེས  (suggested: བ -> ཅེས)
    inclusive  ཀྱང ཡང                          ང མ -> ཡང;  གྱང after any letter  (suggested: ག -> ཀྱང)
    ending     གོ ངོ དོ ནོ བོ མོ རོ ལོ སོ       the form that repeats the letter, last syllable before a shad
    question   ནམ དམ སམ (also looks for འམ)         ན -> ནམ;  ད -> དམ;  ས -> སམ
    ladon      དུ ཏུ (and སུ after ས)           ག བ -> ཏུ;  ང ད ན ར ལ མ -> དུ;  ས -> སུ
    connective ཏེ སྟེ (དེ)                      ས ན ར ལ -> ཏེ;  ང ག བ མ -> སྟེ  (suggested: ད -> དེ)
    converb    ཅིང ཤིང                          ས -> ཤིང;  ད ག བ -> ཅིང
    indefinite ཅིག ཞིག                           ད -> ཅིག  (suggested: མ -> ཞིག)

Guarantees:
  * Replacement only: an existing particle is swapped, a particle is never inserted or deleted,
    and nothing else in the text changes. (A suggested འི or ས also takes the tsheg before it.)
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
("Add corpus-learned particle exceptions and the optimized byT5 tooling"). The rules (rules.py)
and protection layer (protect.py) have changed since (docs/particles-provenance.md); this module is the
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
from boortho.metre import metre_swaps
from boortho.protect import near_sanskrit, protected_spans
from boortho.rules import (
    AGENTIVE, DA_DRAG, DEFAULT_GROUPS, GROUP_SPECS, GROUPS, METRE, OLD_INCLUSIVE, SAFE_WHITELIST,
    VOWEL_SIGNS,
)
from boortho.segment import Segmenter, TaggedSegmenter, Token, default_segmenter

TSHEG = "་"
LINE = re.compile(r"[^།༎༔\n]+")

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
# X་གྱིས་ཤིག, X་གྱིས་ལ་ཐོང, X་གྱིས་དང: གྱིས is the imperative of བྱེད. An agentive is never followed by these.
IMPERATIVE_NEXT = frozenset({"ཤིག", "ཞིག", "ཅིག", "ལ", "དང"})
# What follows a syllable that looks like a particle but is another word. Each comes from BoCorpus: see docs/corpus.md.
NOT_A_PARTICLE_BEFORE = {
    "གྱི": frozenset("ན ནར ནའོ ནའང".split()),                             # མི་གཙང་གྱི་ནར: གྱི་ན "merely"
    "དུ": frozenset("དང ནི དག ཞེ ཞེས ཞིག མེད ཡོད རུ ཙམ བྲལ མས འབྱུང ལགས མཆིས མ མའི མར ཡིན".split()),   # ཆོས་དུ་དང་ལྡན: "how many"
    "ཞིག": frozenset("ཅིང ནས པ པའི པར པས གྱུར འགྱུར སྟེ".split()),           # ཐམས་ཅད་ཞིག་ཅིང: "destroyed"
    "ཅིག": frozenset("མ ཆར ཅར".split()),                                  # ཡུམ་ཅིག་མ, རིམ་ཅིག་ཆར: "one"
    "ཤིང": frozenset("གི གིས ལ དང དེ དེའི ན ནས ཡིན བཅད འཛུགས བཙུགས ལྗོན ལྕང".split()),    # སྐྱེད་ཤིང་གི: "tree"
    "ཡང": frozenset("དག ཟབ ཡང".split()),                                  # ཡང་དག "genuine"; སྙིང་ཏིག་ཡང་ཟབ
    "ཀྱང": frozenset("དག ཡིག".split()),                                   # ཀྱང་ཡིག "the letters ཀྱང"
}
SANSKRIT_STEMS = frozenset({"ཡོ", "རི"})                # ཡོ་གི (yogin), རི་གི
AUXILIARIES = frozenset("རེད ཡོད འདུག མེད ཡིན མིན མི མ".split())    # འགྲོ་གི་རེད
# The mark that opens a page. Digital texts have it in the middle of a word when a page is turned: དུ་༄༅། །མ.
PAGE_HEAD = re.compile("་?\\s*[༄༅༆༁༂༃]")
# The tagger calls these particles; after a word they are, but a particle that follows them treats them as a word.
DEMONSTRATIVES = frozenset({"དེ", "འདི"})
# An agentive follows a noun (the agent). Right after a verb, or a word the tagger does not know,
# གྱིས is the imperative of བྱེད (བླང་གྱིས་ཏེ, འཇུག་གྱིས་དང་), so it is left alone.
NOT_AN_AGENT = frozenset({"VERB", "NO_POS"})


def _family(group, found):
    return "agentive" if found in AGENTIVE else group


def _unsafe(text, group, found, prev_syllable, end):
    """True when a swap here would change something that is not a mistake: a syllable whose particle
    varies in the corpus, a word that only looks like a particle, or half a word at the end of a page."""
    if prev_syllable in AMBIGUOUS.get(_family(group, found), ()):
        return True
    following = re.match("་([^་།༎༔༑\\s]+)", text[end:])
    nxt = following.group(1) if following else ""
    if found in AGENTIVE and (nxt in IMPERATIVE_NEXT or nxt == ""):    # an agentive never ends a clause: ཤེས་གྱིས། is imperative
        return True
    return nxt in NOT_A_PARTICLE_BEFORE.get(found, ()) or PAGE_HEAD.match(text, end) is not None


def _fixed_spans(text, expressions):
    return [m.span() for w in expressions for m in re.finditer(re.escape(w), text)]


def _is_old_inclusive(base, prev):
    """The tagger only knows གྱང as the noun "wall". It is the particle right after a verb, a word the
    tagger does not know (ཡིན་གྱང), or a demonstrative."""
    return base in OLD_INCLUSIVE and (prev.pos in NOT_AN_AGENT or _is_demonstrative(prev))


def _is_demonstrative(tok):
    return tok.text.rstrip(TSHEG) in DEMONSTRATIVES


def _last_syllable(word):
    """The syllable a particle after `word` leans on. A word can hold a line break or a space: དགེ་ བ་."""
    return re.split(r"[་\s]+", word.rstrip("་ \n\t"))[-1]


def _keeps_da_drag(syllable):
    """གྱུརད, ཕྱིནད: a second suffix ད that is written out."""
    return len(syllable) > 2 and syllable[-1] == "ད" and syllable[-2] in "ནརལ"


def _needs_a_syllable(text, at):
    """Whether the line of verse around `at` is right as it stands: as long as its neighbours, so that
    writing the particle onto the syllable before would leave it one short. False in prose."""
    lines = [(m.start(), m.end()) for m in LINE.finditer(text, max(0, at - 400), at + 400)]
    here = next((i for i, (start, end) in enumerate(lines) if start <= at < end), None)
    if here is None:
        return False
    size = [sum(1 for s in re.split("[་\\s]+", text[a:b]) if s) for a, b in lines]
    near = [size[i] for i in range(max(0, here - 2), min(len(size), here + 3)) if i != here]
    n = size[here]
    return n >= 7 and near.count(n) >= 2 and near.count(n) > near.count(n - 1)


def _overlaps(start, end, spans):
    return any(start < e and s < end for s, e in spans)


def resolve_groups(groups: Iterable[str] | None) -> tuple[str, ...]:
    """The groups to run. No `groups` means every rule."""
    if groups is None:
        return DEFAULT_GROUPS
    names = tuple(groups)
    unknown = [g for g in names if g not in GROUPS]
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
        last = _last_syllable(prev.text)
        if len(last) < 2 or _overlaps(prev.start, tok.end, protected):
            continue
        if last[-1] in VOWEL_SIGNS and variant.attached:
            if prev.text.endswith(TSHEG) and not _unsafe(text, group.name, base, last, tok.start + len(base)) and not _not_a_case(text, tok, prev, base):
                out.append(_attach(text, tok, prev, base, group, variant))
            continue
        called_for = variant.expected(last[-1])
        if called_for is None:
            continue
        expected, suggested = called_for
        # བ་ལིང་ཏེ, བྷ་ག་བ་ཏེ in a mantra
        if base == "ཏེ" and near_sanskrit(text, prev.start, tok.end):
            continue
        # ཤིང is also the noun "tree, wood" (བྱང་ཆུབ་ཤིང་, ཕྱག་ཤིང་), and the tagger marks both as PART.
        # Rewriting an existing ཤིང is only safe right after a verb; otherwise leave it.
        if base == "ཤིང" and expected != base and prev.pos != "VERB":
            continue
        # དེ is also "that" (དཔེ་དེབ་དེ་), which some versions of the tagger mark as PART. The connective follows a verb.
        if base == "དེ" and prev.pos != "VERB":
            continue
        if base in AGENTIVE and prev.pos in NOT_AN_AGENT:
            continue
        if _keeps_da_drag(last) and base == variant.da_drag:
            continue
        if base not in variant.accepted(last, last[-1], lists.da_drag) \
                and not _unsafe(text, group.name, base, last, tok.start + len(base)):
            rule = RuleRef(group.name, variant.rule_id(expected, suggested))
            status = SUGGESTED if suggested else APPLIED
            out.append(Swap(tok.start, tok.start + len(base), base, expected, rule, status))
    return out


def _not_a_case(text, tok, prev, base):
    """After a vowel sign, whether `base` is something else than a genitive or an agentive. Most often it is:
    a syllable of Sanskrit (ཡོ་གི་ནཱི, ཡོ་གིས), the auxiliary of the spoken language (འགྲོ་གི་རེད), or གྱིས "do!"."""
    following = re.match("་([^་།\\s]+)", text[tok.start + len(base):])
    if base == "གྱིས" or _last_syllable(prev.text) in SANSKRIT_STEMS or (following and following.group(1) in AUXILIARIES):
        return True
    return prev.pos in NOT_AN_AGENT or near_sanskrit(text, prev.start, tok.end)


def _attach(text, tok, prev, base, group, variant):
    """The swap after a vowel sign. The syllable takes the particle (རྒྱལ་པོའི), as in 94% of the prose of
    BoCorpus, unless it is in a line of verse that would come out one syllable short (རྒྱལ་པོ་ཡི)."""
    if _needs_a_syllable(text, tok.start):
        rule, start, found, expected = variant.rule_id(variant.separate), tok.start, base, variant.separate
    else:
        rule, start, found, expected = variant.attached_id, prev.end - 1, TSHEG + base, variant.attached
    return Swap(start, tok.start + len(base), found, expected, RuleRef(group.name, rule), SUGGESTED)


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
    swaps = [s for name in names if name != METRE for s in _group_swaps(text, toks, GROUP_SPECS[name], lists)
             if s.rule.id not in disabled]
    if METRE in names:
        taken = [(s.start, s.end) for s in swaps]
        swaps += [Swap(m.start, m.end, m.found, m.expected, RuleRef(METRE, m.rule.id), SUGGESTED)
                  for m in metre_swaps(text, disabled) if not _overlaps(m.start, m.end, taken)]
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
