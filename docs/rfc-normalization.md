### Summary
Add **normalization** to BoOrtho: rewrite a Tibetan text so that

1. **archaic forms** become their modern equivalent,
2. **abbreviations** (*bskungs yig*) become their full form, and
3. **variant spellings** become the familiar spelling,

and return the normalized text together with a **change log** of every replacement.

Terms in **bold** are defined in the repo's `GLOSSARY.md` (added alongside this RFC).

### Motivation
Texts from older editions, OCR and digitized woodblock prints mix archaic orthography, abbreviations and several spellings of the same word. This makes them hard for modern readers, and it adds noise for search, segmentation, alignment and machine translation. Today each project fixes these by hand or with its own one-off lists.

### Relation to Pydurma (BEC)
[WeBuddhist/BEC#470](https://github.com/WeBuddhist/BEC/issues/470) (archaic → modern) and [WeBuddhist/BEC#472](https://github.com/WeBuddhist/BEC/issues/472) (familiar alternative spelling) add resolvers that **choose among readings attested in the collated editions** and abstain otherwise.

BoOrtho is different: it is a **standalone normalizer that works on a single text**, with or without other editions, and it rewrites a form even when no edition has the target. The lexicons live in BoOrtho, so Pydurma's resolvers can load the same lists instead of keeping their own.

### Proposal

#### Replacement types and lexicons
There are three **replacement types**, `abbreviation`, `archaic` and `variant-spelling`. Each has **its own lexicon**, so a user who needs only one type loads only that list.

| Lexicon file | Source form → target form |
|---|---|
| `abbreviation.tsv` | abbreviation → full form (e.g. ཐཾད → ཐམས་ཅད) |
| `archaic.tsv` | archaic form → modern form |
| `variant_spelling.tsv` | variant spelling → familiar spelling (the familiar spelling is decided in the list) |

Every lexicon has the same columns:

| Column | Required | Meaning |
|---|---|---|
| `source` | yes | Form found in the text |
| `target` | yes | Form it is replaced with |
| `ambiguous` | yes | `true` if `source` is also a valid word in another sense |
| `reference` | no | Where the entry comes from |
| `note` | no | Free-text comment |

- The package ships default lexicons. A user can pass their own file for any type. By default it **extends** the bundled one (the user's entry wins on a clash); a flag **replaces** it entirely.
- **Ambiguous entries** are not replaced by default. They are reported in the change log as suggestions.

#### Matching
- The text is split into syllables at the tsheg, and lexicon entries are matched **longest first**, including multi-syllable spans. Abbreviations often pack several syllables into one, so this matters. There is no botok dependency in v1.
- Both the text and the lexicons are compared in a **canonical Unicode form** (for example U+0F73 vs U+0F71 U+0F72, and the order of characters in a stack). Change-log positions point into the **original** text, and everything outside a replacement is left byte-for-byte unchanged.

#### Pass order
When several types are enabled, they run as **sequential passes in a fixed order: abbreviation → archaic → variant-spelling**. Each pass works on the previous pass's output. Expanding an abbreviation can produce an archaic form, and modernizing can produce a less familiar spelling. A replacement that builds on an earlier one appears in the change log as linked entries.

#### Output: text plus change log
Normalization never rewrites silently. Every replacement or suggestion produces a change-log record: start/end position, source form, target form, replacement type, the lexicon entry used, and whether it was applied or only suggested. Applying the change log in reverse must give back the original text exactly.

#### API and CLI
```python
from boortho import normalize

result = normalize(
    text,
    types=("abbreviation", "archaic", "variant-spelling"),  # each toggleable; all on by default
    lexicons=None,  # optional per-type override paths
)
result.text     # normalized text
result.changes  # change log
```

```bash
boortho normalize in.txt -o out.txt --types archaic,abbreviation --changes changes.jsonl
```

The template package `project_name` is renamed to `boortho`.

#### Lexicon checks (CI)
CI fails a lexicon that has:
- a duplicate `source`
- a `target` that is also a `source` in the same lexicon (a chain or loop)
- an entry whose `source` equals its `target`
- text that is not valid Tibetan Unicode

Clashes **between** lexicons are only warnings, because the fixed pass order settles them.

### Non-goals
- Fixing OCR or typing errors
- Correcting grammar or particles (that belongs to Pydurma/BEC)
- Normalizing punctuation or whitespace
- Changing any form that is not in a lexicon
- Using context to resolve ambiguous entries (possible future RFC)

### Requirements
- Seed reference lists for each lexicon. The maintainer will add them later.
- Review of new entries in a PR by someone who reads Tibetan.

### Acceptance criteria
- [ ] Lexicon TSV format defined for all three types, with the CI check in place
- [ ] Package renamed to `boortho`, with `normalize()` and the `boortho normalize` CLI
- [ ] Each replacement type unit-tested, including multi-syllable entries, ambiguous entries and chained passes
- [ ] Round-trip test: applying the change log in reverse reproduces the original text
- [ ] Evaluated on one real text: a Tibetan reader checks a sample of changes, and precision is reported per replacement type (a numeric target will be set after this first evaluation)
