"""Syllable matching: whole syllables only, left to right, longest entry first.

Text is split into tokens. A syllable token is a maximal run of Tibetan
syllable characters; every other character (tsheg, shad, space, newline,
anything non-Tibetan) is a token of its own. A lexicon source is tokenized
the same way, so an entry can only ever match a run of whole tokens, and
the tsheg between the syllables of a multi-syllable entry must be there.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

from boortho.canonical import canonicalize, is_syllable_char
from boortho.lexicon import Entry


def tokenize(text: str) -> list[tuple[int, int]]:
    """(start, end) of each token in `text`."""
    spans = []
    start = 0
    length = len(text)
    while start < length:
        end = start + 1
        if is_syllable_char(text[start]):
            while end < length and is_syllable_char(text[end]):
                end += 1
        spans.append((start, end))
        start = end
    return spans


@dataclass(frozen=True)
class Match:
    """An entry matched at [start, end) of the canonical text."""

    start: int
    end: int
    entry: Entry


class Matcher:
    """Entries keyed by their canonical source tokens.

    Entries are given lowest precedence first: on a clash of canonical
    source, the later entry wins.
    """

    def __init__(self, entries: Iterable[Entry]) -> None:
        self._entries: dict[tuple[str, ...], Entry] = {}
        for entry in entries:
            form = canonicalize(entry.source)
            key = tuple(form[s:e] for s, e in tokenize(form))
            self._entries[key] = entry
        lengths: dict[str, set[int]] = {}
        for key in self._entries:
            lengths.setdefault(key[0], set()).add(len(key))
        # For each first token, the token counts to try, longest first.
        self._lengths = {
            first: sorted(counts, reverse=True) for first, counts in lengths.items()
        }

    def find(self, text: str) -> list[Match]:
        """Scan canonical `text` left to right; the longest match wins."""
        spans = tokenize(text)
        tokens = [text[s:e] for s, e in spans]
        matches = []
        i = 0
        while i < len(tokens):
            for count in self._lengths.get(tokens[i], ()):
                after = i + count
                entry = self._entries.get(tuple(tokens[i:after]))
                if entry is not None:
                    matches.append(Match(spans[i][0], spans[after - 1][1], entry))
                    i = after
                    break
            else:
                i += 1
        return matches
