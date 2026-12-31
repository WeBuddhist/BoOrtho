"""The parallel pass: the same passage, written otherwise in other texts.

Tibetan texts quote one another a great deal. Where several texts have the same
syllables around a place, and another syllable in it, one of the two readings is
often a mistake. No model is needed to see it, and it finds mistakes that a model
of the language does not, such as one tense of a verb written for another.

The texts to compare with are the caller's. BoOrtho comes with none: see
`boortho.passage_index` for how to make an index of a corpus.

It only suggests: two editions may differ without either of them being wrong.
"""

from __future__ import annotations

from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass
from typing import Protocol

from boortho.canonical import CanonicalText, is_syllable_char
from boortho.changelog import SUGGESTED, RuleRef
from boortho.matching import tokenize
from boortho.passes import Proposal

MIN_TEXTS = 2  # how many texts must have the other reading
RATIO = 3  # and how many times more than have the one written here
LONG = 4  # letters and signs from which a syllable may differ in two of them

_EMPHASIS = str.maketrans("", "", "༵༷")  # signs under a syllable that stress it


class Passages(Protocol):
    """Anything that can say how other texts write a passage."""

    def found(self, syllables: Sequence[str]) -> Sequence[Mapping[str, int]]:
        """For each of `syllables`, a text in order: what stands in its place where
        other texts have the same syllables around it, and in how many texts."""


@dataclass(frozen=True)
class ParallelRule:
    """The rule of the pass. `source` and `target` are an example."""

    id: str
    source: str
    target: str
    description: str
    note: str

    @property
    def ref(self) -> RuleRef:
        return RuleRef("parallel", self.id)


PARALLEL_RULE = ParallelRule(
    id="PLL-PASSAGE",
    source="མངུན",
    target="མདུན",
    description="other texts have the same passage with this syllable",
    note=(
        f"Decided by your own corpus: at least {MIN_TEXTS} texts, and {RATIO} times "
        "more than have what is written here."
    ),
)


def without_emphasis(syllable: str) -> str:
    """`syllable` without the signs that only stress it."""
    return syllable.translate(_EMPHASIS)


def parallel_proposals(
    text: str, passages: Passages, disabled: Collection[str] = frozenset()
) -> list[Proposal]:
    """What the parallel pass proposes on `text`. Shads and line breaks are not
    read: editions differ in them."""
    if PARALLEL_RULE.id in disabled:
        return []
    canonical = CanonicalText.of(text)
    spans = [
        (start, end)
        for start, end in tokenize(canonical.text)
        if is_syllable_char(canonical.text[start])
    ]
    syllables = [without_emphasis(canonical.text[s:e]) for s, e in spans]
    proposals = []
    for span, written, found in zip(spans, syllables, passages.found(syllables)):
        target = _better(written, found)
        if target is not None:
            start, end = canonical.original_span(*span)
            proposals.append(
                Proposal(
                    start, end, text[start:end], target, SUGGESTED, PARALLEL_RULE.ref
                )
            )
    return proposals


def _better(written: str, found: Mapping[str, int]) -> str | None:
    """The reading that other texts prefer to `written`, if any."""
    close = [
        (texts, other)
        for other, texts in found.items()
        if other and other != written
        and texts >= MIN_TEXTS
        and texts >= RATIO * found.get(written, 0)
        and _same_word(written, other)
    ]
    return max(close)[1] if close else None


def _same_word(a: str, b: str) -> bool:
    """Whether `a` and `b` are close enough for one to be the other misspelt. In a
    short syllable, two differences make another word (ནི, དང)."""
    return _edits(a, b) <= (2 if min(len(a), len(b)) >= LONG else 1)


def _edits(a: str, b: str) -> int:
    """How many letters and signs to add, remove or replace to turn `a` into `b`."""
    row = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        diagonal, row[0] = row[0], i
        for j, y in enumerate(b, 1):
            diagonal, row[j] = (
                row[j],
                min(row[j] + 1, row[j - 1] + 1, diagonal + (x != y)),
            )
    return row[-1]
