# 4. The corpus decides what is applied and what is only suggested

Date: 2026-12-28

## Decision

An entry of the abbreviation, archaic or variant-spelling lexicon is applied only
if BoCorpus clearly prefers its target. It is a suggestion (`ambiguous`) when:

- the source is a third or more of all occurrences of the two forms, or
- for a variant spelling, the source is the usual form between the same
  neighbours: in ten contexts or more, and twice as many as the target, or
- the source is also another word, found by reading what the entry changed.

With fewer than ten occurrences the counts say nothing, and the entry stays as
it was.

## Why

Dictionaries list variants without saying which one people write. Applying such
an entry can replace the usual spelling with a rare one:

| Entry | Source : target in BoCorpus | |
|---|---|---|
| སྩོགས → སོགས (`OLD-0001`) | 1,655 : 594,693 | applied |
| ཐེ་ཙོམ → ཐེ་ཚོམ | 1,345 : 19,804 | applied |
| སྙན་དངགས → སྙན་ངག | 592 : 647 | suggested |
| སོས་དལ → སོས་གདལ | 156 : 0 | retired, it was backwards |

Counts alone are not enough. མདོམས is rarer than འདོམས, but འདོམས is also a
measure. Where མདོམས occurs, the corpus hardly ever writes འདོམས.

## Consequences

- Each entry has its counts in the `corpus` column, and `boortho explain` shows
  them. A test fails if an entry is applied against its counts.
- 298 entries that used to be applied are now suggestions. A project that wants
  them can give its own lexicon with `ambiguous` set to `false`.
- The old-tibetan lexicon has the counts but not the rule: BoCorpus is mostly
  classical, and the pass only runs when asked for.
- The counts favour what is in BoCorpus, mostly canonical and religious texts.
