# 5. A model corrects homophones, within limits

Date: 2026-12-29

## Decision

An optional pass, `homophone`, corrects syllables that sound right and are
misspelt. It asks a model, and limits what the model can do:

- It only chooses among spellings of the same sound. It cannot write another word
  that sounds different.
- It is followed only above a fixed margin.
- Exactly the same sound is applied (`HOM-SAME`). A close sound is only suggested
  (`HOM-CLOSE`).
- Sanskrit, and the three syllables on each side of it, are left alone.
- The pass is off by default, and its libraries are an optional extra.

It runs after the word lists and before the particles.

## Why

A lexicon entry says "this form is always wrong". Most misspellings are not like
that: བརྟན and བསྟན are both words, pronounced alike, and only the sentence says
which one is meant.

Two models judge together: one that writes each syllable from its sound and its
neighbours, and a KenLM language model on the four syllables before and after.
They were tested on 48 texts kept out of their training, in the passages that do
not occur in the training texts either. Syllables were replaced by homophones that
people really write by mistake:

| Correct syllables wrongly changed | Mistakes repaired, KenLM alone | both models |
|---|---|---|
| 0.1% | 79.3% | 89.2% |
| 0.25% | 88.4% | 93.9% |
| 0.5% | 92.6% | 96.3% |

This is for exactly the same sound. For close sounds both models together repair
70% of the mistakes at 0.1%, which is why they are only suggested.

The margins are those of the first row, 3.9 and 5.0: a normalizer that spoils a
good text is worse than one that misses a mistake.

### Whole texts

The table is an average over many passages. Through `scripts/evaluate_homophones.py`,
on up to 30,000 characters of each of the five test texts that are almost entirely
new, with one syllable in fifty misspelt:

| Text | Correct syllables changed |
|---|---|
| Bon Kangyur I4PD4023, with medical recipes | 0.61% |
| Derge Tengyur v018 | 0.04% |
| Derge Tengyur v187 | 0.00% |
| Tsadra P000040_v001 | 0.04% |
| Tsadra P000264_v001 | 0.13% |

Of 494 inserted mistakes, 78% were put right. These mistakes are drawn by frequency,
and are less natural than those of the table above.

**Technical vocabulary is the weak point**: in the medical text the pass changes
about 1 syllable in 160.

## Consequences

- "Correct" here means "as in BoCorpus", whose texts have their own mistakes. Some
  of the 0.1% are real corrections, and nobody has counted them.
- About one correct syllable in a thousand is still changed, so a text with very
  few mistakes can come out worse. The change log lists every change.
- Two forms of a verb that sound the same (སྒྲུབ and བསྒྲུབ) are judged like any other
  homophones, so a change can be one of tense.
- An unusual spelling an author chose, or a rare name, can be replaced by a common
  one.
- The result depends on the version of the models, so it is pinned in
  `boortho/homophone_model.py`.
- It is slow: about 250 syllables a second on 16 processors, a little over an hour
  for a million syllables.
- Tests use fake models. `scripts/evaluate_homophones.py` runs the real ones.
