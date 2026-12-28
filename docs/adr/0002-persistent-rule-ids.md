# 2. Every rule has a persistent id

Date: 2026-12-28

## Decision

Every lexicon entry and every other rule has an id that is stored with it and
never reused. Every change-log record carries the id of its rule.

## Why

A reader who sees a proposed change needs to know where it comes from, and a
reviewer who finds a bad one needs to name it. A record used to point at a file
and a row. That stops being true as soon as a line is added above it: when 827
entries were removed from the variant-spelling lexicon, most of the others got a
new row.

- **Numbers for lexicon entries** (`ABB-0090`): there are too many to name.
- **Names for the other rules** (`PAR-GEN-KYI`): there are few, and a name can be
  read without looking it up.

An id says which rule it is, not what the rule currently does. If the target of
an entry is corrected, the id stays. Each change-log record holds its own target,
so an old log is still right about what was done.

## Consequences

- A removed entry moves to `lexicons/retired.tsv` with the reason. A test
  compares the rules with `tests/data/rule_ids.txt` and fails if an id is gone.
- Rules can be switched off one by one, with `disable`.
- `docs/rules.md` is written from the rules, and a test fails if it is out of
  date.
- The lexicons are edited by hand from now on. `scripts/build_lexicons.py` used
  to overwrite them; it now writes to `build/`.
