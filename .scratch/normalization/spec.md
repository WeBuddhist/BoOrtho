# Spec: Normalization

Status: ready-for-agent
Source: `docs/rfc-normalization.md`. Vocabulary: `GLOSSARY.md`.

## Problem Statement

Tibetan texts from older editions, OCR and digitized woodblock prints mix archaic forms, abbreviations (*bskungs yig*) and several variant spellings of the same word. Modern readers find these texts hard to read. Downstream tools such as search, segmentation, alignment and machine translation see the same word in many shapes and treat them as different words.

Today each project fixes this by hand or with its own one-off list. The lists are not shared or reviewed, and the fixes leave no record of what was changed. A reader cannot tell what the original said, and a pipeline cannot undo a bad replacement.

Pydurma (BEC) is adding resolvers for archaic and variant forms, but only to choose among readings already attested in collated editions. Nothing normalizes a single text on its own, and there is no shared, reviewed lexicon that both tools could load.

## Solution

BoOrtho becomes a Python package, `boortho`, that performs **normalization** of a single Tibetan text. It rewrites each matched form into its target form and returns two things: the normalized text and a **change log** of every replacement and suggestion.

There are three **replacement types**: `abbreviation`, `archaic` and `variant-spelling`. Each has its own **lexicon**, a reviewed TSV file shipped with the package. A user can turn each type on or off, and can extend or replace any bundled lexicon with their own.

Normalization never rewrites silently:
- **Ambiguous entries** are reported as suggestions instead of being applied.
- Every change points back into the original text.
- Applying the change log in reverse gives back the original text exactly.

The same behaviour is available from Python and from a `boortho normalize` command. A lexicon check runs in CI, so a broken lexicon cannot be merged.

## User Stories

