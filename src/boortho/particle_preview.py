"""`particle_preview`: the non-mutating companion of `fix_particles`."""

from __future__ import annotations

from collections.abc import Iterable, Mapping

from boortho.normalizer import Normalizer, Paths
from boortho.order import PARTICLE
from boortho.results import ParticleEdit
from boortho.segment import Segmenter

__all__ = ["ParticleEdit", "particle_preview"]


def particle_preview(
    text: str,
    segmenter: Segmenter | None = None,
    groups: Iterable[str] | None = None,
    protect: bool = False,
    *,
    disable: Iterable[str] = (),
    word_lists: Mapping[str, Paths] | None = None,
) -> list[ParticleEdit]:
    """Preview the particle swaps `fix_particles` would propose, changing nothing.

    The particle analog of `find_matches`. Takes the same arguments as
    `fix_particles` and returns, in text order, one `ParticleEdit` per proposed
    swap: its APPLIED edits are exactly the swaps `fix_particles` makes and its
    SUGGESTED edits are exactly the SUGGESTED records it logs. The text is never
    modified and no changed text is returned.
    """
    return Normalizer(
        PARTICLE,
        segmenter=segmenter,
        groups=groups,
        protect=protect,
        disable=disable,
        word_lists=word_lists,
    ).particle_edits(text)
