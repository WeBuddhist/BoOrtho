# 10. Parallel passages: the pass is BoOrtho's, the corpus is the caller's

Date: 2026-12-31

## Decision

An optional pass, `parallel`, compares a text with a corpus. Where other texts have
the same syllables around a place and another syllable in it, it suggests theirs.

- BoOrtho has no corpus and names none. `boortho index` makes an index of any set
  of texts, and the pass stops with an error if it is not given one.
- A passage is seven syllables. One of the five in the middle may differ, and the
  other six must be the same. Shads and line breaks are not read.
- The other reading must be in at least 2 texts, and in 3 times more texts than the
  one written here.
- It must look like the same word: one letter or sign may differ, or two when both
  syllables have at least four.
- It never changes the text by itself, and it is off by default.

## Why

Tibetan texts quote one another so much that many mistakes can be seen by
comparison alone, without a model. This also finds what the models miss, such as
one tense of a verb for another.

Which corpus is right depends on the text, and some corpora cannot be published.
So the index is a directory that the caller makes and keeps.

It holds hashes of the passages, the readings and the number of texts, not the texts
or their names. That is not a protection: someone who has a passage can find out
whether the corpus has it. The index of a private corpus must stay private.

## What it takes

[BoCorpus](https://huggingface.co/datasets/openpecha/BoCorpus) (1,039 texts, 154
million syllables) was indexed in three and a half minutes on one processor, with
under 5 GB of memory. The index is 1.1 GB. Reading it, the pass takes about a
second for a book of 240,000 characters.

Only passages with a reading in 2 texts are kept, 64 million here. The others can
never lead to a suggestion.

## How well it does

With that index, on the test split of
[tibetan-spelling-correction-dataset](https://huggingface.co/datasets/BDRC/tibetan-spelling-correction-dataset).
The limits above were chosen on the validation split and on another book.

| | Syllables | In a known passage | Suggestions | Exactly what the reviewer wrote | Where the reviewer changed nothing |
|---|---|---|---|---|---|
| dbu can | 23,861 | 2,817 (12%) | 178 | 47 (26%) | 126 |
| dbu med | 30,964 | 1,850 (6%) | 136 | 33 (24%) | 89 |

This test shows less than the pass can do, because it is made of single lines, half
of them of nine syllables or fewer. A passage of seven often does not fit, and the
first and last syllables are never looked at. Where there are five syllables on each
side, 20% (dbu can) and 9% (dbu med) are in a known passage. In a whole book of
prayers it was 62%.

The reviewer corrected 175 syllables in known passages, one for one. The pass finds 80
of them.

In the last column there are mistakes the reviewer left (གཟུགས་བསྙན for གཟུགས་བརྙན),
abbreviations that the `abbreviation` pass would have written out first, and real
differences between editions. Nobody has counted them.

Some of these pages may be in BoCorpus too, in this or another edition.

## Consequences

- It is meant for proofreading, not for normalizing without a reader.
- It says nothing about a passage that no other text has. The closer the corpus is
  to the text, the more it finds.
- Each text given to the index should be a whole work or volume. If one work is cut
  into many texts, what it repeats counts as several witnesses.
- Two mistakes side by side hide each other, and so does a syllable left out or added
  next to a mistake.
- A mistake that most of the corpus shares is suggested as well.
- It runs before the passes that change spellings, because the corpus has not been
  through them.

## Left out

- **An index to download.** It would make one corpus the default.
- **Two differences in short syllables.** It allowed ནི → དང, and only 15 of 122 more
  suggestions were right on the validation split.
- **Ten times more texts instead of three.** A little more often right (31% against 29%
  on the validation split), but it finds fewer mistakes in a text that the corpus
  already has with the same mistake.
