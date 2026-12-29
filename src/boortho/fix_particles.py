"""The public particle-fix function, with the shared result and change log."""

from __future__ import annotations

from collections.abc import Iterable, Mapping

from boortho.normalizer import Normalizer, Paths
from boortho.order import PARTICLE
from boortho.results import NormalizationResult
from boortho.segment import Segmenter


def fix_particles(
    text: str,
    segmenter: Segmenter | None = None,
    groups: Iterable[str] | None = None,
    protect: bool = False,
    *,
    disable: Iterable[str] = (),
    word_lists: Mapping[str, Paths] | None = None,
) -> NormalizationResult:
    """Fix the grammatical particles of a Tibetan text.

    Equal to `normalize(text, types="particle")`, with two more options.
    `groups` are the enabled rule groups (default: all); an unknown name is a
    ValueError. With `protect`, a swap inside a mantra or a bracketed quotation
    is a SUGGESTED record and the text is left as it was there.

    Each swap made is an APPLIED record with the found form as `source`, the
    expected form as `target`, and a span in the original text. A record's
    `entry` is a `RuleRef` naming the rule group and the rule's id. Records are
    in text order.

    `segmenter` must be a `TaggedSegmenter` (it needs `tokens()`), else
    TypeError; when omitted the default backend is built and
    `SegmenterUnavailableError` is raised if none is installed.
    """
    return Normalizer(
        PARTICLE,
        segmenter=segmenter,
        groups=groups,
        protect=protect,
        disable=disable,
        word_lists=word_lists,
    ).normalize(text)
