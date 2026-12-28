"""Which syllables classical Tibetan can write.

This is about form, not meaning: `is_classical` says that a syllable is built
the way classical spelling allows, not that it is a word. The rules use it to
leave correct syllables alone, and to refuse a result that could not be read.
"""

from __future__ import annotations

from functools import lru_cache
from importlib.resources import files

from boortho.canonical import canonicalize
from boortho.lexicon_format import read_lexicon_file

VOWELS = "ིེོུ"

_SUFFIXES = tuple("གངདནབམརལས") + ("གས", "ངས", "བས", "མས")
# What can be attached to a syllable that ends in a vowel.
_ATTACHED = tuple("འི འིའོ འོ འང འམ ར ས འིའམ འིའང འོའམ འོའང འིའོའམ འིའོའང".split())
_ENDINGS = frozenset(("", *_SUFFIXES, *_ATTACHED))


@lru_cache(maxsize=None)
def _table() -> dict[str, str]:
    """What a syllable can start with (or a whole one), and its class."""
    text = read_lexicon_file(files("boortho") / "data" / "syllables.txt")
    lines = (line for line in text.splitlines() if line and not line.startswith("#"))
    return {
        canonicalize(start): kind
        for start, _, kind in (line.partition("/") for line in lines)
    }


def _allows(kind: str, ending: str) -> bool:
    if kind == "":
        return ending == ""
    if kind == "C":
        return ending == "" or ending in _ATTACHED
    if ending[:1] and ending[0] in VOWELS:
        return ending[1:] in _ENDINGS
    if kind == "NB":  # with no vowel, གད could be read gad: dga is written དགའ
        return ending == "འ" or (ending != "" and ending in _ENDINGS)
    return ending in _ENDINGS


@lru_cache(maxsize=100_000)
def is_classical(syllable: str) -> bool:
    """Whether `syllable`, in canonical form and with no tsheg, can be a
    classical Tibetan syllable. Sanskrit syllables are not."""
    table = _table()
    return any(
        (kind := table.get(syllable[:cut])) is not None
        and _allows(kind, syllable[cut:])
        for cut in range(1, len(syllable) + 1)
    )


def is_open(syllable: str) -> bool:
    """Whether `syllable` ends in a vowel, so that a particle can be attached
    to it (པོ → པོའི). It need not be classical: རྡོེ, an abbreviation, is open."""
    return syllable[-1:] in tuple(VOWELS) or is_classical(syllable + "འི")
