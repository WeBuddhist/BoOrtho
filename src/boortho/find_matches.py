"""The public whole-text recognizer.

Where `lookup` answers whether one form is in the set, `find_matches` scans a
whole text and reports every in-set span it finds, without rewriting anything.
This is the "suggestions without applying" surface a downstream pipeline calls
to show a reader what BoOrtho would change and let it decide.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping

from boortho.normalizer import Normalizer, Paths
from boortho.order import DEFAULT_TYPES
from boortho.results import TextMatch
from boortho.segment import Segmenter

__all__ = ["TextMatch", "find_matches"]


def find_matches(
    text: str,
    types: str | Iterable[str] = DEFAULT_TYPES,
    lexicons: Mapping[str, Paths] | None = None,
    replace: bool = False,
    segmenter: Segmenter | None = None,
    *,
    disable: Iterable[str] = (),
) -> list[TextMatch]:
    """Recognize every form in a whole text that BoOrtho would normalize.

    The arguments mean exactly what they mean in `boortho.normalize`. Each
    enabled type scans the text as given, not another type's output, so a span
    may be recognized by more than one; every match is returned. The list is
    ordered by start position in the original text (ties keep pass order).

    Each match's `applicable` is set by the single-syllable gate, the same one
    `normalize` honors: a single-syllable match is applicable only where it is a
    whole segmented word. Gated-out matches are kept in the list with
    `applicable=False`.

    Particles are not reported here: see `boortho.particle_preview`.
    """
    return Normalizer(
        types, lexicons, replace, segmenter, disable=disable
    ).find_matches(text)
