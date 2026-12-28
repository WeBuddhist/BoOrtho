"""What one pass does to one text.

A pass reads a text and proposes changes to it. Every pass, whatever its rules
look like, answers with the same `Proposal`s, so one piece of code applies them
and logs them (see `boortho.normalizer`).
"""

from __future__ import annotations

from collections.abc import Callable, Iterable
from dataclasses import dataclass

from boortho.canonical import CanonicalText
from boortho.changelog import APPLIED, SUGGESTED, ChangeRecord, EntryRef, RuleRef
from boortho.lexicon import Entry
from boortho.matching import Matcher, gate
from boortho.origins import Edit, Origin
from boortho.segment import Segmenter


@dataclass(frozen=True)
class Proposal:
    """One change a pass proposes, in the pass's own input text.

    [start, end) are offsets into the pass's input text (the previous pass's
    output), `source` is the text found there and `target` what the rule wants
    instead. A SUGGESTED proposal is logged and the text is left as it is.
    """

    start: int
    end: int
    source: str
    target: str
    status: str
    rule: EntryRef | RuleRef

    def edit(self, record_id: int) -> Edit:
        """This proposal as an edit of the pass's input text."""
        written_length = len(self.target) if self.status == APPLIED else None
        return Edit(self.start, self.end, written_length, record_id)

    def change_record(
        self, record_id: int, origin: Origin, replacement_type: str
    ) -> ChangeRecord:
        """This proposal's change-log record, at its `origin` in the original text."""
        return ChangeRecord(
            id=record_id,
            start=origin.start,
            end=origin.end,
            source=self.source,
            target=self.target,
            replacement_type=replacement_type,
            entry=self.rule,
            status=self.status,
            builds_on=origin.builds_on,
        )


# A pass, ready to run: the text in, its proposals out, in text order.
Pass = Callable[[str], list[Proposal]]


@dataclass(frozen=True)
class EntryMatch:
    """A lexicon entry found in a text, and whether it may be acted on there."""

    start: int
    end: int
    source: str
    entry: Entry
    applicable: bool = True


def find_entries(
    text: str, matcher: Matcher, segmenter: Callable[[], Segmenter]
) -> list[EntryMatch]:
    """Every entry of one lexicon found in `text`, in text order.

    Matching is done in the canonical form and mapped back, so the spans index
    `text` itself. `applicable` is decided by the single-syllable gate, which
    consults `segmenter` only when this matcher holds a single-syllable entry.
    """
    canonical = CanonicalText.of(text)
    matches = []
    for match in matcher.find(canonical.text):
        start, end = canonical.original_span(match.start, match.end)
        matches.append(EntryMatch(start, end, text[start:end], match.entry))
    flags = gate(matches, text, matcher.has_single_syllable, segmenter)
    return [
        m if ok else EntryMatch(m.start, m.end, m.source, m.entry, applicable=False)
        for m, ok in zip(matches, flags)
    ]


def lexicon_proposals(
    text: str, matcher: Matcher, segmenter: Callable[[], Segmenter]
) -> list[Proposal]:
    """A lexicon pass: what one type's lexicon proposes on `text`.

    The target is proposed as written in the lexicon. An ambiguous entry is
    only suggested. A match the gate rules out is dropped entirely, so it
    leaves no change-log record.
    """
    return [
        Proposal(
            m.start,
            m.end,
            m.source,
            m.entry.target,
            SUGGESTED if m.entry.ambiguous else APPLIED,
            m.entry.ref,
        )
        for m in find_entries(text, matcher, segmenter)
        if m.applicable
    ]


def rewrite(text: str, proposals: Iterable[Proposal]) -> str:
    """`text` with the applied proposals written in; the rest is unchanged."""
    pieces = []
    copied_to = 0
    for proposal in proposals:
        if proposal.status == APPLIED:
            pieces += [text[copied_to : proposal.start], proposal.target]
            copied_to = proposal.end
    pieces.append(text[copied_to:])
    return "".join(pieces)
