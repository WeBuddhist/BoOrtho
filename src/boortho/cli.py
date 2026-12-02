"""The `boortho` command: a thin layer over the public functions.

Each subcommand registers itself with `_add_<name>(subparsers)`, which adds
its parser and sets `run`, the function that runs it and returns the exit
status.
"""

from __future__ import annotations

import argparse
import dataclasses
import json
import sys
from collections.abc import Sequence

from boortho.check import ERROR, check_lexicons
from boortho.lexicon import REPLACEMENT_TYPES, bundled_lexicon_file, type_identifier
from boortho.normalize import normalize


def _run_check(args: argparse.Namespace) -> int:
    paths = args.lexicons or [bundled_lexicon_file(t) for t in REPLACEMENT_TYPES]
    try:
        findings = check_lexicons(paths)
    except (OSError, ValueError) as error:
        # A file that can't be read or decoded.
        print(f"boortho check: error: {error}", file=sys.stderr)
        return 2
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


def _lexicon_dest(replacement_type: str) -> str:
    return f"{type_identifier(replacement_type)}_lexicon"


def _run_normalize(args: argparse.Namespace) -> int:
    lexicons = {
        t: path
        for t in REPLACEMENT_TYPES
        if (path := getattr(args, _lexicon_dest(t))) is not None
    }
    if args.types is None:
        types = REPLACEMENT_TYPES
    else:
        types = tuple(t.strip() for t in args.types.split(","))
    try:
        # newline="" everywhere: line endings pass through unchanged.
        with open(args.input, encoding="utf-8", newline="") as f:
            text = f.read()
        result = normalize(text, types=types, lexicons=lexicons, replace=args.replace)
    except (OSError, ValueError) as error:
        # A file that can't be read or decoded, an unknown type, a bad lexicon.
        print(f"boortho normalize: error: {error}", file=sys.stderr)
        return 2
    if args.output is None:
        # Write bytes, so stdout's encoding and newline translation don't apply.
        sys.stdout.flush()
        sys.stdout.buffer.write(result.text.encode("utf-8"))
        sys.stdout.buffer.flush()
    else:
        with open(args.output, "w", encoding="utf-8", newline="") as f:
            f.write(result.text)
    if args.changes is not None:
        with open(args.changes, "w", encoding="utf-8", newline="") as f:
            for record in result.change_log:
                f.write(json.dumps(dataclasses.asdict(record), ensure_ascii=False))
                f.write("\n")
    return 0


def _add_normalize(subparsers: argparse._SubParsersAction) -> None:
    parser = subparsers.add_parser(
        "normalize",
        help="normalize a text file",
        description="Normalize the orthography of a Tibetan text file.",
    )
    parser.add_argument("input", metavar="INPUT", help="UTF-8 text file to normalize")
    parser.add_argument(
        "-o",
        "--output",
        metavar="OUTPUT",
        help="file to write the normalized text to (default: stdout)",
    )
    parser.add_argument(
        "--changes",
        metavar="PATH",
        help="write the change log here as JSONL, one record per line",
    )
    parser.add_argument(
        "--types",
        metavar="TYPES",
        help=(
            "comma-separated replacement types to run "
            f"(default: all of {','.join(REPLACEMENT_TYPES)})"
        ),
    )
    for replacement_type in REPLACEMENT_TYPES:
        parser.add_argument(
            f"--{replacement_type}-lexicon",
            dest=_lexicon_dest(replacement_type),
            metavar="PATH",
            help=f"user {replacement_type} lexicon (extends the bundled one)",
        )
    parser.add_argument(
        "--replace",
        action="store_true",
        help="use the given user lexicons alone instead of extending the bundled ones",
    )
    parser.set_defaults(run=_run_normalize)


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="boortho", description="Normalize the orthography of Tibetan texts."
    )
    subparsers = parser.add_subparsers(dest="command", required=True)
    _add_check(subparsers)
    _add_normalize(subparsers)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Run the `boortho` command and return its exit status."""
    args = _parser().parse_args(argv)
    return int(args.run(args))


if __name__ == "__main__":
    raise SystemExit(main())
