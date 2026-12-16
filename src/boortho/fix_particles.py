"""The public particle-fix function, with the shared result and change log."""

from __future__ import annotations

from collections.abc import Iterable

from boortho.changelog import APPLIED, SUGGESTED, ChangeRecord, RuleRef
from boortho.normalize import NormalizationResult
from boortho.particles import _grouped_edits, _overlaps
from boortho.protect import protected_spans
from boortho.segment import Segmenter

PARTICLE = "particle"


def fix_particles(
    text: str,
    segmenter: Segmenter | None = None,
    groups: Iterable[str] | None = None,
    protect: bool = False,
) -> NormalizationResult:
    """Fix the grammatical particles of a Tibetan text.

    Returns the same result type as `normalize`. Each swap made is an APPLIED
    record with replacement_type "particle", the found form as `source`, the
    expected form as `target`, and a span in the original text. Each swap the
    rule wanted but did not make (inside a protected span; only possible with
    `protect=True`) is a SUGGESTED record in the same log, and the text is left
    as it was there. A record's `entry` is a `RuleRef` naming the rule group.
    Records are in text order.

    `segmenter` must be a `TaggedSegmenter` (it needs `tokens()`), else
    TypeError; when omitted the default backend is built and
    `SegmenterUnavailableError` is raised if none is installed. `groups` are
    the enabled rule groups (default: all); an unknown name is a ValueError.
    """
    grouped = _grouped_edits(text, segmenter, groups)
    spans = [(s.start, s.end) for s in protected_spans(text)] if protect and grouped else []
    change_log: list[ChangeRecord] = []
    pieces: list[str] = []
    at = 0
    for i, (group, edit) in enumerate(grouped, start=1):
        status = SUGGESTED if _overlaps(edit.start, edit.end, spans) else APPLIED
        change_log.append(
            ChangeRecord(
                id=i,
                start=edit.start,
                end=edit.end,
                source=edit.found,
                target=edit.expected,
                replacement_type=PARTICLE,
                entry=RuleRef(group),
                status=status,
            )
        )
        if status == APPLIED:
            pieces.append(text[at : edit.start])
            pieces.append(edit.expected)
            at = edit.end
    pieces.append(text[at:])
    return NormalizationResult("".join(pieces), change_log)
