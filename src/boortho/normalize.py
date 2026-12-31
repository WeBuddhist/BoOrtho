"""The public normalization function."""

from __future__ import annotations

import os
from collections.abc import Iterable, Mapping

from boortho.homophones import SpellingModel
from boortho.lookalikes import SyllableModel
from boortho.normalizer import Normalizer, Paths
from boortho.order import DEFAULT_TYPES
from boortho.parallels import Passages
from boortho.results import NormalizationResult
from boortho.segment import Segmenter
from boortho.tshegs import TshegModel

__all__ = ["NormalizationResult", "normalize"]


def normalize(
    text: str,
    types: str | Iterable[str] = DEFAULT_TYPES,
    lexicons: Mapping[str, Paths] | None = None,
    replace: bool = False,
    segmenter: Segmenter | None = None,
    *,
    disable: Iterable[str] = (),
    word_lists: Mapping[str, Paths] | None = None,
    spelling_model: SpellingModel | None = None,
    tsheg_model: TshegModel | None = None,
    from_ocr: bool = False,
    syllable_model: SyllableModel | None = None,
    passages: Passages | str | os.PathLike[str] | None = None,
) -> NormalizationResult:
    """Normalize a Tibetan text.

    Each enabled type runs as one pass on the previous pass's output, in the
    fixed order of `boortho.PASS_ORDER`, whatever order `types` is given in.
    Every change-log record points into the original text and names the rule
    behind it (`record.rule_id`); a record that rewrites text an earlier
    replacement produced builds on it (see `boortho.origins`).

    A single-syllable source form is only applied where it stands as a whole
    segmented word; where it falls inside a longer word it is skipped silently,
    leaving no change-log record (see `boortho.matching.gate`). When
    `segmenter` is omitted and one is needed, the default backend is built once
    via `default_segmenter`, which raises `SegmenterUnavailableError` if none
    is installed.

    See `Normalizer` for the arguments. To normalize many texts, build one
    `Normalizer` and call its `normalize`.
    """
    return Normalizer(
        types,
        lexicons,
        replace,
        segmenter,
        disable=disable,
        word_lists=word_lists,
        spelling_model=spelling_model,
        tsheg_model=tsheg_model,
        from_ocr=from_ocr,
        syllable_model=syllable_model,
        passages=passages,
    ).normalize(text)
