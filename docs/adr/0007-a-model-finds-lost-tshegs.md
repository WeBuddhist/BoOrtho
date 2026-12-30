# 7. A model finds lost tshegs, and only suggests unless the text is OCR

Date: 2026-12-30

## Decision

An optional pass, `tsheg`, finds tshegs that were lost (ལསོགས་པ for ལ་སོགས་པ) or put
inside a syllable (སོ་གས་པ for སོགས་པ). It asks a model, and limits what it can do:

- It only adds and removes tshegs. It never touches a letter, a shad or a line break.
- By default it only suggests. With `from_ocr` it applies the changes it is sure of
  (`TSH-LOST`, `TSH-EXTRA`, `TSH-MOVED`) and suggests the others (`-MAYBE`).
- It leaves alone whatever is neither a classical syllable nor several run together:
  Sanskrit, and scribes' abbreviations such as སེཾས.
- It leaves alone the last syllable of a text that stops without a tsheg or a shad,
  because the syllable may go on in the next piece.
- The pass is off by default, and its libraries are an optional extra.

It runs right after abbreviations: a lost tsheg hides two syllables from every pass
that follows.

## Why

A lost tsheg is the most common mistake of OCR, and no list can hold it, since any
two syllables can run together. But the letters are right, so they say where the
tsheg goes.

Two models judge together: a small one that reads letters both ways (a GRU, 1.8
million parameters), and the KenLM language model of the homophone pass, which is
only asked where there is some doubt. The first was trained on BoCorpus with tshegs
taken out and added at random.

This is the pass on real OCR of Tengyur woodblock prints, against clean texts of the
same editions. Every passage of these works, in any edition, was taken out of the
training texts of the first model. The language model has read them.

| With `from_ocr` | Lost tshegs put back | Extra ones removed | Right places spoilt | Wrong syllables |
|---|---|---|---|---|
| Google Vision | 70% of 141,037 | 52% of 25,583 | 1,119 | 43.6% → 34.4% |
| Yigdzin | 47% of 4,122 | 25% of 3,948 | 78 | 10.1% → 9.9% |
| BDRC OCR app, v1 | 58% of 8,794 | 20% of 5,350 | 1,467 | 22.6% → 21.9% |

If the suggestions are followed too:

| | Lost tshegs put back | Extra ones removed | Right places spoilt | Wrong syllables |
|---|---|---|---|---|
| Google Vision | 85% | 62% | 2,911 | 43.6% → 33.1% |
| Yigdzin | 53% | 33% | 243 | 10.1% → 9.8% |
| BDRC OCR app, v1 | 69% | 26% | 2,713 | 22.6% → 21.8% |

Each engine has 1.4 to 1.9 million tshegs. A place only counts where the letters
around it were read correctly.

### Why it only suggests otherwise

On manuscripts transcribed as they are written, an earlier version of the model
changed far more right places than wrong ones: scribes do write ལསོགས་པ and ཡིགེ. There,
only an editor can say whether it is a mistake.

## Consequences

- An engine that seldom loses a tsheg gains little. The pass is mostly worth it for
  Google Vision.
- Where editions differ on a tsheg (པའམ or པ་འམ), the pass prefers the usual form. Some of
  the places counted as spoilt are of this kind, and nobody has counted them.
- Whole pages work better than single lines.
- It reads about 9,000 letters a second on one processor.
- The result depends on the version of the models, so it is pinned in
  `boortho/tsheg_model.py` and `boortho/model_files.py`.
- Tests use fake models. `scripts/evaluate_tshegs.py` runs the real ones.

## Left out

A model six times larger gave no better result on scans of printed books, and was four
times slower.
