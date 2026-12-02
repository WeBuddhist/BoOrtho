"""BoOrtho: normalize the orthography of Tibetan texts."""

from boortho.changelog import ChangeRecord, EntryRef
from boortho.check import ERROR, WARNING, Finding, check_lexicons
from boortho.lexicon import REPLACEMENT_TYPES
from boortho.normalize import NormalizationResult, normalize

__all__ = [
    "ERROR",
    "REPLACEMENT_TYPES",
    "WARNING",
    "ChangeRecord",
    "EntryRef",
    "Finding",
    "NormalizationResult",
    "check_lexicons",
    "normalize",
]
