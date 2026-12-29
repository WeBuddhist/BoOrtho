"""The lexicon file format: an unquoted UTF-8 TSV with a header row.

Required columns are `source`, `target` and `ambiguous` (`true` / `false`);
`id`, `corpus`, `reference` and `note` are optional. `id` is the entry's persistent rule
id (see `boortho.catalogue`); every bundled entry has one. A trailing tsheg (U+0F0B, or the
non-breaking U+0F0C) on `source` or `target` is not significant.
"""

from __future__ import annotations

import os
from collections.abc import Iterable, Iterator
from importlib.abc import Traversable
from pathlib import Path

from boortho.canonical import NON_BREAKING_TSHEG, TSHEG

REQUIRED_COLUMNS = ("source", "target", "ambiguous")

LexiconPath = str | os.PathLike[str]


class LexiconError(ValueError):
    """A lexicon file that cannot be loaded."""


def as_paths(
    paths: LexiconPath | Iterable[LexiconPath] | None,
) -> tuple[LexiconPath, ...]:
    """One path, several paths or None, as a tuple of paths."""
    if paths is None:
        return ()
    if isinstance(paths, (str, os.PathLike)):
        return (paths,)
    return tuple(paths)


def read_lexicon_file(path: LexiconPath | Traversable) -> str:
    """The text of a lexicon file: UTF-8, with or without a byte-order mark."""
    file = Path(path) if isinstance(path, (str, os.PathLike)) else path
    try:
        return file.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError as error:
        raise LexiconError(f"{path}: not valid UTF-8 ({error})") from error


def read_rows(text: str) -> tuple[list[str], Iterator[tuple[int, dict[str, str]]]]:
    """Split TSV text into its header and (row number, fields) items.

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
