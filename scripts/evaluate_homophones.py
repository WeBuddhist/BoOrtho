"""Measure the homophone pass, with its real models, on text that is well spelt.

Two questions:

- how much does it change in a text that has nothing to correct?
- when a syllable is replaced by a homophone, how often is it put right?

Usage::

    python scripts/evaluate_homophones.py FILE...  [--every 100] [--spelling DIR] [--language DIR]

The files should be clean, and not among the models' training texts: the model
card lists the ones that were kept out.
"""

from __future__ import annotations

import argparse
import random
import time
from collections import defaultdict
from pathlib import Path

from boortho import APPLIED, Normalizer
from boortho.homophone_model import LANGUAGE_MODEL, SPELLING_MODEL, HomophoneModel, load
from boortho.matching import tokenize
from boortho.protect import NOT_TIBETAN


def misspell(
    text: str, model: HomophoneModel, every: int, rng: random.Random
) -> tuple[str, dict[int, str]]:
    """`text` with one syllable in `every` replaced by another spelling of exactly
    the same sound, the common ones more often; and what stood at each place.
    Spellings with Sanskrit signs are not used: the pass leaves those alone."""
    spellings, counts = model.spellings, model.counts
    by_sound = defaultdict(list)
    for i, sound in enumerate(model.exact_sounds):
        if sound and not NOT_TIBETAN.search(spellings[i]):
            by_sound[sound].append(i)
    pieces = []
    truth = {}
    position = copied = 0
    for start, end in tokenize(text):
        i = model.number_of(text[start:end])
        others = [j for j in by_sound[model.exact_sounds[i]] if j != i] if i else []
        if not others or rng.random() * every >= 1:
            continue
        [wrong] = rng.choices(others, [counts[j] for j in others])
        pieces += [text[copied:start], spellings[wrong]]
        position += start - copied
        truth[position] = text[start:end]
        position += len(spellings[wrong])
        copied = end
    return "".join([*pieces, text[copied:]]), truth


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("files", nargs="+", type=Path)
    parser.add_argument("--every", type=int, default=100)
    parser.add_argument("--spelling", default=SPELLING_MODEL)
    parser.add_argument("--language", default=LANGUAGE_MODEL)
    args = parser.parse_args()

    model = load(args.spelling, args.language)
    normalizer = Normalizer(types="homophone", spelling_model=model)
    rng = random.Random(7)
    syllables = changed = suggested = errors = found = repaired = 0
    seconds = 0.0
    examples = []
    for path in args.files:
        text = path.read_text(encoding="utf-8")
        began = time.perf_counter()
        log = normalizer.normalize(text).change_log
        seconds += time.perf_counter() - began
        applied = [c for c in log if c.status == APPLIED]
        changed += len(applied)
        here = sum(text[s] > "\u0f3f" for s, _ in tokenize(text))
        syllables += here
        print(f"{path.name}: {len(applied) / here:.2%} of {here} syllables changed")
        suggested += len(log) - len(applied)
        for change in rng.sample(applied, min(4, len(applied))):
            around = text[max(0, change.start - 30) : change.end + 30]
            examples.append(f"{change.source} → {change.target}: {around!r}")
        wrong, truth = misspell(text, model, args.every, rng)
        fixes = {
            c.start: c.target
            for c in normalizer.normalize(wrong).change_log
            if c.status == APPLIED
        }
        errors += len(truth)
        found += sum(start in fixes for start in truth)
        repaired += sum(fixes.get(start) == right for start, right in truth.items())
    print(f"{len(args.files)} files, {syllables} syllables")
    print(
        f"clean text: {changed / syllables:.3%} changed, {suggested / syllables:.3%} suggested"
    )
    print(
        f"misspelt homophones: {errors}, {found / errors:.1%} changed, {repaired / errors:.1%} put right"
    )
    print(f"{syllables / seconds:.0f} syllables a second")
    print("\nSome changes made to the clean text:", *examples, sep="\n  ")


if __name__ == "__main__":
    main()
