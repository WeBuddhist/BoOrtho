"""Canonical Unicode form for matching, with a map back to the original text.

The text is cut into clusters: a Tibetan syllable character followed by the
characters that stack on it (subjoined letters, vowel signs and other
marks). Each cluster is canonicalized on its own:

1. Decomposition: NFD, after mapping the two deprecated compatibility
   vowels U+0F77 and U+0F79 to their decompositions. So U+0F73 becomes
   U+0F71 U+0F72, U+0F57 becomes U+0F56 U+0FB7, and so on.
2. Stack order: the characters after the head are stably sorted into a
   fixed order. Subjoined letters come first, then marks in canonical
   combining class order (a-chung, vowels, u, tsa-phru, ...), then the
   class-0 marks anusvara and visarga. NFD alone only reorders marks with a
   non-zero class, so it leaves e.g. a vowel typed before a subjoined
   letter, or a vowel typed after the anusvara, where it is.

Characters outside clusters (tsheg, shad, spaces, non-Tibetan text) are
left as NFD gives them, except the non-breaking tsheg U+0F0C, which separates
syllables just like the tsheg U+0F0B and is folded into it.
"""

from __future__ import annotations

import unicodedata
from collections.abc import Callable
from dataclasses import dataclass

TSHEG = "\u0f0b"
NON_BREAKING_TSHEG = "\u0f0c"

_COMPATIBILITY_VOWELS = {
    "ཷ": "ྲཱྀ",
    "ཹ": "ླཱྀ",
}

# Class-0 marks that stack on a letter, and where they sort in a stack.
_CLASS_ZERO_MARK_ORDER = {
    "ཾ": 240,  # anusvara
    "ཿ": 250,  # visarga
    "༾": 250,
    "༿": 250,
}


def _is_stacking(char: str) -> bool:
    """A character that attaches to the letter before it."""
    code = ord(char)
    return (
        0x0F71 <= code <= 0x0F84
        or 0x0F86 <= code <= 0x0F87
        or 0x0F8D <= code <= 0x0FBC
        or code in (0x0F18, 0x0F19, 0x0F35, 0x0F37, 0x0F39, 0x0F3E, 0x0F3F, 0x0FC6)
    )


def is_syllable_char(char: str) -> bool:
    """A letter, or a character that stacks on one: what syllables are made of.

    A stack is built on any of these, so syllable boundaries are always
    cluster boundaries.
    """
    code = ord(char)
    return code == 0x0F00 or 0x0F40 <= code <= 0x0F6C or _is_stacking(char)


def _stack_order(char: str) -> int:
    if 0x0F8D <= ord(char) <= 0x0FBC:
        return 0
    return unicodedata.combining(char) or _CLASS_ZERO_MARK_ORDER.get(char, 255)


def _canonical_cluster(cluster: str) -> str:
    if cluster == NON_BREAKING_TSHEG:
        return TSHEG
    for old, new in _COMPATIBILITY_VOWELS.items():
        cluster = cluster.replace(old, new)
    decomposed = unicodedata.normalize("NFD", cluster)
    if len(decomposed) < 2 or not is_syllable_char(decomposed[0]):
        return decomposed
    return decomposed[0] + "".join(sorted(decomposed[1:], key=_stack_order))


def syllable_spans(text: str, extends: Callable[[str], bool]) -> list[tuple[int, int]]:
    """Cut `text` into spans and return the (start, end) of each.

    A span that starts with a syllable character runs on over every next
    character `extends` accepts. Any other character is a span of its own.
    """
    spans = []
    start = 0
    length = len(text)
    while start < length:
        end = start + 1
        if is_syllable_char(text[start]):
            while end < length and extends(text[end]):
                end += 1
        spans.append((start, end))
        start = end
    return spans


def _clusters(text: str) -> list[tuple[int, int]]:
    """(start, end) of each cluster in `text`."""
    return syllable_spans(text, _is_stacking)


def canonicalize(text: str) -> str:
    """The canonical form of a text or lexicon form."""
    return "".join(_canonical_cluster(text[s:e]) for s, e in _clusters(text))


@dataclass(frozen=True)
class CanonicalText:
    """A text in canonical form, with every offset tied to the original text.

    `offsets[i]` is the original offset of the cluster that canonical
    character `i` comes from; `offsets[len(text)]` is the original length.
    """

    text: str
    offsets: tuple[int, ...]

    @classmethod
    def of(cls, original: str) -> CanonicalText:
        pieces = []
        offsets = []
        for start, end in _clusters(original):
            canonical = _canonical_cluster(original[start:end])
            pieces.append(canonical)
            offsets.extend([start] * len(canonical))
        offsets.append(len(original))
        return cls("".join(pieces), tuple(offsets))

    def original_span(self, start: int, end: int) -> tuple[int, int]:
        """Map a canonical span on cluster boundaries to the original text."""
        return self.offsets[start], self.offsets[end]
