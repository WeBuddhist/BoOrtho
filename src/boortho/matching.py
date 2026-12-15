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

from boortho.canonical import canonicalize, is_syllable_char, syllable_spans
from boortho.lexicon import Entry
from boortho.lexicon_format import strip_tsheg


def tokenize(text: str) -> list[tuple[int, int]]:
    """(start, end) of each token in `text`."""
    return syllable_spans(text, is_syllable_char)


@dataclass(frozen=True)
class CanonicalMatch:
    """An entry matched in the canonical text.

    [start, end) are offsets into the canonical text the matcher scanned, not
    into the text being normalized; a pass maps them back (see `PassMatch`).
    """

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

    def entry_for(self, form: str) -> Entry | None:
        """The entry whose canonical source tokens are exactly `form`'s, or None.

        Unlike `find`, this recognizes `form` as a whole rather than a span
        within a text, so a form is in the set only when it matches an entry
        end to end. A trailing tsheg on `form` is not significant, just as it
        is not on a lexicon source.
        """
        canonical = canonicalize(strip_tsheg(form))
        key = tuple(canonical[s:e] for s, e in tokenize(canonical))
        return self._entries.get(key)

    def find(self, text: str) -> list[CanonicalMatch]:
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
                    matches.append(
                        CanonicalMatch(spans[i][0], spans[after - 1][1], entry)
                    )
                    i = after
                    break
            else:
                i += 1
        return matches