1. As a digitizer of woodblock prints, I want to normalize a whole text in one call, so that I get a modern-readable version without editing it by hand.
2. As a digitizer, I want abbreviations expanded to their full form (e.g. ཐཾད → ཐམས་ཅད), so that readers who don't know *bskungs yig* can read the text.
3. As a digitizer, I want archaic forms rewritten to their modern equivalent, so that the text follows current orthography.
4. As a digitizer, I want variant spellings rewritten to the familiar spelling, so that one word has one shape across my corpus.
5. As a user, I want to enable only the replacement types I need, so that I can, for example, expand abbreviations but keep archaic forms.
6. As a user, I want all three replacement types on by default, so that the common case needs no configuration.
7. As a user, I want normalization to work on a single text with no other editions, so that I can use it on texts that have only one witness.
8. As a user, I want a form rewritten even when no edition attests the target form, so that normalization does not depend on collation.
9. As a user, I want every replacement recorded in a change log, so that I can see exactly what was changed.
10. As a user, I want each change-log record to give the start and end position in the original text, so that I can find the change in the source.
11. As a user, I want each change-log record to give the source form, target form, replacement type and the lexicon entry used, so that I can judge whether the replacement was right.
12. As a user, I want each change-log record to say whether it was applied or only suggested, so that I can tell real changes from suggestions.
13. As a user, I want ambiguous entries not replaced by default, so that a word that is valid in another sense is not wrongly rewritten.
14. As a user, I want ambiguous entries reported as suggestions in the change log, so that I can review them and apply the right ones myself.
15. As a user, I want applying the change log in reverse to reproduce the original text byte for byte, so that normalization is never a one-way loss.
16. As a user, I want everything outside a replacement left byte-for-byte unchanged, so that normalization touches nothing it doesn't have to, including punctuation, whitespace and line breaks.
17. As a user, I want forms that are not in any lexicon left alone, so that BoOrtho never guesses.
18. As a user, I want a match to cover whole syllables only, so that a lexicon entry never rewrites part of a syllable.
19. As a user, I want multi-syllable entries matched, so that an abbreviation that packs several syllables, or a multi-syllable archaic phrase, is replaced as a unit.
20. As a user, I want the longest matching entry to win, so that a multi-syllable entry is not broken up by a shorter entry inside it.
21. As a user, I want matching to ignore differences in Unicode encoding (e.g. U+0F73 vs U+0F71 U+0F72, or the order of characters in a stack), so that the same visible form matches however it was typed or OCR'd.
22. As a user, I want change-log positions to refer to my original text even when matching used a canonical form, so that positions line up with the file I gave.
23. As a user, I want the passes to run in a fixed order (abbreviation → archaic → variant-spelling), so that results are predictable and repeatable.
24. As a user, I want each pass to work on the output of the previous pass, so that an abbreviation that expands to an archaic form is also modernized.
25. As a user, I want a replacement that builds on an earlier one to appear as a linked entry in the change log, so that I can follow the chain from the original form to the final form.
26. As a user, I want the default lexicons to ship with the package, so that normalization works right after installation.
27. As a user, I want to pass my own lexicon file for any replacement type, so that I can add project-specific entries.
28. As a user, I want my lexicon to extend the bundled one by default, with my entry winning on a clash, so that I only need to list my additions and overrides.
29. As a user, I want a flag to replace the bundled lexicon with mine entirely, so that I can work only from my own list.
30. As a pipeline developer, I want a Python function that returns the normalized text and the change log, so that I can call normalization from my own code.
31. As a pipeline developer, I want no heavy dependencies (no botok), so that BoOrtho is cheap to install in any pipeline.
32. As a command-line user, I want `boortho normalize` to read a text file and write the normalized text, so that I can normalize files without writing Python.
33. As a command-line user, I want to choose replacement types with a flag, so that the CLI offers the same control as the API.
34. As a command-line user, I want to write the change log to a JSONL file, so that I can review it or feed it to another tool.
35. As a command-line user, I want to pass my own lexicon files and the replace flag on the CLI, so that the CLI can do everything the API can.
36. As a lexicon maintainer, I want each lexicon to be a plain TSV with the same columns (`source`, `target`, `ambiguous`, `reference`, `note`), so that I can edit it in a spreadsheet or a text editor.
37. As a lexicon maintainer, I want to record where an entry comes from and add a free-text note, so that reviewers can check it.
38. As a lexicon maintainer, I want CI to fail on a duplicate `source`, so that one form never has two targets.
39. As a lexicon maintainer, I want CI to fail when a `target` is also a `source` in the same lexicon, so that chains and loops are caught.
40. As a lexicon maintainer, I want CI to fail on an entry whose `source` equals its `target`, so that no-op entries don't pile up.
41. As a lexicon maintainer, I want CI to fail on text that is not valid Tibetan Unicode, so that typos and stray characters are caught.
42. As a lexicon maintainer, I want clashes between different lexicons reported only as warnings, so that I am told about them but not blocked, since the pass order settles them.
43. As a lexicon maintainer, I want to run the same lexicon check locally, so that I can fix problems before opening a PR.
44. As a reviewer who reads Tibetan, I want new lexicon entries to arrive as PRs to readable TSV files, so that I can review each entry before it ships.
45. As a Pydurma maintainer, I want to load BoOrtho's lexicons from the installed package, so that Pydurma's resolvers use the same reviewed lists instead of keeping their own.
46. As a project maintainer, I want normalization evaluated on one real text, with precision reported per replacement type, so that we know how good each lexicon is before setting a target.
47. As a project maintainer, I want the template package `project_name` renamed to `boortho`, so that the package, the import and the CLI share the project's name.
48. As a project maintainer, I want the package to require Python 3.10, with CI testing on 3.10, so that we build on a supported Python and can use its newer syntax.
49. As a lexicon maintainer, I want to regenerate the bundled lexicons from the source lists with one script, so that a change to a source list reaches the package without hand-editing TSVs.
50. As a lexicon maintainer, I want a trailing tsheg in a lexicon form to make no difference, so that lists from different sources can be used without reformatting.
51. As a reviewer who reads Tibetan, I want entries whose direction was chosen arbitrarily to say so in their note, so that I know which ones to check first.

## Implementation Decisions

**Package**
- The template package `project_name` is renamed to `boortho` everywhere: the distribution name, the import name, and the coverage target in CI. The template's example module and its test are removed.
- The package targets **Python 3.10**. The template's Python 3.8 pins all move to 3.10 together:
  - the minimum Python version in the package metadata (3.10 or later)
  - the Python version CI tests on
  - mypy's target Python version
  - pyupgrade's target in pre-commit (3.10 and later)
  
  The code may use 3.10 features, such as `X | Y` union types and `match` statements.
