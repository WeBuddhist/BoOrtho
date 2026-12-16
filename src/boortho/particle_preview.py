"""`particle_preview`: the non-mutating companion of `fix_particles`."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

from boortho.changelog import APPLIED, SUGGESTED
from boortho.particles import _grouped_edits, _overlaps
from boortho.protect import protected_spans
from boortho.segment import Segmenter


@dataclass(frozen=True)
class ParticleEdit:
    """One particle swap that `fix_particles` would propose.

    `[start, end)` is the half-open span in the ORIGINAL text and `found` is
    the form there, so `found == text[start:end]`; `expected` is the form the
    rule wants and `group` the rule group that wants it. `status` is APPLIED
    when `fix_particles` would make the swap and SUGGESTED when it would only
    record it (the span lies inside a protected span; only with `protect=True`).
    """

    start: int
    end: int
    found: str
    expected: str
    group: str
    status: str

    @property
    def applicable(self) -> bool:
        """Whether `fix_particles` would act on this edit (status APPLIED)."""
        return self.status == APPLIED


def particle_preview(
    text: str,
    segmenter: Segmenter | None = None,
    groups: Iterable[str] | None = None,
    protect: bool = False,
) -> list[ParticleEdit]:
    """Preview the particle swaps `fix_particles` would propose, changing nothing.

    The particle analog of `find_matches`. Takes the same arguments as
    `fix_particles` and returns, in text order, one `ParticleEdit` per proposed
    swap: its APPLIED edits are exactly the swaps `fix_particles` makes and its
    SUGGESTED edits are exactly the SUGGESTED records it logs. The text is never
    modified and no changed text is returned.

    `segmenter` must be a `TaggedSegmenter`, else TypeError; when omitted the
    default backend is built and `SegmenterUnavailableError` is raised if none
    is installed. An unknown group name is a ValueError.
    """
    grouped = _grouped_edits(text, segmenter, groups)
    spans = [(s.start, s.end) for s in protected_spans(text)] if protect and grouped else []
    return [
        ParticleEdit(
            start=edit.start,
            end=edit.end,
            found=edit.found,
            expected=edit.expected,
            group=group,
            status=SUGGESTED if _overlaps(edit.start, edit.end, spans) else APPLIED,
        )
        for group, edit in grouped
    ]
