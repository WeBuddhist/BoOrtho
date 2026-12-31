"""One callable per lexicon replacement type.

Each function is a thin wrapper over `normalize` with a single enabled type, so
its text and change log are exactly `normalize(types=[<that type>])`, including
the single-syllable gate and user lexicons.

Each function runs one type on its own. To run several, give `normalize` their
types and it runs them in `boortho.PASS_ORDER`; calling these one after another
in some other order can miss changes.
"""

from __future__ import annotations

import os
from collections.abc import Iterable

from boortho.homophones import SpellingModel
from boortho.lexicon import LexiconPath
from boortho.lookalikes import SyllableModel
from boortho.normalize import NormalizationResult, normalize
from boortho.parallels import Passages
from boortho.segment import Segmenter
from boortho.tshegs import TshegModel


def _fix_type(
    replacement_type: str,
    text: str,
    lexicon: LexiconPath | Iterable[LexiconPath] | None,
    replace: bool,
    segmenter: Segmenter | None,
) -> NormalizationResult:
    lexicons = {replacement_type: lexicon} if lexicon is not None else None
    return normalize(
        text,
        types=[replacement_type],
        lexicons=lexicons,
        replace=replace,
        segmenter=segmenter,
    )


def fix_abbreviations(
    text: str,
    lexicon: LexiconPath | Iterable[LexiconPath] | None = None,
    replace: bool = False,
    segmenter: Segmenter | None = None,
) -> NormalizationResult:
    """Expand abbreviations; equal to `normalize(text, types=["abbreviation"])`.

    `lexicon` is an optional user lexicon file, or several, extending the
    bundled one (or used alone when `replace` is set).
    """
    return _fix_type("abbreviation", text, lexicon, replace, segmenter)


def fix_variants(
    text: str,
    lexicon: LexiconPath | Iterable[LexiconPath] | None = None,
    replace: bool = False,
    segmenter: Segmenter | None = None,
) -> NormalizationResult:
    """Normalize variant spellings; equal to `normalize(text, types=["variant-spelling"])`.

    Arguments as for `fix_abbreviations`.
    """
    return _fix_type("variant-spelling", text, lexicon, replace, segmenter)


def fix_archaic(
    text: str,
    lexicon: LexiconPath | Iterable[LexiconPath] | None = None,
    replace: bool = False,
    segmenter: Segmenter | None = None,
) -> NormalizationResult:
    """Modernize archaic spellings; equal to `normalize(text, types=["archaic"])`.

    Arguments as for `fix_abbreviations`.
    """
    return _fix_type("archaic", text, lexicon, replace, segmenter)


def fix_old_tibetan(
    text: str,
    lexicon: LexiconPath | Iterable[LexiconPath] | None = None,
    replace: bool = False,
    segmenter: Segmenter | None = None,
) -> NormalizationResult:
    """Rewrite Old Tibetan spellings; equal to `normalize(text, types=["old-tibetan"])`.

    Arguments as for `fix_abbreviations`.
    """
    return _fix_type("old-tibetan", text, lexicon, replace, segmenter)


def fix_visarga(text: str, disable: Iterable[str] = ()) -> NormalizationResult:
    """Tell ཿ from ༔; equal to `normalize(text, types=["visarga"])`."""
    return normalize(text, types=["visarga"], disable=disable)


def fix_homophones(
    text: str,
    disable: Iterable[str] = (),
    spelling_model: SpellingModel | None = None,
) -> NormalizationResult:
    """Correct misspelt homophones; equal to `normalize(text, types=["homophone"])`.

    Needs the `homophones` extra, unless `spelling_model` is given.
    """
    return normalize(
        text, types=["homophone"], disable=disable, spelling_model=spelling_model
    )


def fix_tshegs(
    text: str,
    from_ocr: bool = False,
    disable: Iterable[str] = (),
    tsheg_model: TshegModel | None = None,
) -> NormalizationResult:
    """Find lost and misplaced tshegs; equal to `normalize(text, types=["tsheg"])`.

    They are only suggested, unless `from_ocr` is set: then those the model is sure
    of are applied. Needs the `tshegs` extra, unless `tsheg_model` is given.
    """
    return normalize(
        text,
        types=["tsheg"],
        disable=disable,
        tsheg_model=tsheg_model,
        from_ocr=from_ocr,
    )


def fix_parallels(
    text: str,
    passages: Passages | str | os.PathLike[str],
    disable: Iterable[str] = (),
) -> NormalizationResult:
    """Find what other texts write otherwise in the same passage; equal to
    `normalize(text, types=["parallel"], passages=passages)`.

    It is only suggested. `passages` is an index of your own corpus, or its
    directory: see `boortho.passage_index`.
    """
    return normalize(text, types=["parallel"], disable=disable, passages=passages)


def fix_lookalikes(
    text: str,
    disable: Iterable[str] = (),
    syllable_model: SyllableModel | None = None,
) -> NormalizationResult:
    """Find letters taken for similar ones; equal to
    `normalize(text, types=["look-alike"])`.

    They are only suggested. Needs the `look-alikes` extra, unless
    `syllable_model` is given.
    """
    return normalize(
        text, types=["look-alike"], disable=disable, syllable_model=syllable_model
    )


def fix_grammar(text: str, disable: Iterable[str] = ()) -> NormalizationResult:
    """Find verbs and particles that do not suit the words around them; equal to
    `normalize(text, types=["grammar"])`. They are only suggested."""
    return normalize(text, types=["grammar"], disable=disable)
