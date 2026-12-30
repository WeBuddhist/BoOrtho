"""The metre: how long a line of verse should be, and the particles that can make it so.

After a vowel, three particles have two forms: written onto the syllable (པའི, པས,
པའང) or a syllable of their own (པ་ཡི, པ་ཡིས, པ་ཡང). They mean the same, so in verse
the poet takes the one that gives the line its length. When a line is one
syllable off and one of these particles can put it right, `metre_swaps` suggests
the other form. It is only ever a suggestion: the line can also have lost a word.

Not everything written as one syllable is read as one. Poets count པའོ, པའམ and
ལེའུ as one or as two, and པདྨ is read པད་མ. So a line has a range of lengths, and is only
off when the length it should have is outside that range.

What the rule is worth was measured on BoCorpus: see docs/corpus.md.
"""

from __future__ import annotations

import re
from collections.abc import Collection, Sequence
from dataclasses import dataclass
from functools import lru_cache

from boortho.syllables import is_classical

TSHEG = "་"
# A line of verse ends with a shad (་། །, ༎, ༑), or with ༔ in treasure texts. A new
# line in the file says nothing: it is often only the end of the scribe's line.
_LINE_END = re.compile("[།༎༏༐༑༔༴]")
_SYLLABLE = re.compile("[ༀཀ-ྼ༹]+")

SHORTEST, LONGEST = 5, 25  # syllables in a line of verse


@dataclass(frozen=True)
class Line:
    """One line: `text[start:end]` without the marks that end it, and where its syllables are.

    `most` is how many syllables it has when all that can be read as several are."""

    start: int
    end: int
    syllables: tuple[tuple[int, int], ...]
    most: int

    def __len__(self) -> int:
        """How many syllables are written."""
        return len(self.syllables)

    def off(self, length: int) -> int:
        """How many syllables the line lacks to have `length`: 0 when it can be read with that
        many, less than 0 when it has too many."""
        return max(length - self.most, 0) + min(length - len(self), 0)


# Written onto a vowel, but a syllable of their own when the metre wants one: པའོ, པའམ, ལེའུ.
_OFTEN_TWO = re.compile(".འ(?:[ོུ]|མ$)")
# Sanskrit words the syllable table allows, although they are read as two.
_TWO = ("པདྨ", "ཀརྨ")
_STACK = re.compile("[ཀ-ཬ]")


@lru_cache(maxsize=65536)
def _more(syllable: str) -> int:
    """How many syllables `syllable` can be read as, beyond one."""
    if syllable.startswith(_TWO) or not is_classical(syllable):
        return max(len(_STACK.findall(syllable)) - 1, 0)
    return int(_OFTEN_TWO.search(syllable) is not None)


def verse_lines(text: str) -> list[Line]:
    """The lines of `text` that have a syllable, in text order."""
    found, start = [], 0
    for end in [m.start() for m in _LINE_END.finditer(text)] + [len(text)]:
        syllables = tuple(m.span() for m in _SYLLABLE.finditer(text, start, end))
        if syllables:
            most = sum(1 + _more(text[a:b]) for a, b in syllables)
            found.append(Line(start, end, syllables, most))
        start = end + 1
    return found


def verse_length(lines: Sequence[Line], i: int) -> int | None:
    """The length line `i` should have: that of the two lines before it and the two after it.

    All four must be able to have that length, and three must be written with it. None where they
    are not, as in prose, and where a line of another length is part of the pattern: a refrain of
    six syllables after every two lines of nine."""
    if not 2 <= i < len(lines) - 2:
        return None
    around = [lines[i - 2], lines[i - 1], lines[i + 1], lines[i + 2]]
    lengths = [len(line) for line in around]
    length = max(lengths, key=lengths.count)
    if lengths.count(length) < 3 or any(line.off(length) for line in around):
        return None
    written = len(lines[i])
    further = [*lines[max(i - 5, 0) : i - 2], *lines[i + 3 : i + 6]]
    if written != length and written in map(len, further):
        return None
    return length if SHORTEST <= length <= LONGEST else None


