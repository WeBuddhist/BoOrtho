"""The change-log record type."""

from __future__ import annotations

from dataclasses import dataclass

APPLIED = "applied"
SUGGESTED = "suggested"


@dataclass(frozen=True)
class EntryRef:
    """Points at the lexicon entry used: lexicon name and row (line number).

    `id` is the entry's persistent rule id. The row changes when the file is
    edited, the id never does. An entry of a user lexicon with no `id` column
    gets `<lexicon>:<row>`, which is only as stable as the file.
    """

    lexicon: str
    row: int
    id: str


@dataclass(frozen=True)
class RuleRef:
    """Points at the rule that made or suggested a change, when it is code
    rather than a lexicon entry.

    `group` is the family the rule belongs to (for example "genitive") and
    `id` its persistent rule id (for example "PAR-GEN-KYI").
    """

    group: str
    id: str


@dataclass(frozen=True)
class ChangeRecord:
    """One replacement or suggestion.

    `start` and `end` are code-point offsets into the original text. `source`
    is the form as it appears in the text; `target` the form as written in the
    lexicon. `builds_on` is the id of an earlier record this one builds on.
    `replacement_type` is the pass that made it (see `boortho.order`). `entry`
    is an `EntryRef` for a lexicon entry and a `RuleRef` for any other rule;
    either way `rule_id` is the id to look up with `boortho.explain`.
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

    @property
    def rule_id(self) -> str:
        """The persistent id of the rule behind this record."""
        return self.entry.id
