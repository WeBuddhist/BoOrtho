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
from pathlib import Path

from boortho.catalogue import explain, rules
from boortho.changelog import ChangeRecord
from boortho.check import ERROR, check_lexicons
from boortho.fix_particles import fix_particles
from boortho.lexicon import bundled_lexicon_file, type_identifier
from boortho.model_files import ModelUnavailable
from boortho.normalize import normalize
from boortho.order import DEFAULT_TYPES, PASS_ORDER, REPLACEMENT_TYPES
from boortho.particle_preview import particle_preview
from boortho.rules import GROUPS
from boortho.segment import SegmenterUnavailableError, default_segmenter
from boortho.word_lists import WORD_LISTS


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


def _names(value: str) -> list[str]:
    """The names in a comma-separated option."""
    return [name.strip() for name in value.split(",")]


def _word_list_option(value: str) -> tuple[str, str]:
    name, separator, path = value.partition("=")
    if not separator or name not in WORD_LISTS:
        raise argparse.ArgumentTypeError(
            f"expected NAME=PATH with NAME one of {', '.join(WORD_LISTS)}"
        )
    return name, path


def _add_rule_options(parser: argparse.ArgumentParser) -> None:
    """The options every command that runs rules has."""
    parser.add_argument(
        "--disable",
        metavar="IDS",
        type=_names,
        default=[],
        help="comma-separated ids of rules to switch off (see `boortho rules`)",
    )
    parser.add_argument(
        "--word-list",
        metavar="NAME=PATH",
        type=_word_list_option,
        action="append",
        default=[],
        help=f"your own word list ({', '.join(WORD_LISTS)}); may be repeated",
    )


def _word_lists(args: argparse.Namespace) -> dict[str, list[str]]:
    lists: dict[str, list[str]] = {}
    for name, path in args.word_list:
        lists.setdefault(name, []).append(path)
    return lists


def _write_changes(path: str, change_log: Sequence[ChangeRecord]) -> None:
    with open(path, "w", encoding="utf-8", newline="") as f:
        for record in change_log:
            f.write(json.dumps(dataclasses.asdict(record), ensure_ascii=False))
            f.write("\n")


def _run_normalize(args: argparse.Namespace) -> int:
    lexicons = {
        t: path
        for t in REPLACEMENT_TYPES
        if (path := getattr(args, _lexicon_dest(t))) is not None
    }
    types = DEFAULT_TYPES if args.types is None else _names(args.types)
    try:
        # newline="" everywhere: line endings pass through unchanged.
        with open(args.input, encoding="utf-8", newline="") as f:
            text = f.read()
        result = normalize(
            text,
            types=types,
            lexicons=lexicons,
            replace=args.replace,
            disable=args.disable,
            word_lists=_word_lists(args),
            from_ocr=args.from_ocr,
            passages=args.passages,
        )
    except (
        OSError,
        ValueError,
        SegmenterUnavailableError,
        ModelUnavailable,
    ) as error:
        # A file that can't be read or decoded, an unknown type, a bad lexicon,
        # or a library that is not installed.
        print(f"boortho normalize: error: {error}", file=sys.stderr)
        return 2
    _write_text(args.output, result.text)
    if args.changes is not None:
        _write_changes(args.changes, result.change_log)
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
            f"comma-separated types to run, among {','.join(PASS_ORDER)}; they "
            f"always run in that order (default: {','.join(DEFAULT_TYPES)})"
        ),
    )
    for replacement_type in REPLACEMENT_TYPES:
        parser.add_argument(
            f"--{replacement_type}-lexicon",
            dest=_lexicon_dest(replacement_type),
            metavar="PATH",
            action="append",
            help=(
                f"your own {replacement_type} lexicon (extends the bundled one); "
                "may be repeated"
            ),
        )
    parser.add_argument(
        "--replace",
        action="store_true",
        help="use your own lexicons and word lists alone, not the bundled ones too",
    )
    parser.add_argument(
        "--from-ocr",
        action="store_true",
        help=(
            "the text comes out of OCR: the tsheg pass applies what it is sure of, "
            "instead of only suggesting it"
        ),
    )
    parser.add_argument(
        "--passages",
        metavar="DIR",
        help=(
            "index of the texts the parallel pass compares with (see `boortho index`); "
            "that pass needs it"
        ),
    )
    _add_rule_options(parser)
    parser.set_defaults(run=_run_normalize)


def _text_files(paths: Sequence[str]) -> list[Path]:
    """The files among `paths`, and the .txt files under the directories."""
    files: list[Path] = []
    for path in map(Path, paths):
        files += sorted(path.rglob("*.txt")) if path.is_dir() else [path]
    return files