- The package has no runtime dependencies. In particular there is no botok dependency in v1.
- The package registers a `boortho` console command.

**Public interface: normalization**
- One public function takes the text, the set of enabled replacement types (all three by default; a single type name is also accepted), optional per-type lexicon paths, and the replace flag. The replace flag is off by default, meaning a user lexicon extends the bundled one.
- The loader for the bundled lexicons is public too, so other tools (such as Pydurma) can load the same lists from the installed package.
- It returns a result object with two fields: the normalized text and the change log.
- This function is the main seam. Everything else is internal and is reached through it.

**Lexicons**
- There is one lexicon per replacement type, each a UTF-8 TSV with a header row.
- Required columns: `source`, `target`, `ambiguous` (the literal `true` or `false`). Optional columns: `reference`, `note`.
- The TSV is unquoted. No field contains a tab or a newline. The `note` field may hold several notes joined by `; `.
- **The bundled lexicons are the ones the maintainer has prepared:**

  | Lexicon | Entries | Ambiguous | Built from |
  |---|---|---|---|
  | abbreviation | 350 | 9 | the transcription standards' བསྐུངས་ཡིག sheet |
  | archaic | 163 | 9 | archaic word list + Monlam and `alternatives.sqlite` pairs |
  | variant-spelling | 2,393 | 130 | Monlam and `alternatives.sqlite` pairs |

  These files move into the package as package data, so they load from an installed package. They are used as they are; v1 does not edit their contents.
- **A trailing tsheg in a lexicon form is not significant.** The prepared files differ here: almost every abbreviation form ends in a tsheg (e.g. `ཐཾད་`), while archaic and variant-spelling forms never do (e.g. `ཀོར་ཙེ`). On load, a trailing tsheg is stripped from both `source` and `target`. The text's own tsheg after a match is left in place, so a replacement never adds or removes a tsheg.
- **`ambiguous: true` has three causes in the prepared data**, and all are handled the same way, as a suggestion:
  - the source form is also a valid word (it appears in the modern-word list or as a Monlam headword)
  - the source lists more than one possible target (the `note` holds the others as `also read as …`)
  - the direction of a variant-spelling pair was chosen arbitrarily (the `note` says `direction undecided`). These 24 entries stay suggestions until a Tibetan reader confirms their direction.
- Entries can be long: the longest variant-spelling source is 16 syllables, and most archaic and variant-spelling sources are multi-syllable. Matching must handle that efficiently.
- **The lexicons are generated by a maintainer build script** that reads the source lists in the repo's data folder. The script is a maintainer tool, not part of the package: its dependency (PyYAML) is a dev dependency, never a runtime one. It must write its output where the package's bundled lexicons now live.
- **Merging a user lexicon:** by default the user file extends the bundled one, and on a clash of `source` the user's entry wins. With the replace flag, the user file is used alone.
- Each lexicon entry is identified by its lexicon name and row. The change log uses this identifier to point at the entry used.

**Matching**
- Both the text and the lexicon source forms go through the same canonical Unicode form before comparison. That form covers decomposition (e.g. U+0F73 → U+0F71 U+0F72) and a canonical order of the characters inside a stack.
- Matching runs on the canonical form, but a position map keeps every offset tied back to the original text.
- The text is split into syllables at the tsheg. The non-breaking tsheg (U+0F0C) counts as a tsheg and matches U+0F0B. An entry matches only a run of whole syllables.
- The text is scanned left to right. At each position the longest entry that matches wins, including multi-syllable entries.
- The target form is inserted exactly as written in the lexicon.

**Passes**
- When several replacement types are enabled, each runs as a separate pass in the fixed order abbreviation → archaic → variant-spelling.
- Each pass matches against the output of the previous pass.
- A disabled type's pass is skipped, and the remaining passes keep their relative order.

**Change log**
- There is one record per replacement or suggestion. Each record holds:
  - a record id
  - start and end positions in the **original** text, as code-point offsets
  - the source form as it appears in the text
  - the target form
  - the replacement type
  - the lexicon entry used
  - the status, `applied` or `suggested`
  - the id of the earlier record it builds on, if any
