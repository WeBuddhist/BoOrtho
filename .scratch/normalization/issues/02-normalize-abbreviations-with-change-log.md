# 02: Normalize abbreviations end to end, with a change log

**What to build:** the tracer bullet. A user calls `normalize()` on a Tibetan text and gets back the normalized text and a change log. In this ticket only the `abbreviation` replacement type runs. Every abbreviation that matches whole syllables is expanded to its full form. Each change-log record points back into the original text, and undoing the change log gives back the original exactly.

See the spec, **Implementation Decisions → Public interface**, **→ Lexicons**, **→ Matching** and **→ Change log**, and **Testing Decisions**.

**Blocked by:** 01 (Rename to `boortho`, move to Python 3.10, bundle the lexicons)

**Status:** resolved

- [x] `normalize()` takes the text, the enabled replacement types, optional per-type lexicon paths and a replace flag. It returns a result with the normalized text and the change log. In this ticket only `abbreviation` has to work.
- [x] Lexicon files are parsed as unquoted UTF-8 TSV with a header row: required `source`, `target`, `ambiguous` (`true`/`false`), optional `reference`, `note`. A trailing tsheg on `source` or `target` is stripped on load.
- [x] By default the bundled abbreviation lexicon is used. A user lexicon path extends it, with the user's entry winning on a clash of `source`. With the replace flag, the user lexicon is used alone.
- [x] The text is split into syllables at the tsheg. An entry matches only a run of whole syllables, never part of a syllable.
- [x] The text is scanned left to right. At each position the longest matching entry wins, including multi-syllable entries.
- [x] Text and lexicon sources are compared in one canonical Unicode form, covering decomposition (e.g. U+0F73 vs U+0F71 U+0F72) and the order of characters in a stack. Change-log positions are code-point offsets into the original text.
- [x] The target form is inserted as written in the lexicon. The text's own tsheg after the match is left in place, so a replacement never adds or removes a tsheg.
- [x] Everything outside a replacement is left byte-for-byte unchanged.
- [x] Each change-log record has an id, start and end in the original text, the source form as it appears in the text, the target form, the replacement type, the lexicon entry used (lexicon name and row), and a status (`applied`). It also has an empty link to an earlier record, which ticket 04 fills in.
- [x] A shared test helper undoes the applied records, last first, and asserts the result equals the original text. Every normalization test in this ticket uses it.
- [x] Tests write their own small lexicons. The canonical-Unicode test uses real abbreviation entries taken from the bundled file, at least one whose source changes under canonical decomposition.

## Comments

Resolved on the `normalization` integration branch in 079646e. Code-review fixes for tickets 01–06 landed in f970dad.
