"""The `boortho` command: a thin layer over the public functions.

Each subcommand registers itself with `_add_<name>(subparsers)`, which adds
its parser and sets `run`, the function that runs it and returns the exit
status.
"""

from __future__ import annotations

import argparse
from collections.abc import Sequence

from boortho.check import ERROR, check_lexicons
from boortho.lexicon import REPLACEMENT_TYPES, bundled_lexicon_file


def _run_check(args: argparse.Namespace) -> int:
    paths = args.lexicons or [bundled_lexicon_file(t) for t in REPLACEMENT_TYPES]
    findings = check_lexicons(paths)
    for finding in findings:
        print(finding)
    errors = sum(1 for f in findings if f.severity == ERROR)
    warnings = len(findings) - errors
    print(f"{errors} error(s), {warnings} warning(s)")
    return 1 if errors else 0


def _add_check(subparsers: argparse._SubParsersAction) -> None:
    parser = subparsers.add_parser(
        "check",
        help="check lexicon files for errors and warnings",
        description=(
            "Check lexicon files and print every error and warning. "
            "Exits non-zero on any error."
        ),
    )
    parser.add_argument(
        "lexicons",
        nargs="*",
        metavar="LEXICON",
        help="lexicon TSV files to check (default: the bundled lexicons)",
    )
    parser.set_defaults(run=_run_check)


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="boortho", description="Normalize the orthography of Tibetan texts."
    )
    subparsers = parser.add_subparsers(dest="command", required=True)
    _add_check(subparsers)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Run the `boortho` command and return its exit status."""
    args = _parser().parse_args(argv)
    return int(args.run(args))


if __name__ == "__main__":
    raise SystemExit(main())
