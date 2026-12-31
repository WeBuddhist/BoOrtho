"""Measure the parallel pass, with an index of your own corpus, on transcriptions
that a reviewer corrected.

Usage::

    boortho index my-corpus/ -o my-index
    python scripts/evaluate_parallels.py test-00000-of-00001.parquet my-index

The file is a split of https://huggingface.co/datasets/BDRC/tibetan-spelling-correction-dataset
and needs pyarrow. A suggestion is right when it is exactly what the reviewer
wrote. Some of the others are mistakes the reviewer left.
"""

from __future__ import annotations

import argparse
from collections import Counter

import pyarrow.parquet as parquet
from evaluate_lookalikes import edits, syllables

from boortho.canonical import canonicalize
from boortho.parallels import parallel_proposals
from boortho.passage_index import PassageIndex


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("file")
    parser.add_argument("index")
    args = parser.parse_args()

    index = PassageIndex(args.index)
    counts: Counter[tuple[str, str]] = Counter()
    for row in parquet.read_table(args.file).to_pylist():
        source, target = canonicalize(row["source"]), canonicalize(row["target"])
        script = "dbu med" if "ume" in row["batch_name"].lower() else "dbu can"
        right, changed = edits(source, target)
        places = [place for place, _ in syllables(source)]
        found = index.found([syllable for _, syllable in syllables(source)])
        known = {place for place, readings in zip(places, found) if readings}
        counts[script, "syllables"] += len(places)
        counts[script, "known"] += len(known)
        counts[script, "corrected"] += len(right)
        counts[script, "corrected, known"] += len(known & right.keys())
        for p in parallel_proposals(source, index):
            counts[script, "suggestions"] += 1
            counts[script, "right"] += right.get(p.start) == p.target
            counts[script, "where the reviewer changed nothing"] += p.start not in changed
    for script in ("dbu can", "dbu med"):
        print(script)
        for (of, what), n in counts.items():
            if of == script:
                print(f"  {n:>7,} {what}")


if __name__ == "__main__":
    main()
