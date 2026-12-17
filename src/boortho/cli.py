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
from boortho.fix_particles import fix_particles
from boortho.normalize import normalize
from boortho.particle_preview import particle_preview
from boortho.rules import GROUPS
from boortho.segment import SegmenterUnavailableError, default_segmenter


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


def _write_text(path: str | None, text: str) -> None:
    if path is None:
        # Write bytes, so stdout's encoding and newline translation don't apply.
        sys.stdout.flush()
        sys.stdout.buffer.write(text.encode("utf-8"))
        sys.stdout.buffer.flush()
    else:
        with open(path, "w", encoding="utf-8", newline="") as f:
            f.write(text)


def _run_particles(args: argparse.Namespace) -> int:
    try:
        if args.groups is None:
            groups = None
        else:
            groups = [g.strip() for g in args.groups.split(",")]
            unknown = [g for g in groups if g not in GROUPS]
            if unknown:
                raise ValueError(
                    f"unknown particle group {', '.join(map(repr, unknown))}; "
                    f"choose from {', '.join(GROUPS)}"
                )
        if args.preview and args.changes is not None:
            raise ValueError("--changes cannot be used with --preview")
        # newline="" everywhere: line endings pass through unchanged.
        with open(args.input, encoding="utf-8", newline="") as f:
            text = f.read()
        segmenter = default_segmenter()
        if args.preview:
            edits = particle_preview(text, segmenter, groups, args.protect)
            report = "".join(
                f"{e.start}\t{e.end}\t{e.found}\t{e.expected}\t{e.group}\t{e.status}\n"
                for e in edits
            )
            _write_text(args.output, report)
            return 0
        result = fix_particles(text, segmenter, groups, args.protect)
    except SegmenterUnavailableError as error:
        # Never pass the text through unfixed when the backend is missing.
        print(f"boortho particles: error: {error}", file=sys.stderr)
        return 2
    except (OSError, ValueError) as error:
        print(f"boortho particles: error: {error}", file=sys.stderr)
        return 2
    _write_text(args.output, result.text)
    if args.changes is not None:
        with open(args.changes, "w", encoding="utf-8", newline="") as f:
            for record in result.change_log:
                f.write(json.dumps(dataclasses.asdict(record), ensure_ascii=False))
                f.write("\n")
    return 0


def _add_particles(subparsers: argparse._SubParsersAction) -> None:
    parser = subparsers.add_parser(
        "particles",
        help="fix the grammatical particles of a text file",
        description=(
            "Fix the grammatical particles of a Tibetan text file (genitive, "
            "agentive, quote, ...). Needs a segmentation backend such as botok; "
            "exits non-zero if none is installed."
        ),
    )
    parser.add_argument("input", metavar="INPUT", help="UTF-8 text file to fix")
    parser.add_argument(
        "-o",
        "--output",
        metavar="OUTPUT",
        help="file to write the fixed text (or the preview) to (default: stdout)",
    )
    parser.add_argument(
        "--changes",
        metavar="PATH",
        help="write the change log here as JSONL, one record per line",
    )
    parser.add_argument(
        "--groups",
        metavar="GROUPS",
        help=(
            "comma-separated particle groups to run "
            f"(default: all of {','.join(GROUPS)})"
        ),
    )
    parser.add_argument(
        "--protect",
        action="store_true",
        help=(
            "leave mantras and quotations alone: swaps inside them are not made "
            "but are logged as suggested records"
        ),
    )
    parser.add_argument(
        "--preview",
        action="store_true",
        help=(
            "change nothing: print the proposed swaps instead of the fixed text, "
            "one tab-separated line each (start, end, found, expected, group, status)"
        ),
    )
    parser.set_defaults(run=_run_particles)


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="boortho", description="Normalize the orthography of Tibetan texts."
    )
    subparsers = parser.add_subparsers(dest="command", required=True)
    _add_check(subparsers)
    _add_normalize(subparsers)
    _add_particles(subparsers)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Run the `boortho` command and return its exit status."""
    args = _parser().parse_args(argv)
    return int(args.run(args))


if __name__ == "__main__":
    raise SystemExit(main())
