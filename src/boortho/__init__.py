"""BoOrtho: normalize the orthography of Tibetan texts."""

from boortho.catalogue import ACTIVE, RETIRED, SUGGESTION, Rule, explain, rules
from boortho.changelog import APPLIED, SUGGESTED, ChangeRecord, EntryRef, RuleRef
from boortho.check import ERROR, WARNING, Finding, check_lexicons
from boortho.homophones import Judgement, Preferred, SpellingModel
from boortho.lexicon import (
    LexiconError,
    bundled_lexicon_file,
    load_bundled_lexicon,
)
from boortho.find_matches import TextMatch, find_matches
from boortho.fix_particles import fix_particles
from boortho.fix_types import (
    fix_abbreviations,
    fix_archaic,
    fix_grammar,
    fix_homophones,
    fix_lookalikes,
    fix_old_tibetan,
    fix_parallels,
    fix_tshegs,
    fix_variants,
    fix_visarga,
)
from boortho.particle_preview import ParticleEdit, particle_preview
from boortho.lookup import LookupMatch, LookupResult, lookup
from boortho.metre import Line, verse_length, verse_lines
from boortho.lookalikes import SyllableModel
from boortho.normalize import NormalizationResult, normalize
from boortho.normalizer import Normalizer
from boortho.order import DEFAULT_TYPES, PASS_ORDER, PASSES, REPLACEMENT_TYPES, PassSpec
from boortho.parallels import Passages
from boortho.passage_index import PassageIndex, build_index
from boortho.segment import (
    Segmenter,
    TaggedSegmenter,
    SegmenterUnavailableError,
    Span,
    Token,
    default_segmenter,
)
from boortho.tshegs import TshegModel

__all__ = [
    "ACTIVE",
    "DEFAULT_TYPES",
    "Normalizer",
    "PASSES",
    "PASS_ORDER",
    "PassSpec",
    "RETIRED",
    "Rule",
    "SUGGESTION",
    "explain",
    "fix_old_tibetan",
    "rules",
    "APPLIED",
    "ERROR",
    "REPLACEMENT_TYPES",
    "SUGGESTED",
    "WARNING",
    "ChangeRecord",
    "EntryRef",
    "Finding",
    "Judgement",
    "LexiconError",
    "Line",
    "LookupMatch",
    "LookupResult",
    "NormalizationResult",
    "ParticleEdit",
    "PassageIndex",
    "Passages",
    "Preferred",
    "RuleRef",
    "Segmenter",
    "TaggedSegmenter",
    "Token",
    "SegmenterUnavailableError",
    "SpellingModel",
    "Span",
    "SyllableModel",
    "TextMatch",
    "TshegModel",
    "build_index",
    "bundled_lexicon_file",
    "check_lexicons",
    "default_segmenter",
    "find_matches",
    "fix_abbreviations",
    "fix_archaic",
    "fix_homophones",
    "fix_lookalikes",
    "fix_grammar",
    "fix_parallels",
    "fix_particles",
    "fix_tshegs",
    "fix_variants",
    "fix_visarga",
    "load_bundled_lexicon",
    "lookup",
    "normalize",
    "particle_preview",
    "verse_length",
    "verse_lines",
]
