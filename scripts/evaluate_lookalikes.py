"""Measure the look-alike pass, with its real model, on transcriptions that a
reviewer corrected.

Usage::

    python scripts/evaluate_lookalikes.py test-00000-of-00001.parquet [--margins 1.5 2.5]

The file is a split of https://huggingface.co/datasets/BDRC/tibetan-spelling-correction-dataset
and needs pyarrow. A suggestion is right when it is exactly what the reviewer
wrote. Some of the others are mistakes the reviewer left.
"""

from __future__ import annotations

import argparse
from collections import Counter
from difflib import SequenceMatcher

import pyarrow.parquet as parquet

from boortho import lookalikes
from boortho.canonical import canonicalize, is_syllable_char
from boortho.lookalike_model import load
from boortho.matching import tokenize


def syllables(text: str) -> list[tuple[int, str]]:
    """The syllables of a text, with their places."""
    return [(s, text[s:e]) for s, e in tokenize(text) if is_syllable_char(text[s])]


def edits(source: str, target: str) -> tuple[dict[int, str], set[int]]:
    """What the reviewer wrote for a syllable, by its place, and the places of all
    the syllables he changed, one for one or not."""
    before, after = syllables(source), syllables(target)
    one_for_one, changed = {}, set()
    matcher = SequenceMatcher(None, [x for _, x in before], [x for _, x in after], False)
    for tag, a, b, c, d in matcher.get_opcodes():
        if tag == "equal":
            continue
        changed |= {place for place, _ in before[a:b]}
        if b - a == d - c:
            one_for_one |= {before[a + k][0]: after[c + k][1] for k in range(b - a)}
    return one_for_one, changed


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("file")
    parser.add_argument("--margins", nargs="+", type=float, default=[lookalikes.MARGIN])
    args = parser.parse_args()

    rows = []
    for row in parquet.read_table(args.file).to_pylist():
        source, target = canonicalize(row["source"]), canonicalize(row["target"])
        script = "dbu med" if "ume" in row["batch_name"].lower() else "dbu can"
        rows.append((script, source, *edits(source, target)))
    model = load()
    for margin in args.margins:
        lookalikes.MARGIN = margin
        counts: Counter[tuple[str, str]] = Counter()
        for script, source, right, changed in rows:
            counts[script, "syllables"] += len(syllables(source))
            for p in lookalikes.lookalike_proposals(source, model):
                counts[script, "all"] += 1
                counts[script, "right"] += right.get(p.start) == p.target
                counts[script, "kept"] += p.start not in changed
        for script in ("dbu can", "dbu med"):
            n = {k: counts[script, k] for k in ("syllables", "all", "right", "kept")}
            print(
                f"margin {margin}, {script}: {n['all']} suggestions in "
                f"{n['syllables']} syllables, {n['right']} right "
                f"({n['right'] / max(1, n['all']):.0%}), "
                f"{n['kept']} where the reviewer changed nothing"
            )


if __name__ == "__main__":
    main()
