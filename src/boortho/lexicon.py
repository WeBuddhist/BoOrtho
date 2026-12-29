"""Loading lexicons: the bundled lexicons, and user overrides.

The file format is described in `boortho.lexicon_format`. A lexicon is only
loaded if the lexicon check finds no error in it.
"""

from __future__ import annotations

import os
from collections.abc import Iterable
from dataclasses import dataclass
from functools import lru_cache
from importlib.abc import Traversable
from importlib.resources import files

from boortho.changelog import EntryRef
from boortho.check import lexicon_errors
from boortho.lexicon_format import (
    LexiconError,
    LexiconPath,
    as_paths,
    read_lexicon_file,
    read_rows,
    strip_tsheg,
)
from boortho.order import REPLACEMENT_TYPES


@dataclass(frozen=True)
class Entry:
    """One row of a lexicon. `row` is the line number in the file (header is 1).

    `id` is the entry's persistent rule id (see `EntryRef`). `corpus` is how
    often BoCorpus writes the source and the target, as "12:340".
    """

    source: str
    target: str
    ambiguous: bool
    lexicon: str
    row: int
    id: str
    reference: str = ""
    note: str = ""
    corpus: str = ""

    @property
    def ref(self) -> EntryRef:
        """What a change-log record uses to point at this entry."""
        return EntryRef(self.lexicon, self.row, self.id)


@dataclass(frozen=True)
class Lexicon:
    name: str
    entries: tuple[Entry, ...]


def parse_lexicon(text: str, name: str) -> Lexicon:
    """Parse lexicon TSV text, raising LexiconError if the check finds errors."""
    errors = lexicon_errors(name, text)
    if errors:
        raise LexiconError("\n".join(str(error) for error in errors))
    _, rows = read_rows(text)
    entries = tuple(
        Entry(
            source=strip_tsheg(fields["source"]),
            target=strip_tsheg(fields["target"]),
            ambiguous=fields["ambiguous"] == "true",
            lexicon=name,
            row=row,
            id=fields.get("id") or f"{name}:{row}",
            reference=fields.get("reference", ""),
            note=fields.get("note", ""),
            corpus=fields.get("corpus", ""),
        )
        for row, fields in rows
    )
    return Lexicon(name=name, entries=entries)


def load_lexicon(path: LexiconPath) -> Lexicon:
    """Load a user lexicon file. Its name is the path as given."""
    name = os.fspath(path)
    return parse_lexicon(read_lexicon_file(path), name)


def type_identifier(replacement_type: str) -> str:
    """The type's name as an identifier: `variant-spelling` -> `variant_spelling`.

    It names the bundled lexicon file and the CLI option's destination.
    """
    return replacement_type.replace("-", "_")


def bundled_lexicon_file(replacement_type: str) -> Traversable:
    """The bundled lexicon file for a replacement type, inside the package."""
    if replacement_type not in REPLACEMENT_TYPES:
        raise ValueError(f"unknown replacement type: {replacement_type!r}")
    return files("boortho") / "lexicons" / f"{type_identifier(replacement_type)}.tsv"


@lru_cache(maxsize=None)
def load_bundled_lexicon(replacement_type: str) -> Lexicon:
    """Load the bundled lexicon for a replacement type from the package.

    Its name is `boortho/lexicons/<file name>`, the same wherever the package
    is installed.
    """
    resource = bundled_lexicon_file(replacement_type)
    name = f"boortho/lexicons/{resource.name}"
    return parse_lexicon(read_lexicon_file(resource), name)


def lexicons_for(
    replacement_type: str,
    user_paths: LexiconPath | Iterable[LexiconPath] | None,
    replace: bool,
) -> list[Lexicon]:
    """The lexicons to match for one type, lowest precedence first.

    With no user lexicon, the bundled one alone. With user lexicons, the
    bundled one then the user's in the order given (on a clash of source the
    later entry wins), or the user's alone when `replace` is set.
    """
    user = [load_lexicon(path) for path in as_paths(user_paths)]
    if user and replace:
        return user
    return [load_bundled_lexicon(replacement_type), *user]