@dataclass(frozen=True)
class MetreRule:
    """One way to give a line its length. `gain` is what it does to the number of syllables."""

    id: str
    name: str
    joined: str  # འི
    separate: str  # ཡི
    gain: int

    @property
    def source(self) -> str:
        return f"པ{self.joined}" if self.gain > 0 else f"པ{TSHEG}{self.separate}"

    @property
    def target(self) -> str:
        return f"པ{TSHEG}{self.separate}" if self.gain > 0 else f"པ{self.joined}"

    @property
    def description(self) -> str:
        found, wanted = (
            (f"-{self.joined}", f"-{TSHEG}{self.separate}")
            if self.gain > 0
            else (f"-{TSHEG}{self.separate}", f"-{self.joined}")
        )
        off = "short" if self.gain > 0 else "long"
        return f"{self.name}: in a line of verse one syllable too {off}, {found} → {wanted}"


METRE_RULES = tuple(
    MetreRule(f"PAR-MET-{code}-{form}", name, joined, separate, gain)
    for code, name, joined, separate in (
        ("GEN", "genitive", "འི", "ཡི"),
        ("AGT", "agentive", "ས", "ཡིས"),
        ("INC", "inclusive", "འང", "ཡང"),
    )
    for form, gain in (("SEPARATE", 1), ("ATTACHED", -1))
)

# Where a final ས is the agentive and not part of the word (ལུས, ཆོས).
_AGENTIVE = frozenset({"པས", "བས"})
# ཡི and ཡང that are not the particle: ཡི་གེ, ཡི་དམ; ཡང་དག, ཡང་ཡང.
_WORD_BEFORE = {
    "ཡི": frozenset("གེ གེའི གེར གེས དམ དྭགས དགས མུག ཆད".split()),
    "ཡང": frozenset("དག ཟབ ཡང ན ནས སྲིད རྩེ".split()),
}
_LETTER = re.compile("[ཀ-ཬ]")
# A syllable a particle can be written onto: one letter, or one that ends in a vowel sign, a
# subjoined letter or འ.
_OPEN = re.compile("[ཀ-ཬ]|.*[ཱིེོུྐ-ྼའ]")


@dataclass(frozen=True)
class MetreSwap:
    """`text[start:end]` reads `found`; with `expected` the line has the length of its neighbours."""

    start: int
    end: int
    found: str
    expected: str
    rule: MetreRule


def metre_swaps(text: str, disabled: Collection[str] = ()) -> list[MetreSwap]:
    """The particles that would give a line of verse its length, in text order.

    Only in a line that is one syllable off, and only when a single particle can put it right:
    with two, nothing says which. A switched-off rule still counts as a way to put it right."""
    found = []
    all_lines = verse_lines(text)
    for i, line in enumerate(all_lines):
        length = verse_length(all_lines, i)
        if length is None or abs(gain := line.off(length)) != 1:
            continue
        swaps = _swaps(text, line, gain)
        if len(swaps) == 1 and swaps[0].rule.id not in disabled:
            found += swaps
    return found


def _swaps(text: str, line: Line, gain: int) -> list[MetreSwap]:
    rules = [rule for rule in METRE_RULES if rule.gain == gain]
    find = _separated if gain > 0 else _attached
    return [
        swap
        for k in range(len(line))
        for rule in rules
        if (swap := find(text, line, k, rule)) is not None
    ]


def _separated(text: str, line: Line, k: int, rule: MetreRule) -> MetreSwap | None:
    """པའི → པ་ཡི, དགའི → དགའ་ཡི."""
    start, end = line.syllables[k]
    syllable = text[start:end]
    stem = syllable[: -len(rule.joined)]
    if not stem or not syllable.endswith(rule.joined):
        return None
    if rule.joined == "ས" and syllable not in _AGENTIVE:
        return None
    if len(stem) > 1 and _LETTER.match(stem[-1]):  # the འ of དགའ is not written before འི
        kept = "འ"
    elif _OPEN.fullmatch(stem):
        kept = ""
    else:
        return None
    at = end - len(rule.joined)
    return MetreSwap(at, end, rule.joined, kept + TSHEG + rule.separate, rule)


def _attached(text: str, line: Line, k: int, rule: MetreRule) -> MetreSwap | None:
    """པ་ཡི → པའི, དགའ་ཡི → དགའི."""
    start, end = line.syllables[k]
    if k == 0 or text[start:end] != rule.separate:
        return None
    before_start, before_end = line.syllables[k - 1]
    before = text[before_start:before_end]
    if text[before_end:start] != TSHEG or not _OPEN.fullmatch(before):
        return None
    if k + 1 < len(line):
        after = text[slice(*line.syllables[k + 1])]
        if after in _WORD_BEFORE.get(rule.separate, ()):
            return None
    at = before_end - (len(before) > 1 and before.endswith("འ"))
    return MetreSwap(at, end, text[at:end], rule.joined, rule)
