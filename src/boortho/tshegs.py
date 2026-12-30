"""The tsheg pass: a tsheg that was lost, or put inside a syllable.

This is the most common mistake of OCR: ལ་སོགས་པ read as ལསོགས་པ. It hides words
from every pass that reads syllables. The letters are right, so the text itself
says where the tsheg goes, and a model that reads letters finds the place
(`boortho.tsheg_model`).

This module decides what is done with the answer. Nothing but tshegs is ever
added or removed, and by default a change is only suggested: in a manuscript, a
syllable written without its tsheg is often how the scribe wrote it. For a text
that comes out of OCR, `from_ocr` applies the changes the model is sure of.
"""

from __future__ import annotations

from collections.abc import Collection, Sequence
from dataclasses import dataclass
from functools import lru_cache
from typing import Protocol

from boortho.canonical import TSHEG, CanonicalText, is_syllable_char
from boortho.changelog import APPLIED, SUGGESTED, RuleRef
from boortho.passes import Proposal
from boortho.syllables import is_classical

# What stands before a letter.
NOTHING, A_TSHEG, ANOTHER_MARK = 0, 1, 2

_BLANKS = " \t\r\n"
_LONGEST = 60  # letters without a tsheg: more is not a text


class TshegModel(Protocol):
    """Anything that can say where the tshegs of a text go."""

    def judge(self, letters: str, marks: Sequence[int]) -> Sequence[float]:
        """For each letter of a text, how much better a tsheg before it fits than
        none, as a log10 (negative: none fits better).

        `letters` are the text's syllable characters, vowel signs included, and
        `marks` what stands before each: `NOTHING`, `A_TSHEG`, `ANOTHER_MARK`.
        """


@dataclass(frozen=True)
class TshegRule:
    """One rule of the pass. `source` and `target` are an example.

    `sure` says whether the change is one the model is sure of. Only those are
    ever applied.
    """

    id: str
    sure: bool
    source: str
    target: str
    description: str

    @property
    def ref(self) -> RuleRef:
        return RuleRef("tsheg", self.id)

    @property
    def note(self) -> str:
        return (
            "Decided by a model from the context. Applied when `from_ocr` is set."
            if self.sure
            else "Decided by a model from the context, with less certainty."
        )


_LOST = ("ལསོགས", "ལ་སོགས", "a tsheg is missing inside what is written as one syllable")
_EXTRA = ("སོ་གས", "སོགས", "a tsheg stands inside a syllable")
_MOVED = ("གངན་ས", "གང་ནས", "a tsheg stands at the wrong place")
TSHEG_RULES = tuple(
    TshegRule(f"TSH-{name}{'' if sure else '-MAYBE'}", sure, *example)
    for name, example in (("LOST", _LOST), ("EXTRA", _EXTRA), ("MOVED", _MOVED))
    for sure in (True, False)
)
_RULES = {rule.id: rule for rule in TSHEG_RULES}

# How much better the change must fit to be proposed, and to be sure (log10).
MARGIN = 0.45
SURE_MARGIN = 1.75


def tsheg_proposals(
    text: str,
    model: TshegModel,
    disabled: Collection[str] = frozenset(),
    from_ocr: bool = False,
) -> list[Proposal]:
    """What the tsheg pass proposes on `text`: one proposal for each group of
    syllables to be cut otherwise."""
    if all(rule.id in disabled for rule in TSHEG_RULES):
        return []
    canonical = CanonicalText.of(text)
    read = _Letters.of(canonical.text)
    if not read.letters:
        return []
    margins = [
        margin if mark == NOTHING else -margin
        for mark, margin in zip(read.marks, model.judge(read.letters, read.marks))
    ]
    changes = [
        i
        for i, margin in enumerate(margins)
        if margin > MARGIN and read.can_change(i) and read.is_tibetan_around(i)
    ]
    proposals = []
    for first, last, group in read.grouped(changes):
        sure = min(margins[i] for i in group) > SURE_MARGIN
        rule = _rule({read.marks[i] for i in group}, sure)
        if rule.id in disabled:
            continue
        target = read.recut(first, last, group)
        start, end = canonical.original_span(
            read.places[first], read.places[last - 1] + 1
        )
        status = APPLIED if from_ocr and rule.sure else SUGGESTED
        proposals.append(
            Proposal(start, end, text[start:end], target, status, rule.ref)
        )
    return proposals


