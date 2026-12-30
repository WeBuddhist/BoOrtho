"""Write `src/boortho/data/letter_confusions.tsv` from counts of typists' misreadings.

Usage::

    python scripts/build_letter_confusions.py stack_confusions_directed.csv

The file comes with BDRC's paper on its double-keyed transcriptions. For each
script it says how often a stack of the final text was typed as another one. The
rates in dbu can and dbu med are averaged, so that neither script decides alone.
"""

from __future__ import annotations

import csv
import math
import sys
from collections import defaultdict
from pathlib import Path

from boortho.canonical import canonicalize

GROUPS = ("writing:uchen", "writing:ume")
SEEN = 5  # times, in one script: fewer may be an accident
TARGET = Path(__file__).parents[1] / "src/boortho/data/letter_confusions.tsv"


def main() -> None:
    rates: dict[tuple[str, str], float] = defaultdict(float)
    with open(sys.argv[1], encoding="utf-8", newline="") as file:
        for row in csv.DictReader(file):
            if row["group"] in GROUPS and int(row["count"]) >= SEEN:
                pair = canonicalize(row["keyer_stack"]), canonicalize(row["final_stack"])
                rates[pair] += float(row["conditional_substitution_rate"]) / len(GROUPS)
    lines = [
        "# How often typists of manuscripts and prints wrote one stack for another.",
        "# Made by scripts/build_letter_confusions.py.",
        "# written\tright\tlog10 of the share of `right` that was written so",
    ]
    for (written, right), rate in sorted(rates.items(), key=lambda x: (-x[1], x[0])):
        lines.append(f"{written}\t{right}\t{math.log10(rate):.2f}")
    TARGET.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"{len(rates)} pairs")


if __name__ == "__main__":
    main()