- A record from a later pass that falls inside text produced by an earlier replacement is linked to that earlier record. Its positions are those of the earlier replacement's span in the original text.
- A later-pass match that only partly overlaps produced text, or covers several earlier replacements, is widened: its span becomes the union of its own original span and every earlier replacement it touches, and it links to the leftmost one. Two matches in one pass whose widened spans overlap both take the union of the two. So the spans of applied records are always nested or disjoint.
- A record's `source` is the form the pass matched, which for a linked record is text an earlier pass produced, not the original text at its span.
- Suggested records (from ambiguous entries) leave the text unchanged.
- **Round-trip guarantee:** undoing the applied records, last first, reproduces the original text exactly.

**Lexicon check**
- One public function takes one or more lexicon files and returns its findings, each marked as an error or a warning.
- **Errors:**
  - a duplicate `source`
  - a `target` that is also a `source` in the same lexicon
  - an entry whose `source` equals its `target`
  - a `source` or `target` that is empty, or is not valid Tibetan Unicode: it has a character outside the Tibetan block or an unassigned code point, or it starts with a combining mark
  - a missing required column, or an `ambiguous` value that isn't `true` or `false`
- **Warnings:** the same `source` appearing in more than one lexicon.
- Comparisons in the check use the same canonical form as matching, with any trailing tsheg stripped. That way, two encodings of the same form, or the same form with and without a final tsheg, count as a duplicate.
- Lexicons are validated on load as well: a lexicon used for normalization (bundled or user) that has any of these errors is rejected, so normalization never runs on a broken lexicon. A user lexicon is loaded and validated even when its type is disabled.
- **The prepared lexicons pass every error check today.** There is one expected warning: `གསུབ` is a source in both the abbreviation lexicon (→ གསུང་རབ) and the variant-spelling lexicon (→ སུབ). Because abbreviation runs first, the variant-spelling entry never sees it.
- The check is also exposed as a CLI subcommand. CI runs it on the bundled lexicons and fails on any error.

**CLI**
- `boortho normalize` takes:
  - an input file
  - an output file (`-o`); without it, the normalized text goes to stdout, byte for byte
  - `--types`, a comma-separated list of replacement types
  - `--changes`, a path for a JSONL change log with one record per line
  - per-type lexicon override paths
  - the replace flag
- The CLI is a thin layer over the public normalization function and the lexicon check. It holds no logic of its own.

## Testing Decisions

**What makes a good test**
- A test checks external behaviour only: what goes in through a seam and what comes out (the normalized text, the change-log records, the lexicon-check findings, the files the CLI writes).
- No test reaches into syllable splitting, canonicalization or the pass runner. Those can be rewritten freely as long as the seams behave the same.
- Tests write their own small lexicons into a temporary directory and pass them in with the replace flag, so they never depend on what the bundled lexicons contain.

**Seams under test (confirmed)**
1. **The public normalization function, the main seam.** It covers:
   - each replacement type on its own
   - multi-syllable entries and longest match first
   - matches limited to whole syllables
   - canonical Unicode matching (e.g. U+0F73 vs U+0F71 U+0F72), with change-log positions in the original text
   - ambiguous entries reported as suggestions and not applied
   - the fixed pass order, and chained passes producing linked records
   - type toggles
   - user lexicons that extend the bundled one (user wins on clash) or replace it
   - text outside replacements left byte-for-byte unchanged
2. **The lexicon check.** Each error case and the cross-lexicon warning gets its own test, plus a clean lexicon that passes.
3. **The CLI.** A few end-to-end tests call the CLI entry point with arguments and check the output text file, the JSONL change log, and the exit status of the check subcommand.

**The bundled lexicons**
- One test loads each bundled lexicon from the installed package and runs the lexicon check on it, expecting no errors. This is the same check CI runs, so a broken lexicon fails locally too.
- Normalization tests still use their own small lexicons. But the chained-pass and canonical-Unicode tests should use real entries taken from the prepared files, because the real data has these cases:
  - 7 abbreviation targets are also variant-spelling sources, and 4 archaic targets are also variant-spelling sources, so chained passes happen in practice.
  - 92 abbreviation sources change under canonical decomposition, so canonical matching matters for real input.

