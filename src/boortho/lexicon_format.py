"""The lexicon file format: an unquoted UTF-8 TSV with a header row.

Required columns are `source`, `target` and `ambiguous` (`true` / `false`);
`reference` and `note` are optional. A trailing tsheg (U+0F0B, or the
non-breaking U+0F0C) on `source` or `target` is not significant.
"""

from __future__ import annotations

import os
from collections.abc import Iterator

from boortho.canonical import NON_BREAKING_TSHEG, TSHEG

REQUIRED_COLUMNS = ("source", "target", "ambiguous")

LexiconPath = str | os.PathLike[str]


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
