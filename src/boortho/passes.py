"""One normalization pass: one replacement type over one text."""

from __future__ import annotations

from dataclasses import dataclass

from boortho.canonical import CanonicalText
from boortho.changelog import APPLIED, SUGGESTED, ChangeRecord
from boortho.lexicon import Entry
from boortho.matching import Matcher
from boortho.origins import Edit, Origin


@dataclass(frozen=True)
class PassMatch:
    """A match as one pass recorded it, in the pass's own input text.

    [start, end) are offsets into the pass's input text (the previous pass's
    output), `source` is the text found there and `status` says whether the
    entry was applied or only suggested. `normalize` turns each into an `Edit`
    for the origin map and a change-log record.
    """

    start: int
    end: int
    source: str
    entry: Entry
    status: str

    def edit(self, record_id: int) -> Edit:
        """This match as an edit of the pass's input text."""
        written_length = len(self.entry.target) if self.status == APPLIED else None
        return Edit(self.start, self.end, written_length, record_id)

    def change_record(
        self, record_id: int, origin: Origin, replacement_type: str
    ) -> ChangeRecord:
        """This match's change-log record, at its `origin` in the original text."""
        return ChangeRecord(
            id=record_id,
            start=origin.start,
            end=origin.end,
            source=self.source,
            target=self.entry.target,
            replacement_type=replacement_type,
            entry=self.entry.ref,
            status=self.status,
            builds_on=origin.builds_on,
        )


@dataclass(frozen=True)
class PassResult:
    text: str
    matches: list[PassMatch]


def run_pass(text: str, matcher: Matcher) -> PassResult:
    """Match `text` against one type's lexicon and rewrite the matches.

    Everything outside an applied match is copied unchanged. The target is
    inserted as written in the lexicon. A match of an ambiguous entry is
    recorded as suggested and its span is left as it is.
    """
    canonical = CanonicalText.of(text)
    matches = []
    pieces = []
    copied_to = 0
    for match in matcher.find(canonical.text):
        start, end = canonical.original_span(match.start, match.end)
        # An ambiguous entry is only suggested: the text keeps its source form.
        status = SUGGESTED if match.entry.ambiguous else APPLIED
        matches.append(PassMatch(start, end, text[start:end], match.entry, status))
        if status == APPLIED:
            pieces.append(text[copied_to:start])
            pieces.append(match.entry.target)
            copied_to = end
    pieces.append(text[copied_to:])
    return PassResult("".join(pieces), matches)
