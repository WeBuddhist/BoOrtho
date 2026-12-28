# 3. Old Tibetan rules only touch what classical Tibetan cannot write

Date: 2026-12-28

## Decision

An Old Tibetan rule works on whole syllables. It acts only if classical Tibetan
cannot write the syllable, and only if it can write the result. Two rules are
exempt, because they rewrite something classical Tibetan does not have: the
reversed gigu, and མྱ before ི or ེ. The pass only runs when asked for.

## Why

The rules come from `normalize_old_tib` in botok, which replaces letters wherever
it finds them. That breaks correct words:

| botok's rule | is right for | but also changes |
|---|---|---|
| `སྟེ` → `ས་ཏེ` | དྲངསྟེ → དྲངས་ཏེ | བསྟེན → བས་ཏེན |
| `པོ་ཉ` → `ཕོ་ཉ` | པོ་ཉ → ཕོ་ཉ | པོ་ཉིད → ཕོ་ཉིད |
| `སྠ` → `སྟ` | སྠོན → སྟོན | the Sanskrit སྠཱ → སྟཱ |

"Can classical Tibetan write it?" is answered from a table of what a syllable
can start with and the endings it takes (`boortho/syllables.py`). It is about
form only: it does not say that a syllable is a word.

Run over the Derge Kangyur, 25 million syllables of classical text, the rules
make about 400 changes. Many are real corrections (གསོལད → གསོལ).

## Consequences

- A wrong spelling that is also a possible syllable is left alone. Such words go
  in `lexicons/old_tibetan.tsv` (སྩོགས → སོགས).
- When Sanskrit is as likely as Old Tibetan (ཀྲྀ, སྠ), the change is only
  suggested.
- Merged སྟེ needs to know if the word ends in ས. The word list `final-sa` says so.
- Each habit is a change of its own: མྱྀང → མྱིང → མིང is two records.
