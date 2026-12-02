# 06: `boortho normalize` command

**What to build:** a user can normalize a text file from the command line, with the same control as the Python API, and get the normalized text plus a JSONL change log they can review or feed to another tool.

See the spec, **Implementation Decisions → CLI** and **Testing Decisions → Seams under test**.

**Blocked by:**
- 03 (Lexicon check, `boortho check` command, CI gate), which provides the `boortho` command
- 04 (All three replacement types, in the fixed pass order), which provides the types
- 05 (Ambiguous entries become suggestions), which settles the final change-log record shape

**Status:** resolved

- [x] `boortho normalize` takes an input file and writes the normalized text to the file given with `-o`.
- [x] `--types` takes a comma-separated list of replacement types. All are on when it's omitted.
- [x] `--changes` writes the change log as JSONL, one record per line, with the same fields as the API's records, both applied and suggested.
- [x] Per-type lexicon paths and the replace flag are available as options and behave as in the API.
- [x] The command is a thin layer over `normalize()` and holds no normalization logic of its own.
- [x] End-to-end tests call the CLI entry point with arguments and check the output text file, the JSONL change log, and the exit status. That covers a run with all types, a run with `--types` limiting them, and a run with a user lexicon.

## Comments

Resolved on the `normalization` integration branch in 665c460. Code-review fixes for tickets 01–06 landed in f970dad.
