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
class RuleRef:
    """Points at the particle rule group that made or suggested a change.

    A particle record has no lexicon entry, so its `entry` is a `RuleRef`
    naming the group (for example "genitive") instead of an `EntryRef`.
    """

    group: str


@dataclass(frozen=True)
class ChangeRecord:
    """One replacement or suggestion.

    `start` and `end` are code-point offsets into the original text. `source`
    is the form as it appears in the text; `target` the form as written in the
    lexicon. `builds_on` is the id of an earlier record this one builds on.
    `replacement_type` is a lexicon type, or "particle" for a particle fix, in
    which case `entry` is a `RuleRef` rather than an `EntryRef`.
    """

    id: int
    start: int
    end: int
    source: str
    target: str
    replacement_type: str
    entry: EntryRef | RuleRef
    status: str = APPLIED
    builds_on: int | None = None
