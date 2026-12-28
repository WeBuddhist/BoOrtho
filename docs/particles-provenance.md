# Provenance of the particle engine

`src/boortho/particles.py`, `rules.py`, `protect.py` and `data/ambiguous.json` are absorbed from the
`tibetan-particles` package of buda-base/BoSpell (`packages/tibetan-particles`), taken at commit
`76eb6ef7e68d4f523a806a7357c837a4b5991c22` ("Add corpus-learned particle exceptions and the optimized
byT5 tooling").

Upstream is MIT licensed, the same licence as BoOrtho (see `LICENSE`); the absorbed code is distributed
under it.

What changed in the absorb: upstream `segment.py`, its string-rule (regex) path and its CLI are dropped.
The engine uses BoOrtho's segmenter; the tagged tokens it needs come from `TaggedSegmenter.tokens`
(`boortho.segment`). `protect.py` and `ambiguous.json` are unchanged apart from removing the now-meaningless
`needs_botok` flag. `rules.py` has since gained rule ids, rules after a vowel sign, rules for གྱང, and
rules that are only suggested; [rules.md](rules.md) lists them all. To bring later upstream fixes across, diff against that commit.
