# BoOrtho

BoOrtho normalizes the orthography of a single Tibetan text, rewriting archaic forms, abbreviations and variant spellings into the forms modern readers expect.

## Language

**Normalization**:
Rewriting a Tibetan text so each matched form is replaced by its target form, producing the normalized text and a change log.
_Avoid_: Cleaning, correction, standardization

**Replacement type**:
One of the three kinds of rewrite BoOrtho performs: `archaic`, `abbreviation` or `variant-spelling`. Each can be enabled or disabled independently.
_Avoid_: Rule, mode, category

**Archaic form**:
A spelling that older orthography used and that has a modern equivalent (for example forms replaced by the *brda gsar rnying* reforms).
_Avoid_: Old spelling, obsolete word

**Abbreviation**:
A contracted form (*bskungs yig*) that packs one or more syllables into fewer characters, such as ཐཾད for ཐམས་ཅད.
_Avoid_: Contraction, short form, ligature

**Variant spelling**:
One of several accepted spellings of the same word, where both are correct; the lexicon names the familiar one as the target.
_Avoid_: Alternative spelling, variant reading (that is Pydurma's term for a reading found in an edition)

**Lexicon**:
The curated list of entries for one replacement type. There is one lexicon per replacement type, so each can be loaded on its own.
_Avoid_: Dictionary, mapping, word list

**Entry**:
One row of a lexicon: a source form, its target form, and whether it is ambiguous.
_Avoid_: Rule, pair

**Source form** / **Target form**:
The form found in the text and the form it is replaced with.
_Avoid_: From/to, original/modern

**Ambiguous entry**:
An entry that is reported as a suggestion rather than replaced by default, because its source form is also a valid word in another sense, because its source form has more than one possible target, or because the direction of its variant-spelling pair is undecided.
_Avoid_: Unsafe entry, context-dependent rule

**Change log**:
The record of every replacement (and suggestion) made during a normalization: position, source form, target form, replacement type and entry.
_Avoid_: Diff, report, audit trail
