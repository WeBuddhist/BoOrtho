"""Shared helpers for normalization tests."""

from pathlib import Path

HEADER = "source\ttarget\tambiguous\treference\tnote"


def write_lexicon(path: Path, *rows: tuple[str, ...]) -> Path:
    """Write a small lexicon TSV. Each row is (source, target[, ambiguous])."""
    lines = [HEADER]
    for row in rows:
        source, target, *rest = row
        ambiguous = rest[0] if rest else "false"
        lines.append(f"{source}\t{target}\t{ambiguous}\t\t")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def assert_round_trip(original: str, result) -> None:
    """Undo the applied records, last first, and check the original comes back.

    Positions in a record point into the original text. While record k is
    undone, the records before it are still applied, so its span in the
    current text is shifted by the length change of every earlier applied
    record.
    """
    applied = [r for r in result.change_log if r.status == "applied"]
    text = result.text
    for k in range(len(applied) - 1, -1, -1):
        record = applied[k]
        shift = sum(len(r.target) - (r.end - r.start) for r in applied[:k])
        start = record.start + shift
        end = start + len(record.target)
        assert text[start:end] == record.target, (
            f"record {record.id}: expected target {record.target!r} at {start}, "
            f"found {text[start:end]!r}"
        )
        text = text[:start] + record.source + text[end:]
    assert text == original
