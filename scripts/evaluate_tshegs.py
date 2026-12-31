"""Measure the tsheg pass, with its real models, on text that has its tshegs right.

Two questions:

- how much does it change in a text that has nothing to correct?
- when a tsheg is lost, or put inside a syllable, how often is it put right?

Usage::

    python scripts/evaluate_tshegs.py FILE...  [--every 100] [--tagger DIR] [--language DIR]

The files should be clean, and not among the models' training texts. One tsheg in
`--every` is lost, and a tenth as many are added.
"""

from __future__ import annotations

import argparse
import random
import time
from pathlib import Path

from boortho import Normalizer
from boortho.canonical import TSHEG, canonicalize
from boortho.model_files import LANGUAGE_MODEL
from boortho.tsheg_model import TSHEG_MODEL, load


def _is_letter(char: str) -> bool:
    return "ཀ" <= char <= "ཬ"


def miscut(text: str, every: int, rng: random.Random) -> tuple[str, int, int]:
    """`text` with tshegs lost and added, and how many of each."""
    pieces = []
    lost = added = 0
    for i, char in enumerate(text):
        between = i and i + 1 < len(text) and text[i - 1] > "\u0f3f"
        if char == TSHEG and between and _is_letter(text[i + 1]):
            if rng.random() * every < 1:
                lost += 1
                continue
        elif _is_letter(char) and between and rng.random() * every * 10 < 1:
            added += 1
            pieces.append(TSHEG)
        pieces.append(char)
    return "".join(pieces), lost, added


def cuts(text: str) -> list[bool]:
    """Whether something stands before each letter of `text`."""
    return [
        not (i and text[i - 1] > "\u0f3f") for i, c in enumerate(text) if c > "\u0f3f"
    ]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("files", nargs="+", type=Path)
    parser.add_argument("--every", type=int, default=100)
    parser.add_argument("--tagger", default=TSHEG_MODEL)
    parser.add_argument("--language", default=LANGUAGE_MODEL)
    args = parser.parse_args()

    normalizer = Normalizer(
        types="tsheg", tsheg_model=load(args.tagger, args.language), from_ocr=True
    )
    rng = random.Random(7)
    tshegs = applied = suggested = lost = added = 0
    put_back = removed = spoilt = 0
    seconds = 0.0
    examples = []
    for path in args.files:
        text = canonicalize(path.read_text(encoding="utf-8"))
        began = time.perf_counter()
        log = normalizer.normalize(text).change_log
        seconds += time.perf_counter() - began
        sure = [c for c in log if c.status == "applied"]
        here = text.count(TSHEG)
        print(
            f"{path.name}: {here} tshegs, {len(sure)} changes applied, "
            f"{len(log) - len(sure)} suggested"
        )
        tshegs += here
        applied += len(sure)
        suggested += len(log) - len(sure)
        for change in rng.sample(log, min(4, len(log))):
            around = text[max(0, change.start - 30) : change.end + 30]
            examples.append(
                f"{change.rule_id} {change.source} → {change.target}: {around!r}"
            )
        wrong, more_lost, more_added = miscut(text, args.every, rng)
        lost += more_lost
        added += more_added
        right = normalizer.normalize(wrong).text
        for truth, before, after in zip(cuts(text), cuts(wrong), cuts(right)):
            put_back += truth and not before and after
            removed += before and not truth and not after
            spoilt += before == truth != after
    print(f"{len(args.files)} files, {tshegs} tshegs")
    print(f"clean text: {applied} changes applied, {suggested} only suggested")
    print(
        f"lost tshegs: {lost}, {put_back / max(1, lost):.1%} put back; "
        f"added: {added}, {removed / max(1, added):.1%} removed; {spoilt} spoilt"
    )
    print(f"{tshegs / seconds:.0f} syllables a second")
    print("\nSome changes to the clean text:", *examples, sep="\n  ")


if __name__ == "__main__":
    main()
