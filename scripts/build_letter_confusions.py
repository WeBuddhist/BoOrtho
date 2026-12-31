"""Write `src/boortho/data/letter_confusions.tsv` from counts of typists' misreadings.

Usage::

    python scripts/build_letter_confusions.py stack_confusions_directed.csv

The file comes with BDRC's paper on its double-keyed transcriptions. For each
script it says how often a stack of the final text was typed as another one. It
only lists the most frequent pairs, and which stacks these are depends on the
pages that were transcribed. So this counts letters instead: two stacks that
differ by one letter (སྔ for སྡ) are one case of that letter (ང for ད), whether it
stands alone, above, below or with a vowel.

The rates in dbu can and dbu med are averaged, so that neither decides alone.
"""

from __future__ import annotations

import csv
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path

from boortho.canonical import canonicalize
from boortho.lookalikes import LETTERS, plain

GROUPS = ("writing:uchen", "writing:ume")
SEEN = 5  # times, in one script: fewer may be an accident
TARGET = Path(__file__).parents[1] / "src/boortho/data/letter_confusions.tsv"


def main() -> None:
    seen: Counter[tuple[str, str, str]] = Counter()  # script, written, right
    stacks: dict[tuple[str, str], int] = {}  # script, stack -> times in the final text
    with open(sys.argv[1], encoding="utf-8", newline="") as file:
        for row in csv.DictReader(file):
            if row["group"] not in GROUPS:
                continue
            written = plain(canonicalize(row["keyer_stack"]))
            right = plain(canonicalize(row["final_stack"]))
            stacks[row["group"], right] = int(row["source_stack_opportunities"])
            changed = [(a, b) for a, b in zip(written, right) if a != b]
            if len(written) == len(right) and len(changed) == 1:
                seen[(row["group"], *changed[0])] += int(row["count"])
    letters: Counter[tuple[str, str]] = Counter()  # script, letter -> the same
    for (group, stack), times in stacks.items():
        for letter in stack:
            letters[group, letter] += times
    rates: dict[tuple[str, str], float] = defaultdict(float)
    for (group, written, right), count in seen.items():
        if count >= SEEN and written in LETTERS and right in LETTERS:
            rates[written, right] += count / letters[group, right] / len(GROUPS)
    lines = [
        "# How often typists of manuscripts and prints wrote one letter for another.",
        "# Made by scripts/build_letter_confusions.py.",
        "# written\tright\tlog10 of the share of `right` that was written so",
    ]
    for (written, right), rate in sorted(rates.items(), key=lambda x: (-x[1], x[0])):
        lines.append(f"{written}\t{right}\t{math.log10(rate):.2f}")
    TARGET.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"{len(rates)} pairs")


if __name__ == "__main__":
    main()
