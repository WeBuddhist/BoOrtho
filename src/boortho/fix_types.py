"""One callable per lexicon replacement type.

Each function is a thin wrapper over `normalize` with a single enabled type, so
its text and change log are exactly `normalize(types=[<that type>])`, including
the single-syllable gate and user lexicons.

Ordering is the caller's decision: each function runs one type on its own and
nothing here enforces or checks an order. As guidance only, the suggested order
is the lexicon passes first, then the model, and `fix_particles` last.
"""

from __future__ import annotations

from collections.abc import Mapping

from boortho.lexicon import LexiconPath
from boortho.normalize import NormalizationResult, normalize
from boortho.segment import Segmenter


def _fix_type(
    replacement_type: str,
    text: str,
    lexicon: LexiconPath | None,
    replace: bool,
    segmenter: Segmenter | None,
) -> NormalizationResult:
    lexicons: Mapping[str, LexiconPath] | None = (
        {replacement_type: lexicon} if lexicon is not None else None
    )
    return normalize(
        text,
        types=[replacement_type],
        lexicons=lexicons,
        replace=replace,
        segmenter=segmenter,
    )


def fix_abbreviations(
    text: str,
    lexicon: LexiconPath | None = None,
    replace: bool = False,
    segmenter: Segmenter | None = None,
) -> NormalizationResult:
    """Expand abbreviations; equal to `normalize(text, types=["abbreviation"])`.

    `lexicon` is an optional user lexicon file extending the bundled one (or
    used alone when `replace` is set). Ordering relative to other fixes is the
    caller's decision; nothing enforces one.
    """
    return _fix_type("abbreviation", text, lexicon, replace, segmenter)


def fix_variants(
    text: str,
    lexicon: LexiconPath | None = None,
    replace: bool = False,
    segmenter: Segmenter | None = None,
) -> NormalizationResult:
    """Normalize variant spellings; equal to `normalize(text, types=["variant-spelling"])`.

    Arguments as for `fix_abbreviations`.
    """
    return _fix_type("variant-spelling", text, lexicon, replace, segmenter)


def fix_archaic(
    text: str,
    lexicon: LexiconPath | None = None,
    replace: bool = False,
    segmenter: Segmenter | None = None,
) -> NormalizationResult:
    """Modernize archaic spellings; equal to `normalize(text, types=["archaic"])`.

    Arguments as for `fix_abbreviations`.
    """
    return _fix_type("archaic", text, lexicon, replace, segmenter)
