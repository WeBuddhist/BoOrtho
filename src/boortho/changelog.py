"""The change-log record type."""

from __future__ import annotations

from dataclasses import dataclass

APPLIED = "applied"
SUGGESTED = "suggested"


@dataclass(frozen=True)
class EntryRef:
    """Points at the lexicon entry used: lexicon name and row (line number)."""

    lexicon: str
    row: int


@dataclass(frozen=True)
class ChangeRecord:
    """One replacement or suggestion.

    `start` and `end` are code-point offsets into the original text. `source`
    is the form as it appears in the text; `target` the form as written in the
    lexicon. `builds_on` is the id of an earlier record this one builds on.
    """

    id: int
    start: int
    end: int
    source: str
    target: str
    replacement_type: str
    entry: EntryRef
    status: str = APPLIED
    builds_on: int | None = None
