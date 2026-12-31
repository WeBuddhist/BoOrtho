"""Word lists: plain lists some rules consult.

A word list is not a lexicon: it has no targets. It tells a rule where not to
act, or which form to accept. The file format is one word per line, UTF-8;
blank lines and lines starting with `#` are skipped, and a trailing tsheg is
not significant.

Like a lexicon, each list ships with the package and can be extended or
replaced by the caller's own files.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from functools import lru_cache
from importlib.resources import files

from boortho.lexicon_format import (
    LexiconPath,
    as_paths,
    read_lexicon_file,
    strip_tsheg,
)

DA_DRAG = "da-drag"
FIXED_EXPRESSIONS = "fixed-expressions"
FINAL_SA = "final-sa"
VISARGA_WORDS = "visarga"

# Each list's name, and what it is for.
WORD_LISTS = {
    DA_DRAG: (
        "Syllables with an unwritten second suffix ད (ད་དྲག), which also accept "
        "the particles for ད."
    ),
    FIXED_EXPRESSIONS: (
        "Set expressions the particle pass never touches, and that a lexicon entry "
        "never cuts in two."
    ),
    FINAL_SA: (
        "Forms that end in ས, so that a merged སྟེ after one is ས་ཏེ. The "
        "old-tibetan pass uses it."
    ),
    VISARGA_WORDS: (
        "Words written with a visarga (ཀཿཐོག), which the visarga pass never takes for "
        "a terma shad."
    ),
}


def parse_word_list(text: str) -> frozenset[str]:
    """The words of a word-list file's text."""
    lines = (line.strip() for line in text.splitlines())
    return frozenset(
        strip_tsheg(line) for line in lines if line and not line.startswith("#")
    )


@lru_cache(maxsize=None)
def bundled_word_list(name: str) -> frozenset[str]:
    """The word list that ships with the package."""
    _known(name)
    return parse_word_list(
        read_lexicon_file(files(__name__) / f"{name.replace('-', '_')}.txt")
    )


def word_list(
    name: str,
    user_paths: LexiconPath | Iterable[LexiconPath] | None = None,
    replace: bool = False,
) -> frozenset[str]:
    """The words of one list: the bundled ones and the user's, or the user's
    alone when `replace` is set and there are any user files."""
    _known(name)
    paths = as_paths(user_paths)
    words = frozenset().union(*(parse_word_list(read_lexicon_file(p)) for p in paths))
    return words if replace and paths else bundled_word_list(name) | words


def check_names(word_lists: Mapping[str, object]) -> None:
    """Raise ValueError if `word_lists` names a list that does not exist."""
    for name in word_lists:
        _known(name)


def _known(name: str) -> None:
    if name not in WORD_LISTS:
        raise ValueError(
            f"unknown word list: {name!r}; choose from {', '.join(WORD_LISTS)}"
        )
