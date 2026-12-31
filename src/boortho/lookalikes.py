"""The look-alike pass: a letter taken for another one that looks like it.

ད and ང, or པ and བ, are easily taken for each other when a text is typed or
read. The result often sounds quite different (མངུན for མདུན), so the homophone
pass cannot find the right word. Most of the time it is a well-formed syllable,
so its form gives nothing away either.

This pass tries, for each letter, the ones typists are known to have confused
with it (`data/letter_confusions.tsv`), and asks a language model whether the
result fits better here. A letter is the same wherever it stands: what is known
of ང and ད also holds for སྔ and སྡ. A confusion that is common needs less
support from the context than one that is rare.

It only suggests: in reviewed transcriptions, about half of what it finds is what
the reviewer wrote.
"""

from __future__ import annotations

from collections.abc import Collection, Sequence
from dataclasses import dataclass
from functools import lru_cache
from importlib.resources import files
from typing import Protocol

from boortho.canonical import CanonicalText, is_syllable_char
from boortho.changelog import SUGGESTED, RuleRef
from boortho.lexicon_format import read_lexicon_file
from boortho.matching import tokenize
from boortho.passes import Proposal
from boortho.protect import NOT_TIBETAN, near_sanskrit
from boortho.syllables import is_classical

SHAD = "།"
_SHADS = "།༎"
_REACH = 4  # syllables read on each side
LETTERS = frozenset("ཀཁགངཅཆཇཉཏཐདནཔཕབམཙཚཛཝཞཟའཡརལཤསཧཨིེོུ")  # and the vowels
_BELOW = 0x50  # from a letter to its form below another, in Unicode


class SyllableModel(Protocol):
    """Anything that can say how likely a sequence of syllables is."""

    def knows(self, syllable: str) -> bool:
        """Whether the model has seen this syllable."""

    def score(self, syllables: Sequence[str]) -> float:
        """How likely these syllables and shads are together, as a log10."""


@dataclass(frozen=True)
class LookalikeRule:
    """The rule of the pass. `source` and `target` are an example."""

    id: str
    source: str
    target: str
    description: str
    note: str

    @property
    def ref(self) -> RuleRef:
        return RuleRef("look-alike", self.id)


# How much better the change must fit to be proposed (log10): what the language
# model gains, plus how common the confusion is (always negative).
MARGIN = 2.5

LOOKALIKE_RULE = LookalikeRule(
    id="LOK-LETTER",
    source="མངུན",
    target="མདུན",
    description="with a letter that is often confused with this one, it fits far better",
    note=f"Decided by a model from the context. The margin is {MARGIN} (log10).",
)


def plain(text: str) -> str:
    """`text` with each letter below another written as if it stood alone."""
    return "".join(chr(ord(c) - _BELOW) if _is_below(c) else c for c in text)


def _is_below(char: str) -> bool:
    return "\u0f90" <= char <= "\u0fb8"


@lru_cache(maxsize=1)
def confusions() -> dict[str, list[tuple[str, float]]]:
    """For each letter, the ones it may have been written for, and how often that
    happens (log10)."""
    path = files("boortho") / "data" / "letter_confusions.tsv"
    table: dict[str, list[tuple[str, float]]] = {}
    for line in read_lexicon_file(path).splitlines():
        if line and not line.startswith("#"):
            written, right, rate = line.split("\t")
            table.setdefault(written, []).append((right, float(rate)))
    return table


def lookalike_proposals(
    text: str, model: SyllableModel, disabled: Collection[str] = frozenset()
) -> list[Proposal]:
    """What the look-alike pass proposes on `text`. Sanskrit, and what is near it,
    is left alone."""
    if LOOKALIKE_RULE.id in disabled:
        return []
    canonical = CanonicalText.of(text)
    spans = [
        (start, end)
        for start, end in tokenize(canonical.text)
        if is_syllable_char(canonical.text[start]) or canonical.text[start] in _SHADS
    ]
    syllables = [
        SHAD if canonical.text[start] in _SHADS else canonical.text[start:end]
        for start, end in spans
    ]
    proposals = []
    for i, (start, end) in enumerate(spans):
        if syllables[i] == SHAD or NOT_TIBETAN.search(syllables[i]):
            continue
        target = _better(syllables, i, model)
        if target is None or near_sanskrit(canonical.text, start, end):
            continue
        start, end = canonical.original_span(start, end)
        proposals.append(
            Proposal(
                start, end, text[start:end], target, SUGGESTED, LOOKALIKE_RULE.ref
            )
        )
    return proposals


def _better(syllables: Sequence[str], i: int, model: SyllableModel) -> str | None:
    """What fits far better than syllable i, if anything."""
    before = syllables[max(0, i - _REACH) : i]
    after = syllables[i + 1 : i + 1 + _REACH]
    options = [(x, rate) for x, rate in _candidates(syllables[i]) if model.knows(x)]
    if not options:
        return None
    here = model.score([*before, syllables[i], *after])
    margin, best = max(
        (model.score([*before, x, *after]) - here + rate, x) for x, rate in options
    )
    return best if margin > MARGIN else None


@lru_cache(maxsize=1 << 16)
def _candidates(syllable: str) -> tuple[tuple[str, float], ...]:
    """The classical syllables that `syllable` becomes with one other letter. A
    text repeats its syllables, so they are kept."""
    found = []
    for i, letter in enumerate(syllable):
        for right, rate in confusions().get(plain(letter), ()):
            if _is_below(letter):
                right = chr(ord(right) + _BELOW)
            candidate = syllable[:i] + right + syllable[i + 1 :]
            if is_classical(candidate):
                found.append((candidate, rate))
    return tuple(found)
