# 8. Look-alike letters are tried in context, and only suggested

Date: 2026-12-30

## Decision

An optional pass, `look-alike`, finds a letter that was taken for another one:
མངུན for མདུན. For each letter of a syllable it tries the letters that typists are
known to have confused with it, and asks KenLM which one fits its neighbours.

- The score is what KenLM gains (log10) plus log10 of how often the confusion
  happens. A change is suggested when this is above 2.5.
- A letter is the same wherever it stands: ང for ད also covers སྔ for སྡ.
- Only classical syllables that KenLM knows are tried.
- Sanskrit, and the syllables near it, are left alone.
- It never changes the text by itself, and it is off by default.

## Why

Such a mistake seldom keeps the sound of the word. The homophone pass then looks
among the wrong words: on a printed prayer book it changed སྡོན to འདོན, where the
right word is སྔོན. The form of the syllable does not help either: མངུན, སྡོན and ལྔན
are all well formed.

The confusions come from BDRC's double-keyed transcriptions, where each typist is
compared with the final text. They differ between dbu can and dbu med, so the
rates of the two are averaged. One table made this way does about as well on each
script as a table made for it alone.

This is the pass on the test split of
[tibetan-spelling-correction-dataset](https://huggingface.co/datasets/BDRC/tibetan-spelling-correction-dataset).
The margin was chosen on the validation split.

| | Syllables | Suggestions | Exactly what the reviewer wrote | Where the reviewer changed nothing |
|---|---|---|---|---|
| dbu can | 23,861 | 196 | 87 (44%) | 103 |
| dbu med | 30,964 | 142 | 81 (57%) | 32 |

Some of the last column are mistakes the reviewer left, but nobody has counted
them. At about one right in two, only an editor can decide.

The dataset and the confusion table come from the same transcription project, so
some of these pages may have been counted in the table.

## Consequences

- It is meant for proofreading, not for normalizing without a reader.
- A lost or added letter is not found: only one letter for another.
- ལྷ no longer counts as Sanskrit in `protect.py`. It did, because of its subjoined
  ཧ, and the syllables near it were skipped. The other passes that use this test
  (homophones, particles, Old Tibetan) now read these places too. On the same
  prayer book the homophone pass went from 162 to 169 changes, and one of the
  seven new ones is wrong and applied: ལྔན to བརྔན, for ལྡན.
- `scripts/build_letter_confusions.py` makes the table, and
  `scripts/evaluate_lookalikes.py` the figures above. Tests use a fake model.

## Left out

- **The rates of whole stacks**, which is how the paper counts them. The list depends
  on the pages transcribed: it had རྡ for རྔ but not རྔ for རྡ. At the same margin it was
  right less often (dbu can 42%, dbu med 48%), though it found more in dbu med (127),
  because it also held vowels left out or added.
- **Vowels left out or added**, as a letter confused with nothing: 118 more
  suggestions in the test, of which 25 are right.
- **A list of pairs made by hand** (ད/ང, པ/བ, ཅ/ཙ...), all given the same weight. For the
  same number of right suggestions it made several times more wrong ones.
- **A separate table for each script**, chosen by the caller. The gain was small.
- **A second opinion from ByT5** (`BDRC/Bo-Spell-Checker`), asked only about what KenLM
  lets through. Keeping what it also prefers is right more often (dbu can 49 of 90,
  dbu med 35 of 49) but loses four in ten of the right suggestions. A higher margin
  gives nearly the same for the same number of suggestions (44 of 90, 37 of 49).
  Adding its score to the margin changed little.
