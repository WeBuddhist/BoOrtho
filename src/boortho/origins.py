"""Where each part of the text being normalized comes from in the original.

Each pass rewrites the previous pass's output, but every change-log record
points into the original text. So the current text is kept as a run of
pieces. A piece is either untouched original text, mapped character for
character, or text produced by a replacement, which stands as a whole for an
original span.

A match in a later pass maps to the original text like this:

- In untouched text, it gets its own original span.
- Where it touches produced text, its span widens to cover the whole original
  span of each earlier replacement it touches. A match inside the text of one
  earlier replacement therefore gets exactly that replacement's span, and a
  match that straddles produced and untouched text, or covers several earlier
  replacements, gets the union.
- It builds on the replacement that produced the first (leftmost) produced
  character it covers. Any other replacement it covers lies inside its span.

Once a match is applied, everything in its span (its target, and what is left
of the produced text it touched) stands for that span as a whole. Two applied
matches of one pass whose spans overlap (each straddles part of the same
earlier replacement) both get the union of their spans. So the spans of
applied records are always nested or disjoint, which is what lets the change
log be undone last first.
"""

from __future__ import annotations

from bisect import bisect_right
from collections.abc import Sequence
from dataclasses import dataclass, replace
from itertools import accumulate


@dataclass(frozen=True)
class Edit:
    """What one pass did at one match, as the origin map needs it.

    [start, end) are offsets into the pass's input text. `written_length` is
    the length of the text written in place of that span, or None when the
    match is only suggested and leaves the text as it is. `record_id` is the
    id of the match's change-log record.
    """

    start: int
    end: int
    written_length: int | None
    record_id: int


@dataclass(frozen=True)
class Origin:
    """A match's span in the original text, and the record it builds on."""

    start: int
    end: int
    builds_on: int | None


@dataclass(frozen=True)
class _Piece:
    """A run of the current text and the original span it stands for.

    `current_length` is its length in the current text. [original_start,
    original_end) is a span of the original text: for untouched text the
    same characters, for produced text the whole span it replaced.
    """

    current_length: int
    original_start: int
    original_end: int
    producer: int | None  # the record that wrote it; None for untouched text


class OriginMap:
    """Ties the current text, pass after pass, to the original text."""

    def __init__(self, length: int) -> None:
        self._replace_pieces([_Piece(length, 0, length, None)] if length else [])

    def _replace_pieces(self, pieces: list[_Piece]) -> None:
        """Make `pieces` the current text, and recompute where each starts."""
        self._pieces = pieces
        # _offsets[i] is where piece i starts in the current text; the last
        # item is the length of the current text.
        self._offsets = list(accumulate((p.current_length for p in pieces), initial=0))

    def apply(self, edits: Sequence[Edit]) -> list[Origin]:
        """Map one pass's edits, in text order, to the original text.

        The applied edits then become part of the current text.
        """
        origins = [self._origin(edit.start, edit.end) for edit in edits]
        applied = [i for i, edit in enumerate(edits) if edit.written_length is not None]
        self._join_overlapping(origins, applied)

        pieces = []
        copied_to = 0
        for i in applied:
            edit, origin = edits[i], origins[i]
            pieces.extend(self._slice(copied_to, edit.start))
            if edit.written_length:
                pieces.append(
                    _Piece(
                        edit.written_length, origin.start, origin.end, edit.record_id
                    )
                )
            copied_to = edit.end
        pieces.extend(self._slice(copied_to, self._offsets[-1]))
        spans = [(origins[i].start, origins[i].end) for i in applied]
        self._replace_pieces(_widen_leftovers(pieces, spans))
        return origins

    def _origin(self, start: int, end: int) -> Origin:
        first = bisect_right(self._offsets, start) - 1
        last = bisect_right(self._offsets, end - 1) - 1
        head, tail = self._pieces[first], self._pieces[last]
        if head.producer is None:
            start = head.original_start + start - self._offsets[first]
        else:
            start = head.original_start
        if tail.producer is None:
            end = tail.original_start + end - self._offsets[last]
        else:
            end = tail.original_end
        covered = self._pieces[first:last]
        covered.append(tail)
        builds_on = next((p.producer for p in covered if p.producer is not None), None)
        return Origin(start, end, builds_on)

    def _slice(self, start: int, end: int) -> list[_Piece]:
        """The pieces of the current text in [start, end), cut to fit."""
        sliced = []
        i = bisect_right(self._offsets, start) - 1
        while start < end and self._offsets[i] < end:
            piece = self._pieces[i]
            low = max(start, self._offsets[i])
            high = min(end, self._offsets[i + 1])
            if piece.producer is None:
                original = piece.original_start + low - self._offsets[i]
                sliced.append(_Piece(high - low, original, original + high - low, None))
            else:
                sliced.append(replace(piece, current_length=high - low))
            i += 1
        return sliced

    @staticmethod
    def _join_overlapping(origins: list[Origin], applied: list[int]) -> None:
        """Give applied edits whose spans overlap the union of their spans."""
        groups: list[tuple[list[int], int]] = []  # (members, end of the union)
        for i in applied:
            if groups and origins[i].start < groups[-1][1]:
                members, end = groups[-1]
                groups[-1] = ([*members, i], max(end, origins[i].end))
            else:
                groups.append(([i], origins[i].end))
        for members, end in groups:
            if len(members) > 1:
                start = origins[members[0]].start
                for j in members:
                    origins[j] = replace(origins[j], start=start, end=end)


def _widen_leftovers(
    pieces: list[_Piece], spans: list[tuple[int, int]]
) -> list[_Piece]:
    """Produced text inside an applied span now stands for that whole span."""
    widened = []
    j = 0
    for piece in pieces:
        if piece.producer is not None:
            while j < len(spans) and spans[j][1] <= piece.original_start:
                j += 1
            if (
                j < len(spans)
                and spans[j][0] <= piece.original_start
                and piece.original_end <= spans[j][1]
            ):
                piece = replace(
                    piece, original_start=spans[j][0], original_end=spans[j][1]
                )
        widened.append(piece)
    return widened
