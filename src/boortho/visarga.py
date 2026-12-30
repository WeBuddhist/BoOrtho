"""The visarga pass: ཿ (visarga) and ༔ (terma shad) written for one another.

The two signs look the same in many hands and fonts, so a transcription often
has one for the other. They mean different things: ཿ is a letter of Sanskrit and
belongs to its syllable (ཨཱཿ, དུཿཁ), ༔ is punctuation, the shad of treasure
texts, and ends a clause.

What tells them apart:

- In Sanskrit ཿ only follows a vowel. After a Tibetan syllable that is closed by
  a suffix (བསྐྱེདཿ) it is a terma shad. Only a run-together spelling breaks
  this: ནམཿ is namaḥ.
- After an open syllable (ལཿ, པཿ) the syllables before it decide: they must all
  be Tibetan, and the nearest must be one Sanskrit does not have.
- A terma shad ends a clause. ཿ before a shad, or before a letter, is a visarga.
- The syllables of mantras that end in ཿ (ཧོཿ, ཛཿ, ཨཱཿ) keep it. Treasure texts
  write ཧོ༔ as well, and nothing in the text says which was meant.
- The `visarga` word list has words that are written with ཿ, among them a few
  Tibetan ones (ཀཿཐོག).
"""

from __future__ import annotations

import re
from collections.abc import Collection, Iterator
from dataclasses import dataclass
from functools import lru_cache

from boortho.canonical import canonicalize
from boortho.changelog import APPLIED, SUGGESTED, RuleRef
from boortho.passes import Proposal
from boortho.protect import NOT_TIBETAN
from boortho.syllables import is_classical, is_open

VISARGA = "ཿ"
TERMA_SHAD = "༔"

# How many syllables before the sign are looked at.
REACH = 3


@dataclass(frozen=True)
class VisargaRule:
    """One rule of the pass. `source` and `target` are an example."""

    id: str
    status: str
    source: str
    target: str
    description: str
    note: str = ""

    @property
    def ref(self) -> RuleRef:
        return RuleRef("visarga", self.id)


TERMA = VisargaRule(
    id="VIS-TERMA",
    status=APPLIED,
    source="བསྐྱེདཿ",
    target="བསྐྱེད༔",
    description="ཿ that ends a clause after a Tibetan syllable is a terma shad",
    note=(
        "Not after a syllable of a mantra (ཧོཿ), nor in Sanskrit or in a word of "
        "the visarga word list."
    ),
)
TERMA_INSIDE = VisargaRule(
    id="VIS-TERMA-INSIDE",
    status=SUGGESTED,
    source="ལསཿའགོས",
    target="ལས༔འགོས",
    description="ཿ between a closed Tibetan syllable and a letter may be a terma shad",
)
WORD = VisargaRule(
    id="VIS-WORD",
    status=APPLIED,
    source="ཀ༔ཐོག",
    target="ཀཿཐོག",
    description="༔ inside a word of the visarga word list is a visarga",
)
SEED = VisargaRule(
    id="VIS-SEED",
    status=SUGGESTED,
    source="ཨཱ༔ཧཱུྃ",
    target="ཨཱཿཧཱུྃ",
    description="༔ between two syllables of a mantra may be a visarga",
)
VISARGA_RULES = (TERMA, TERMA_INSIDE, WORD, SEED)

# Syllables of mantras that end in ཿ.
_SEEDS = frozenset(map(canonicalize, "ཧོ ཛ ཨ ཨཱ ཧྲི ཧྲཱི".split()))
# What ཿ stays after, whatever comes before: those, others Sanskrit often ends a
# word or a mantra with, ནམཿ and ཧྲིངཿ, and letters that are no Tibetan word.
_KEEPS_VISARGA = _SEEDS | frozenset(
    map(canonicalize, "ཧི ཧཱི ཧེ ཧ མུ ཕུ ནམ ཧྲིང ཀ ཏ ཐ ད ཙ ཝ ཡ".split())
)

_LETTER = "\u0f39\u0f40-\u0f6c\u0f71-\u0f7e\u0f80-\u0f84\u0f86-\u0fbc"
_BASE = "\u0f40-\u0f6c"
_VISARGA = re.compile(f"([{_LETTER}]+)({VISARGA}{TERMA_SHAD}?)(?=(.?))", re.DOTALL)
_SEED = re.compile(
    f"(?<![{_LETTER}{VISARGA}])([{_LETTER}]+){TERMA_SHAD}([{_BASE}][{_LETTER}]*)"
)
# Where a clause ends, looking back. ཿ and a space is one of those ends.
_CLAUSE_END = re.compile(f"[^{_LETTER}{VISARGA}་༌ ]|{VISARGA} ")
_SYLLABLE = re.compile(f"[{_LETTER}{VISARGA}]+")
_EVERYDAY = re.compile("ལྷ|པདྨ(?:འི|ས|ར)?$")
_GAP = re.compile("[་༌ ]*")


