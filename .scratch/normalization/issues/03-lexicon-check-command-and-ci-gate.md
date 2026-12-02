# 03: Lexicon check, `boortho check` command, CI gate

**What to build:** a lexicon maintainer can check one or more lexicon files and see every error and warning, from Python or with `boortho check`. CI runs the check on the bundled lexicons, so a broken lexicon can't be merged.

See the spec, **Implementation Decisions → Lexicon check** and **Testing Decisions → The bundled lexicons**.

**Blocked by:** 02 (Normalize abbreviations end to end, with a change log), which provides the lexicon loader and the canonical form

**Status:** resolved

- [x] A public check function takes one or more lexicon files and returns its findings, each marked as an error or a warning, naming the file and row.
- [x] **Errors:** a duplicate `source`; a `target` that is also a `source` in the same lexicon; an entry whose `source` equals its `target`; a `source` or `target` that is not only Tibetan Unicode block characters; a missing required column; an `ambiguous` value other than `true`/`false`.
- [x] **Warning:** the same `source` in more than one lexicon.
- [x] All comparisons use the same canonical form as matching, with any trailing tsheg stripped. Two encodings of one form, or one form with and without a final tsheg, count as duplicates.
- [x] The package registers a `boortho` console command with a `check` subcommand. It prints the findings and exits non-zero on any error.
- [x] Each error case and the warning has its own test. A clean lexicon produces no findings.
- [x] A test runs the check on the three bundled lexicons from the installed package and expects no errors. The known `གསུབ` clash between abbreviation and variant-spelling is the only warning.
- [x] CI runs `boortho check` on the bundled lexicons and fails on any error.

## Comments

Resolved on the `normalization` integration branch in e45d23c. Code-review fixes for tickets 01–06 landed in f970dad.