def _rule(marks: set[int], sure: bool) -> TshegRule:
    name = "MOVED" if len(marks) > 1 else "LOST" if NOTHING in marks else "EXTRA"
    return _RULES[f"TSH-{name}{'' if sure else '-MAYBE'}"]


@dataclass(frozen=True)
class _Letters:
    """The letters of a canonical text, and what stands before each.

    `places` are their places in the text. `between[i]` is the text between
    letter i - 1 and letter i.
    """

    letters: str
    marks: list[int]
    places: list[int]
    between: list[str]
    ends_marked: bool  # whether something is written after the last letter

    @classmethod
    def of(cls, text: str) -> _Letters:
        places = [i for i, char in enumerate(text) if is_syllable_char(char)]
        between = [
            text[before + 1 : place] for before, place in zip([-1, *places], places)
        ]
        marks = [_mark(gap) for gap in between]
        if marks:
            marks[0] = ANOTHER_MARK
        ends_marked = bool(places) and places[-1] < len(text.rstrip(_BLANKS)) - 1
        letters = "".join(text[i] for i in places)
        return cls(letters, marks, places, between, ends_marked)

    def can_change(self, i: int) -> bool:
        """Whether the tsheg before letter i can be judged. A line break is kept,
        and the last syllable of a text that stops short may go on elsewhere."""
        if self.marks[i] == ANOTHER_MARK or not _starts_a_syllable(self.letters[i]):
            return False
        if self.between[i].strip(TSHEG):
            return False
        return self.ends_marked or self._end(i) < len(self.letters)

    def is_tibetan_around(self, i: int) -> bool:
        """Whether the syllables a change at letter i touches are Tibetan, or
        several run together. Others are Sanskrit, or short for something
        (སེཾས for སེམས), and are written as they are on purpose."""
        start, end = self._start(i - 1), self._end(i)
        parts = [(start, i), (i, end)] if self.marks[i] else [(start, end)]
        return all(_is_tibetan(self.letters[a:b]) for a, b in parts)

    def grouped(self, changes: list[int]) -> list[tuple[int, int, list[int]]]:
        """(first letter, end, changes) of each group of syllables the changes
        touch. Changes that share a syllable belong together."""
        groups: list[tuple[int, int, list[int]]] = []
        for i in changes:
            first, end = self._start(i - 1), self._end(i)
            if groups and first < groups[-1][1]:
                before = groups.pop()
                groups.append((before[0], end, [*before[2], i]))
            else:
                groups.append((first, end, [i]))
        return groups

    def recut(self, first: int, end: int, changes: list[int]) -> str:
        """Letters [first, end) with the tshegs at `changes` added or removed."""
        pieces = [self.letters[first]]
        for i in range(first + 1, end):
            if i in changes:
                pieces.append(TSHEG if self.marks[i] == NOTHING else "")
            else:
                pieces.append(self.between[i])
            pieces.append(self.letters[i])
        return "".join(pieces)

    def _start(self, i: int) -> int:
        while i > 0 and not self.marks[i]:
            i -= 1
        return i

    def _end(self, i: int) -> int:
        i += 1
        while i < len(self.letters) and not self.marks[i]:
            i += 1
        return i


def _mark(gap: str) -> int:
    """What a gap between two letters is. A line ends after a syllable, so a line
    break alone counts as a tsheg."""
    if not gap:
        return NOTHING
    return A_TSHEG if not gap.strip(TSHEG + _BLANKS) else ANOTHER_MARK


def _starts_a_syllable(letter: str) -> bool:
    return "ཀ" <= letter <= "ཬ" or letter == "ༀ"


@lru_cache(maxsize=100_000)
def _is_tibetan(syllable: str) -> bool:
    """Whether this is a classical syllable, or several without their tshegs."""
    if len(syllable) > _LONGEST:
        return False
    return is_classical(syllable) or any(
        is_classical(syllable[:cut]) and _is_tibetan(syllable[cut:])
        for cut in range(1, len(syllable))
        if _starts_a_syllable(syllable[cut])
    )
