"""The lexicon check: find errors and warnings in lexicon files.

Forms are compared in the same canonical form as matching, with any
trailing tsheg stripped, so two encodings of one form, or one form with and
without a final tsheg, count as the same form.
"""

from __future__ import annotations

import os
import unicodedata
from collections.abc import Iterable
from dataclasses import dataclass
from importlib.abc import Traversable

from boortho.canonical import canonicalize
from boortho.lexicon_format import (
    REQUIRED_COLUMNS,
    LexiconPath,
    read_lexicon_file,
    read_rows,
    strip_tsheg,
)

ERROR = "error"
WARNING = "warning"


@dataclass(frozen=True)
class Finding:
    """One problem in a lexicon file. `row` is the line number (header is 1)."""

    severity: str
    lexicon: str
    row: int
    message: str

    def __str__(self) -> str:
        return f"{self.lexicon}:{self.row}: {self.severity}: {self.message}"


def _tibetan_problem(form: str) -> str | None:
    """Why `form` is not valid Tibetan Unicode, or None if it is.

    Valid means: only assigned characters of the Tibetan block (U+0F00 to
    U+0FFF), and not starting with a combining mark, which has no letter to
    stack on.
    """
    for char in form:
        if not "\u0f00" <= char <= "\u0fff":
            return f"U+{ord(char):04X} is outside the Tibetan block"
        if unicodedata.category(char) == "Cn":
            return f"U+{ord(char):04X} is unassigned"
    if form and unicodedata.category(form[0]).startswith("M"):
        return f"it starts with the combining mark U+{ord(form[0]):04X}"
    return None


def _form_key(form: str) -> str:
    return strip_tsheg(canonicalize(strip_tsheg(form)))


def _check_one(
    name: str, text: str, earlier: dict[str, tuple[str, int]]
) -> list[Finding]:
    """Check one lexicon. `earlier` maps the source keys of the lexicons
    already checked to where they were first seen; this lexicon's are added.
    """
    findings = []

    def error(row: int, message: str) -> None:
        findings.append(Finding(ERROR, name, row, message))

    header, row_iter = read_rows(text)
    missing = [c for c in REQUIRED_COLUMNS if c not in header]
    if missing:
        error(1, f"missing column(s) {', '.join(missing)}")
        return findings

    rows = list(row_iter)
    ids: dict[str, int] = {}
    sources: dict[str, int] = {}
    for row, fields in rows:
        key = _form_key(fields.get("source", ""))
        sources.setdefault(key, row)

    for row, fields in rows:
        source = fields.get("source", "")
        target = fields.get("target", "")
        ambiguous = fields.get("ambiguous", "")
        if "id" in header:
            rule_id = fields.get("id", "")
            if not rule_id:
                error(row, "id is empty")
            elif ids.setdefault(rule_id, row) != row:
                error(row, f"duplicate id {rule_id!r} (first at row {ids[rule_id]})")
        if ambiguous not in ("true", "false"):
            error(row, f"ambiguous must be 'true' or 'false', got {ambiguous!r}")
        for column, form in (("source", source), ("target", target)):
            if not strip_tsheg(form):
                error(row, f"{column} is empty")
            elif problem := _tibetan_problem(form):
                error(row, f"{column} {form!r} is not valid Tibetan: {problem}")
        source_key = _form_key(source)
        target_key = _form_key(target)
        if sources[source_key] != row:
            error(
                row,
                f"duplicate source {source!r} (first at row {sources[source_key]})",
            )
        if source_key == target_key:
            error(row, f"source {source!r} equals its target {target!r}")
        elif target_key in sources:
            error(
                row,
                f"target {target!r} is also a source (row {sources[target_key]})",
            )
        if source_key in earlier and sources[source_key] == row:
            other, other_row = earlier[source_key]
            findings.append(
                Finding(
                    WARNING,
                    name,
                    row,
                    f"source {source!r} is also a source in {other} (row {other_row})",
                )
            )

    for key, row in sources.items():
        earlier.setdefault(key, (name, row))
    return findings


def lexicon_errors(name: str, text: str) -> list[Finding]:
    """The errors in one lexicon's text, checked on its own."""
    return _check_one(name, text, {})


def check_lexicons(paths: Iterable[LexiconPath | Traversable]) -> list[Finding]:
    """Check lexicon files, returning their findings in file and row order."""
    findings = []
    earlier: dict[str, tuple[str, int]] = {}
    for path in paths:
        name = os.fspath(path) if isinstance(path, (str, os.PathLike)) else str(path)
        findings.extend(_check_one(name, read_lexicon_file(path), earlier))
    return findings
