# 8. Visarga or terma shad: the syllable before decides

Date: 2026-12-30

## Decision

An optional pass, `visarga`, runs first and tells ཿ from ༔ where a text has one
for the other.

- ཿ that ends a clause after a Tibetan syllable becomes ༔ (`VIS-TERMA`).
- ༔ inside a word of the `visarga` word list becomes ཿ (`VIS-WORD`).
- Two rarer cases are only suggested: ཿ between a closed Tibetan syllable and a
  letter (`VIS-TERMA-INSIDE`), and ༔ inside a mantra (`VIS-SEED`).

## Why

In Sanskrit ཿ only follows a vowel, so after a syllable closed by a suffix
(བསྐྱེདཿ) it cannot be a visarga. After an open one (ལཿ) the pass asks for
Tibetan before it. A dictionary cannot decide this alone: the Monlam Grand
Tibetan Dictionary itself has ཿ for ༔ in places (ལསཿའགོས). It does give the
words that need protecting. Of its 7,503 headwords with ཿ, the rules take about
60 for Tibetan, and the word list has nearly all of those.

In BoCorpus `VIS-TERMA` changes 17,026 signs in 124 texts, 15,944 of them in seven
texts. `VIS-WORD` changes 10, all rightly.

## Consequences

- The syllables of mantras (ཧོཿ, ཛཿ, ཨཱཿ) are never changed to ༔. Treasure texts
  write both, and nothing in the text says which was meant.
- Lists of Sanskrit words are the weak point: in two grammars (v208 and v211) a
  word such as བ་ཡསཿ, which Tibetan could also write, loses its visarga. This is
  one reason the pass only runs when asked for.
- ཿ before ། is always left alone: there it is Sanskrit.
