"""BoOrtho: normalize the orthography of Tibetan texts."""

from boortho.changelog import APPLIED, SUGGESTED, ChangeRecord, EntryRef, RuleRef
from boortho.check import ERROR, WARNING, Finding, check_lexicons
from boortho.lexicon import (
    REPLACEMENT_TYPES,
    LexiconError,
    bundled_lexicon_file,
    load_bundled_lexicon,
)
from boortho.find_matches import TextMatch, find_matches
from boortho.fix_particles import fix_particles
from boortho.fix_types import fix_abbreviations, fix_archaic, fix_variants
from boortho.particle_preview import ParticleEdit, particle_preview
from boortho.lookup import LookupMatch, LookupResult, lookup
from boortho.normalize import NormalizationResult, normalize
from boortho.segment import (
    Segmenter,
    TaggedSegmenter,
    SegmenterUnavailableError,
    Span,
    Token,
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
    "ParticleEdit",
    "RuleRef",
    "Segmenter",
    "TaggedSegmenter",
    "Token",
    "SegmenterUnavailableError",
    "Span",
    "TextMatch",
    "bundled_lexicon_file",
    "check_lexicons",
    "default_segmenter",
    "find_matches",
    "fix_abbreviations",
    "fix_archaic",
    "fix_particles",
    "fix_variants",
    "load_bundled_lexicon",
    "lookup",
    "normalize",
    "particle_preview",
]
