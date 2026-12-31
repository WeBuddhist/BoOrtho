# BoOrtho

BoOrtho normalizes the orthography of a single Tibetan text, rewriting archaic forms, abbreviations and variant spellings into the forms modern readers expect.

## Language

**Normalization**:
Rewriting a Tibetan text so each matched form is replaced by its target form, producing the normalized text and a change log.
_Avoid_: Cleaning, correction, standardization

**Replacement type**:
One of the kinds of rewrite BoOrtho performs: `visarga`, `abbreviation`, `tsheg`, `parallel`, `old-tibetan`, `archaic`, `variant-spelling`, `look-alike`, `homophone`, `grammar` or `particle`. Each can be enabled or disabled independently.
_Avoid_: Mode, category

**Pass**:
One replacement type run over the whole text. Passes run in one fixed order, each on the text the pass before it wrote.
_Avoid_: Step, stage, phase

**Rule**:
The smallest thing that can change a text and be switched off: a lexicon entry, or a piece of code such as "after ད, write ཀྱི". Every rule belongs to one replacement type.
_Avoid_: Check, heuristic

**Rule id**:
The persistent name of a rule (`ABB-0090`, `PAR-GEN-KYI`). It is never given to another rule, even after the first is retired.
_Avoid_: Row, key, code

**Retired rule**:
A rule that no longer runs. It stays listed with the reason, so that its id can still be explained.
_Avoid_: Deleted, deprecated

**Old Tibetan spelling**:
A spelling that differs from the classical one by a regular habit of Old Tibetan writing (མྱི for མི, a merged དུསུ for དུས་སུ), so that a rule can undo it. An archaic form, by contrast, is a word that has to be listed.
_Avoid_: Archaic form

**Archaic form**:
A spelling that older orthography used and that has a modern equivalent (for example forms replaced by the *brda gsar rnying* reforms).
_Avoid_: Old spelling, obsolete word

**Abbreviation**:
A contracted form (*bskungs yig*) that packs one or more syllables into fewer characters, such as ཐཾད for ཐམས་ཅད.
_Avoid_: Contraction, short form, ligature

**Variant spelling**:
One of several accepted spellings of the same word, where both are correct; the lexicon names the familiar one as the target.
_Avoid_: Alternative spelling, variant reading (that is Pydurma's term for a reading found in an edition)

**Visarga**:
The sign ཿ, a letter of Sanskrit that belongs to its syllable (དུཿཁ).
_Avoid_: Using it for the terma shad

**Terma shad**:
The sign ༔ (*gter shad*), the shad of treasure texts. It ends a clause, and is often transcribed as ཿ.
_Avoid_: Visarga

**Homophone**:
Another spelling of the same sound, where only the context says which one is right (བརྟན and བསྟན). It has the _same sound_ when nothing in the pronunciation differs, and a _close sound_ when only tone, aspiration, nasalization or vowel length does.
_Avoid_: Variant spelling (there, both spellings are right)

**Margin**:
How much better the models find another spelling than the one in the text, as a log10. A homophone, look-alike or tsheg rule is only followed above its margin.
_Avoid_: Confidence, probability

**Lost tsheg** / **Extra tsheg**:
A tsheg missing between two syllables (ལསོགས for ལ་སོགས), or standing inside one (སོ་གས for སོགས). Both are common in OCR. A scribe may also have written them so.
_Avoid_: Merge, split (those are what happens to the syllables)

**Look-alike**:
A letter taken for another one when a text is typed or read: ང for ད. The result usually sounds different, which is what sets it apart from a homophone.
_Avoid_: Typo, confusion (that is the pair of letters, in the table)

**Parallel passage**:
The same syllables in another text, all but one. What stands in the place of that one is a _reading_.
_Avoid_: Quotation (the texts may both quote a third), witness (that is a whole text)

**Index of passages**:
What the parallel pass reads: the passages of a corpus that several texts have, made by `boortho index`. The corpus is always the caller's.
_Avoid_: Model, corpus

**Construction**:
The words around a verb that decide which of its forms is right: པར་བྱ takes the future, ནས the past.
_Avoid_: Frame, context (that is any neighbour)

**Metre**:
The number of syllables a line of verse should have, taken from the lines around it. A line runs from one shad to the next.
_Avoid_: Rhythm, scansion

**Lexicon**:
The curated list of entries for one replacement type. There is one lexicon per replacement type, so each can be loaded on its own.
_Avoid_: Dictionary, mapping, word list

**Entry**:
One row of a lexicon: a source form, its target form, and whether it is ambiguous. An entry is a rule.
_Avoid_: Pair

**Source form** / **Target form**:
The form found in the text and the form it is replaced with.
_Avoid_: From/to, original/modern

**Ambiguous entry**:
An entry that is reported as a suggestion rather than replaced by default, because its source form is also a valid word in another sense, because its source form has more than one possible target, because the corpus does not clearly prefer its target, or because the direction of its variant-spelling pair is undecided.
_Avoid_: Unsafe entry, context-dependent rule

**Word list**:
A list of words without targets that a rule consults, such as the ད་དྲག syllables.
_Avoid_: Lexicon

**Change log**:
The record of every replacement (and suggestion) made during a normalization: position, source form, target form, replacement type and rule.
_Avoid_: Diff, report, audit trail

**Segmentation**:
Finding where the words and sentences of a Tibetan text begin and end. Tibetan is written without spaces between words, so a segmenter is needed to locate the boundaries that later gating steps rely on.
_Avoid_: Tokenization, splitting, parsing

**Segmenter**:
A pluggable component that returns the word spans and sentence spans of a text. Any object with the two operations can be used, so a backend can be swapped in or faked in tests.
_Avoid_: Tokenizer, splitter, parser

**Span**:
A half-open `(start, end)` pair of character offsets into the original text, naming the stretch `text[start:end]`. The segmenter returns spans in text order.
_Avoid_: Range, slice, offset pair, token

**Backend**:
A concrete segmenter implementation, such as the python-botok backend. Backends are tried in priority order and the first that is importable is used.
_Avoid_: Engine, driver, provider, plugin
