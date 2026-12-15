"""BoOrtho: normalize the orthography of Tibetan texts."""

from boortho.changelog import APPLIED, SUGGESTED, ChangeRecord, EntryRef
from boortho.check import ERROR, WARNING, Finding, check_lexicons
from boortho.lexicon import (
    REPLACEMENT_TYPES,
    LexiconError,
    bundled_lexicon_file,
    load_bundled_lexicon,
)
from boortho.lookup import LookupMatch, LookupResult, lookup
from boortho.normalize import NormalizationResult, normalize
from boortho.segment import (
    Segmenter,
    SegmenterUnavailableError,
    Span,
    default_segmenter,
)

__all__ = [
    "APPLIED",
    "ERROR",
    "REPLACEMENT_TYPES",
    "SUGGESTED",
    "WARNING",
    "ChangeRecord",
    "EntryRef",
    "Finding",
    "LexiconError",
    "LookupMatch",
    "LookupResult",
    "NormalizationResult",
    "Segmenter",
    "SegmenterUnavailableError",
    "Span",
    "bundled_lexicon_file",
    "check_lexicons",
    "default_segmenter",
    "load_bundled_lexicon",
    "lookup",
    "normalize",
]
