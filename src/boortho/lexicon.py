"""Lexicon files: reading, parsing, the bundled lexicons, and user overrides.

A lexicon is an unquoted UTF-8 TSV with a header row. Required columns are
`source`, `target` and `ambiguous` (`true` / `false`); `reference` and `note`
are optional. A trailing tsheg (U+0F0B, or the non-breaking U+0F0C) on
`source` or `target` is stripped on load.
"""

from __future__ import annotations

import os
from collections.abc import Iterator
from dataclasses import dataclass
from importlib.abc import Traversable
from importlib.resources import files
from pathlib import Path

from boortho.canonical import NON_BREAKING_TSHEG, TSHEG

# The replacement types, in the fixed pass order.
REPLACEMENT_TYPES = ("abbreviation", "archaic", "variant-spelling")

REQUIRED_COLUMNS = ("source", "target", "ambiguous")
OPTIONAL_COLUMNS = ("reference", "note")

LexiconPath = str | os.PathLike[str]


class LexiconError(ValueError):
    """A lexicon file that cannot be loaded."""


@dataclass(frozen=True)
class Entry:
    """One row of a lexicon. `row` is the line number in the file (header is 1)."""

    source: str
    target: str
    ambiguous: bool
    lexicon: str
    row: int
    reference: str = ""
    note: str = ""


@dataclass(frozen=True)
class Lexicon:
    name: str
    entries: tuple[Entry, ...]


def read_rows(text: str) -> tuple[list[str], Iterator[tuple[int, dict[str, str]]]]:
    """Split TSV text into its header and (row number, fields) pairs.

    No validation: missing fields are absent from the dict, blank lines are
    skipped. Row numbers are line numbers in the file, the header being 1.
    """
    lines = text.split("\n")
    header = lines[0].rstrip("\r").split("\t") if lines else []

    def rows() -> Iterator[tuple[int, dict[str, str]]]:
        for number, line in enumerate(lines[1:], start=2):
            line = line.rstrip("\r")
            if not line.strip():
                continue
            yield number, dict(zip(header, line.split("\t")))

    return header, rows()


def strip_tsheg(form: str) -> str:
    """Drop any trailing tsheg; it is not significant in a lexicon form."""
    return form.rstrip(TSHEG + NON_BREAKING_TSHEG)


def parse_lexicon(text: str, name: str) -> Lexicon:
    """Parse lexicon TSV text, raising LexiconError on a malformed file."""
    header, rows = read_rows(text)
    missing = [c for c in REQUIRED_COLUMNS if c not in header]
    if missing:
        raise LexiconError(f"{name}: missing column(s) {', '.join(missing)}")
    entries = []
    for row, fields in rows:
        ambiguous = fields.get("ambiguous", "")
        if ambiguous not in ("true", "false"):
            raise LexiconError(
                f"{name}:{row}: ambiguous must be 'true' or 'false', got {ambiguous!r}"
            )
        source = strip_tsheg(fields.get("source", ""))
        target = strip_tsheg(fields.get("target", ""))
        if not source:
            raise LexiconError(f"{name}:{row}: empty source")
        entries.append(
            Entry(
                source=source,
                target=target,
                ambiguous=ambiguous == "true",
                lexicon=name,
                row=row,
                reference=fields.get("reference", ""),
                note=fields.get("note", ""),
            )
        )
    return Lexicon(name=name, entries=tuple(entries))


def load_lexicon(path: LexiconPath) -> Lexicon:
    """Load a user lexicon file. Its name is the path as given."""
    name = os.fspath(path)
    return parse_lexicon(Path(path).read_text(encoding="utf-8-sig"), name)


def bundled_lexicon_file(replacement_type: str) -> Traversable:
    """The bundled lexicon file for a replacement type, inside the package."""
    if replacement_type not in REPLACEMENT_TYPES:
        raise ValueError(f"unknown replacement type: {replacement_type!r}")
    file_name = replacement_type.replace("-", "_") + ".tsv"
    return files("boortho") / "lexicons" / file_name


def load_bundled_lexicon(replacement_type: str) -> Lexicon:
    resource = bundled_lexicon_file(replacement_type)
    name = f"boortho/lexicons/{resource.name}"
    return parse_lexicon(resource.read_text(encoding="utf-8-sig"), name)


def lexicons_for(
    replacement_type: str, user_path: LexiconPath | None, replace: bool
) -> list[Lexicon]:
    """The lexicons to match for one type, lowest precedence first.

    With no user lexicon, the bundled one alone. With a user lexicon, the
    bundled one then the user's (the user's entry wins on a clash of source),
    or the user's alone when `replace` is set.
    """
    if user_path is None:
        return [load_bundled_lexicon(replacement_type)]
    user = load_lexicon(user_path)
    if replace:
        return [user]
    return [load_bundled_lexicon(replacement_type), user]
