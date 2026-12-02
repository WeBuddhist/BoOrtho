# 05: Ambiguous entries become suggestions

**What to build:** when the longest match at a position is an ambiguous entry, BoOrtho doesn't rewrite it. It records a suggestion in the change log and leaves the text unchanged, so the user can review it and decide.

See the spec, **Implementation Decisions → Lexicons** (the three causes of `ambiguous: true`) and **Further Notes** (the glossary update and the decisions made in the spec).

**Blocked by:** 02 (Normalize abbreviations end to end, with a change log)

**Status:** resolved

- [x] An entry with `ambiguous: true` that wins the longest match produces a change-log record with status `suggested`. The text at that span is left unchanged.
- [x] No shorter entry is tried inside a span taken by an ambiguous match.
- [x] Suggested records never affect the round trip: undoing the applied records alone still reproduces the original text.
- [x] Tests cover a suggested match, an ambiguous entry that is longer than an unambiguous one at the same position, and a text mixing applied and suggested records.
- [x] `GLOSSARY.md`'s **Ambiguous entry** definition covers all three causes in the prepared data: the source is also a valid word, the source has more than one possible target, or a variant-spelling pair's direction is undecided.

## Comments

Resolved on the `normalization` integration branch in a96f0b0. Code-review fixes for tickets 01–06 landed in f970dad.