**Round-trip on every case**
- One shared test helper asserts that undoing the change log reproduces the original text.
- Every normalization test calls this helper, so round-tripping is checked on every case, not just in one test.

**Prior art**
- The repo has only the template's placeholder pytest test, which runs under the CI's `PYTHONPATH=src pytest` setup. These tests follow that layout (pytest, a top-level `tests/`) and replace the placeholder.

**Evaluation on a real text**
- This is not an automated test. A Tibetan reader checks a sample of changes, and precision is reported per replacement type. It needs a human, so it is tracked as a `ready-for-human` ticket.

## Out of Scope

- Fixing OCR or typing errors.
- Correcting grammar or particles (that belongs to Pydurma/BEC).
- Normalizing punctuation or whitespace.
- Changing any form that is not in a lexicon.
- Using context to resolve ambiguous entries (a possible future RFC).
- Editing the prepared lexicon entries. Corrections go through the maintainer's build script or a reviewed PR by someone who reads Tibetan, not through these tickets.
- Mapping the 2,692 archaic forms that have no target yet (listed by the build script for the maintainer to complete).
- Changes to Pydurma itself. BoOrtho only makes its lexicons loadable from the installed package.
- Setting a numeric precision target. That comes after the first evaluation.

## Further Notes

- **Decisions made in this spec, not in the RFC.** Change them here if they're wrong:
  - When the longest match is an ambiguous entry, it is suggested and no shorter entry is tried inside it.
  - Positions are code-point offsets into the original Python string.
  - "Valid Tibetan Unicode" for a lexicon form means: only assigned characters from the Tibetan block, not starting with a combining mark.
  - The non-breaking tsheg U+0F0C is a syllable separator, equivalent to U+0F0B.
  - The lexicon check is also a CLI subcommand, so CI and contributors run the same check.
- **Entries in the prepared lexicons that need a Tibetan reader's review.** None of these block the build, but they affect the evaluation:
  - **2 abbreviation entries look reversed**, because their target has fewer syllables than their source: `ཀི་ཀང་ → ཀྐིང་` and `རྒྱོ༹་རྒྱམོ་རྪོ་ → རྒྱ་མཚོ་`. The second may be three alternative abbreviations joined into one source. This comes from the བསྐུངས་ཡིག sheet, whose `USE` / `DO NOT USE` columns are not consistent.
  - **24 variant-spelling entries have an arbitrary direction.** Their note says `direction undecided`, and they are marked ambiguous, so they are only suggested until reviewed. Once a reviewer confirms an entry's direction, it can be set back to `ambiguous: false`. A further 28 pairs with no decided familiar spelling are kept out of the lexicon in a separate undecided list.
  - **73 archaic entries have a target that is itself on the archaic word list**, so the result may still be archaic.
- **Glossary update needed:** `GLOSSARY.md` defines an ambiguous entry only as one whose source is also a valid word. The prepared data also marks an entry ambiguous when its source has more than one possible target, or when the direction of a variant-spelling pair is undecided. The definition should cover all three.
- **The build script matches the data layout.** It reads its source lists from the data folder's `res` subfolder and writes the undecided and unmapped lists there. Only its lexicon output location still has to move, to wherever the package's bundled lexicons end up.
- **Open design questions, found in code review** (the implementation leaves both as they are until decided):
  - *Where a linked record sits.* For a record that builds on an earlier one, the change log gives the earlier replacement's span in the original text, but not where inside the earlier replacement's output the later match sits. Undoing linked records therefore needs a search, and can be ambiguous without the original text. Adding a field with that offset would make undo exact, at the cost of a new field in the record and in the JSONL.
  - *Suggestions overtaken by a later pass.* An early-pass suggestion can sit on text a later pass then rewrites, so the suggestion points at text that no longer exists in the output. The spec doesn't yet say whether to drop it, keep it, or block the later pass there.
- Related Pydurma issues: [WeBuddhist/BEC#470](https://github.com/WeBuddhist/BEC/issues/470) (archaic → modern) and [WeBuddhist/BEC#472](https://github.com/WeBuddhist/BEC/issues/472) (familiar alternative spelling).
- The issue tracker is local (`.scratch/`) for now, because the GitHub token can't write Issues. This spec and its tickets can move to GitHub Issues once that is fixed.
