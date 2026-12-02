"""BoOrtho: normalize the orthography of Tibetan texts."""

from boortho.changelog import ChangeRecord, EntryRef
from boortho.lexicon import REPLACEMENT_TYPES
from boortho.normalize import NormalizationResult, normalize

__all__ = [
    "REPLACEMENT_TYPES",
    "ChangeRecord",
    "EntryRef",
    "NormalizationResult",
    "normalize",
]
