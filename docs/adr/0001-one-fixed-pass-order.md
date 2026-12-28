# 1. One fixed pass order

Date: 2026-12-28

## Decision

The passes run in one order, defined in `boortho/order.py`: abbreviations, Old
Tibetan, archaic words, variant spellings, particles. Callers choose which
passes run. They cannot change the order.

## Why

Each pass reads what the pass before it wrote, so another order gives another
result. Particles show it best. In `བདཾ་གྱི་`, with an entry `བདཾ → བོད`, the
right particle is ཀྱི because of the ད of བོད. A particle pass that ran first
would see `བདཾ`, and leave གྱི alone.

- Abbreviations come first: an abbreviation is not a syllable, so no other pass
  can read it.
- Old Tibetan comes before the word lists, which are written with classical
  syllables. མྱེད་པ has to become མེད་པ before a list can recognize it.
- Archaic words come before variant spellings, because a modernized word can
  still have a more familiar spelling.
- Particles come last: they depend on the final letter of the syllable before.

The README used to say that ordering was the caller's decision. That made every
caller find this out again.

## Consequences

- Old Tibetan and particles are part of `normalize`, but do not run unless asked
  for. What `normalize(text)` does has not changed.
- A new pass needs a place in the table, and a reason for it.