def _run_index(args: argparse.Namespace) -> int:
    from boortho.passage_index import build_index

    try:
        files = _text_files(args.corpus)
        texts = (path.read_text(encoding="utf-8") for path in files)
        counts = build_index(texts, args.output)
    except (OSError, ValueError, ModelUnavailable) as error:
        print(f"boortho index: error: {error}", file=sys.stderr)
        return 2
    print(", ".join(f"{n:,} {what}" for what, n in counts.items()), file=sys.stderr)
    return 0


def _add_index(subparsers: argparse._SubParsersAction) -> None:
    parser = subparsers.add_parser(
        "index",
        help="index a corpus for the parallel pass",
        description=(
            "Index the passages of your own corpus, for the parallel pass: "
            "`boortho normalize --types parallel --passages DIR`. While it runs it "
            "needs 80 bytes of disk for each syllable of the corpus."
        ),
    )
    parser.add_argument(
        "corpus",
        nargs="+",
        metavar="CORPUS",
        help="UTF-8 text files, or directories of .txt files; one file is one text",
    )
    parser.add_argument(
        "-o",
        "--output",
        metavar="DIR",
        required=True,
        help="directory to write the index to",
    )
    parser.set_defaults(run=_run_index)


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
            groups = _names(args.groups)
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
        options = {"disable": args.disable, "word_lists": _word_lists(args)}
        if args.preview:
            edits = particle_preview(text, segmenter, groups, args.protect, **options)
            report = "".join(
                f"{e.start}\t{e.end}\t{e.found}\t{e.expected}\t{e.group}\t{e.status}"
                f"\t{e.rule_id}\n"
                for e in edits
            )
            _write_text(args.output, report)
            return 0
        result = fix_particles(text, segmenter, groups, args.protect, **options)
    except SegmenterUnavailableError as error:
        # Never pass the text through unfixed when the backend is missing.
        print(f"boortho particles: error: {error}", file=sys.stderr)
        return 2
    except (OSError, ValueError) as error:
        print(f"boortho particles: error: {error}", file=sys.stderr)
        return 2
    _write_text(args.output, result.text)
    if args.changes is not None:
        _write_changes(args.changes, result.change_log)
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
            "one tab-separated line each (start, end, found, expected, group, status, rule id)"
        ),
    )
    _add_rule_options(parser)
    parser.set_defaults(run=_run_particles)


def _run_rules(args: argparse.Namespace) -> int:
    try:
        found = rules(
            PASS_ORDER if args.types is None else _names(args.types), args.retired
        )
    except ValueError as error:
        print(f"boortho rules: error: {error}", file=sys.stderr)
        return 2
    lines = ["id\ttype\tstatus\tdescription\treference\tnote"]
    lines += [
        "\t".join(
            (
                rule.id,
                rule.replacement_type,
                rule.status,
                rule.description,
                rule.reference,
                rule.note,
            )
        )
        for rule in found
    ]
    _write_text(None, "\n".join(lines) + "\n")
    return 0


def _add_rules(subparsers: argparse._SubParsersAction) -> None:
    parser = subparsers.add_parser(
        "rules",
        help="list the bundled rules",
        description="Print every bundled rule as tab-separated lines, in pass order.",
    )
    parser.add_argument(
        "--types",
        metavar="TYPES",
        help=f"comma-separated types to list, among {','.join(PASS_ORDER)}",
    )
    parser.add_argument(
        "--retired", action="store_true", help="also list the rules no longer run"
    )
    parser.set_defaults(run=_run_rules)


def _run_explain(args: argparse.Namespace) -> int:
    status = 0
    for rule_id in args.ids:
        try:
            rule = explain(rule_id)
        except KeyError as error:
            print(f"boortho explain: error: {error.args[0]}", file=sys.stderr)
            status = 2
            continue
        lines = [f"{rule.id}  ({rule.replacement_type}, {rule.status})"]
        lines += [
            f"  {label}{value}"
            for label, value in (
                ("", rule.description),
                ("source:target in BoCorpus: ", rule.corpus),
                ("reference: ", rule.reference),
                ("note: ", rule.note),
            )
            if value
        ]
        _write_text(None, "\n".join(lines) + "\n")
    return status


def _add_explain(subparsers: argparse._SubParsersAction) -> None:
    parser = subparsers.add_parser(
        "explain",
        help="say what a rule does, given its id",
        description="Say what each rule does, given the ids found in a change log.",
    )
    parser.add_argument("ids", nargs="+", metavar="ID", help="a rule id")
    parser.set_defaults(run=_run_explain)


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="boortho", description="Normalize the orthography of Tibetan texts."
    )
    subparsers = parser.add_subparsers(dest="command", required=True)
    _add_check(subparsers)
    _add_normalize(subparsers)
    _add_index(subparsers)
    _add_particles(subparsers)
    _add_rules(subparsers)
    _add_explain(subparsers)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Run the `boortho` command and return its exit status."""
    args = _parser().parse_args(argv)
    return int(args.run(args))


if __name__ == "__main__":
    raise SystemExit(main())