def visarga_proposals(
    text: str, words: Collection[str], disabled: Collection[str] = frozenset()
) -> list[Proposal]:
    """What the visarga pass proposes on `text`; `words` are the ones written with ཿ."""
    parts = _around_visarga(frozenset(words))
    found = [*_terma_shads(text, parts), *_visargas(text, parts)]
    return [
        Proposal(start, end, text[start:end], target, rule.status, rule.ref)
        for start, end, target, rule in sorted(found, key=lambda f: f[0])
        if rule.id not in disabled
    ]


Found = tuple[int, int, str, VisargaRule]
Parts = tuple[tuple[str, str], ...]


def _terma_shads(text: str, parts: Parts) -> Iterator[Found]:
    """Each ཿ of `text` that is, or may be, a terma shad."""
    for match in _VISARGA.finditer(text):
        syllable, sign, following = match.groups()
        syllable = canonicalize(syllable)
        start, end = match.span(2)
        if syllable in _KEEPS_VISARGA or not is_classical(syllable):
            continue
        before = _syllables_before(text, match.start())
        if not all(map(_is_tibetan, before)):
            continue
        closed = not is_open(syllable)
        if sign != VISARGA or not following or following.isspace():
            rule = TERMA if _ends_tibetan(syllable, closed, before) else None
        else:
            letter = re.match(f"[{_BASE}]", following)
            rule = TERMA_INSIDE if closed and before and letter else None
        if rule and not _in_word(text, start, parts, gap=True):
            yield start, end, TERMA_SHAD, rule


def _visargas(text: str, parts: Parts) -> Iterator[Found]:
    """Each ༔ of `text` that is, or may be, a visarga."""
    inside = tuple((before, after) for before, after in parts if after)
    for match in re.finditer(f"(?<=[{_LETTER}]){TERMA_SHAD}(?=[{_BASE}])", text):
        if _in_word(text, match.start(), inside):
            yield match.start(), match.end(), VISARGA, WORD
    for match in _SEED.finditer(text):
        start = match.end(1)
        if canonicalize(match[1]) in _SEEDS and NOT_TIBETAN.search(
            canonicalize(match[2])
        ):
            yield start, start + 1, VISARGA, SEED


def _syllables_before(text: str, start: int) -> list[str]:
    """The last `REACH` syllables before `start`, in the same clause, canonical."""
    left = text[max(0, start - 60) : start]
    ends = list(_CLAUSE_END.finditer(left))
    found = _SYLLABLE.findall(left[ends[-1].end() :] if ends else left)
    return [canonicalize(syllable) for syllable in found[-REACH:]]


def _ends_tibetan(syllable: str, closed: bool, before: list[str]) -> bool:
    """Whether a clause that ends in `syllable`, after the syllables `before`, is
    Tibetan enough for ཿ not to be a visarga. A short syllable on its own is not:
    བརཿ can be varaḥ."""
    if not before:
        return closed and len(syllable) > 3
    return closed or _only_tibetan(before[-1])


def _is_tibetan(syllable: str) -> bool:
    """Whether a canonical syllable can be Tibetan. ལྷ is, though `NOT_TIBETAN` has
    its subjoined ཧ, and པདྨ is an everyday word."""
    if _EVERYDAY.match(syllable):
        return True
    return is_classical(syllable) and not NOT_TIBETAN.search(syllable)


def _only_tibetan(syllable: str) -> bool:
    """Whether a classical syllable is one that Sanskrit hardly has."""
    return not is_open(syllable) or len(syllable) > 2


@lru_cache(maxsize=16)
def _around_visarga(words: frozenset[str]) -> Parts:
    """What each word has before and after each of its ཿ."""
    return tuple(
        (word[:i], word[i + 1 :])
        for word in sorted(words)
        for i, char in enumerate(word)
        if char == VISARGA
    )


def _in_word(text: str, sign: int, parts: Parts, gap: bool = False) -> bool:
    """Whether the sign at `sign` is where a listed word has its ཿ. With `gap`,
    the word may be cut after it (དུཿ ཁ)."""
    rest = _GAP.match(text, sign + 1).end() if gap else sign + 1
    for before, after in parts:
        first, last = sign - len(before), rest + len(after)
        if (
            text.startswith(before, max(first, 0), sign)
            and first >= 0
            and text.startswith(after, rest)
            and not re.match(f"[{_LETTER}]", text[first - 1 : first])
            and (not after or not re.match(f"(?!འ)[{_LETTER}]", text[last : last + 1]))
        ):
            return True
    return False
