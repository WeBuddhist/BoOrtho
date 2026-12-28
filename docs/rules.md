# Rules

<!-- Written by scripts/build_rule_docs.py. Do not edit. -->

Every change BoOrtho makes or suggests comes from one rule, and every rule has
a persistent id. `record.rule_id` in the change log gives the id;
`boortho explain ID` or this page says what it means.

- An id always means the same rule. It stays when the rule's target is
  corrected, and it is never given to another rule.
- A removed rule is listed as retired, with the reason.
- `ABB-0001` is an entry of a lexicon. `PAR-GEN-KYI` is any other rule.
- A rule is either **active** (applied) or a **suggestion** (reported in the
  change log, the text left as it is).
- Any rule can be switched off: `normalize(text, disable=["PAR-GEN-KYI"])`.

## The passes, in the order they run

|  | Pass | What it does | Why it runs there | By default |
| --- | --- | --- | --- | --- |
| 1 | `abbreviation` | Write abbreviations (bskungs yig) out in full. | First, because an abbreviation is not a syllable: nothing below can read it, and what it stands for may itself need another pass. | yes |
| 2 | `old-tibetan` | Write Old Tibetan spellings the classical way. | Before the word lists, because it separates merged syllables and settles the letters those lists are written in. | no |
| 3 | `archaic` | Replace archaic words by their modern form. | Before variant spellings, because a modernized word can still have a more familiar spelling. | yes |
| 4 | `variant-spelling` | Replace a variant spelling by the familiar one. | After the passes that can produce a variant spelling. | yes |
| 5 | `particle` | Give a particle the form the syllable before it calls for. | Last, because it depends on the final letter of the syllable before, which every other pass can change. | no |

## `abbreviation`

Write abbreviations (bskungs yig) out in full.

Lexicon: [`abbreviation.tsv`](../src/boortho/lexicons/abbreviation.tsv), 337 entries, 7 of them only suggestions. The file gives each entry's id, forms, source and notes.

## `old-tibetan`

Write Old Tibetan spellings the classical way.

Lexicon: [`old_tibetan.tsv`](../src/boortho/lexicons/old_tibetan.tsv), 0 entries, 0 of them only suggestions. The file gives each entry's id, forms, source and notes.

## `archaic`

Replace archaic words by their modern form.

Lexicon: [`archaic.tsv`](../src/boortho/lexicons/archaic.tsv), 156 entries, 9 of them only suggestions. The file gives each entry's id, forms, source and notes.

## `variant-spelling`

Replace a variant spelling by the familiar one.

Lexicon: [`variant_spelling.tsv`](../src/boortho/lexicons/variant_spelling.tsv), 1055 entries, 64 of them only suggestions. The file gives each entry's id, forms, source and notes.

## `particle`

Give a particle the form the syllable before it calls for.

| Id | Rule | Example | Status | Source | Note |
| --- | --- | --- | --- | --- | --- |
| `PAR-GEN-GI` | genitive: after ག ང, ཀྱི གྱི → གི | -ག་ཀྱི → -ག་གི | active | buda-base/BoSpell, tibetan-particles |  |
| `PAR-GEN-KYI` | genitive: after ས ད བ, གི གྱི → ཀྱི | -ས་གི → -ས་ཀྱི | active | buda-base/BoSpell, tibetan-particles |  |
| `PAR-GEN-GYI` | genitive: after ན མ ར ལ, ཀྱི གི → གྱི | -ན་ཀྱི → -ན་གྱི | active | buda-base/BoSpell, tibetan-particles |  |
| `PAR-AGT-GIS` | agentive: after ག ང, ཀྱིས གྱིས → གིས | -ག་ཀྱིས → -ག་གིས | active | buda-base/BoSpell, tibetan-particles |  |
| `PAR-AGT-KYIS` | agentive: after ས ད བ, གིས གྱིས → ཀྱིས | -ས་གིས → -ས་ཀྱིས | active | buda-base/BoSpell, tibetan-particles |  |
| `PAR-AGT-GYIS` | agentive: after ན མ ར ལ, ཀྱིས གིས → གྱིས | -ན་ཀྱིས → -ན་གྱིས | active | buda-base/BoSpell, tibetan-particles |  |
| `PAR-QUO-CES` | quote: after ག ད, ཞེས → ཅེས | -ག་ཞེས → -ག་ཅེས | active | buda-base/BoSpell, tibetan-particles |  |
| `PAR-QUO-ZHES` | quote: after ང ན མ ར ས, ཅེས → ཞེས | -ང་ཅེས → -ང་ཞེས | active | buda-base/BoSpell, tibetan-particles |  |
| `PAR-INC-KYANG` | inclusive: after ག, ཡང → ཀྱང | -ག་ཡང → -ག་ཀྱང | active | buda-base/BoSpell, tibetan-particles |  |
| `PAR-INC-YANG` | inclusive: after ང མ, ཀྱང → ཡང | -ང་ཀྱང → -ང་ཡང | active | buda-base/BoSpell, tibetan-particles |  |
| `PAR-END-GO` | ending: after ག, ངོ དོ ནོ བོ མོ རོ ལོ སོ → གོ | -ག་ངོ → -ག་གོ | active | buda-base/BoSpell, tibetan-particles |  |
| `PAR-END-NGO` | ending: after ང, གོ དོ ནོ བོ མོ རོ ལོ སོ → ངོ | -ང་གོ → -ང་ངོ | active | buda-base/BoSpell, tibetan-particles |  |
| `PAR-END-DO` | ending: after ད, གོ ངོ ནོ བོ མོ རོ ལོ སོ → དོ | -ད་གོ → -ད་དོ | active | buda-base/BoSpell, tibetan-particles |  |
| `PAR-END-NO` | ending: after ན, གོ ངོ དོ བོ མོ རོ ལོ སོ → ནོ | -ན་གོ → -ན་ནོ | active | buda-base/BoSpell, tibetan-particles |  |
| `PAR-END-BO` | ending: after བ, གོ ངོ དོ ནོ མོ རོ ལོ སོ → བོ | -བ་གོ → -བ་བོ | active | buda-base/BoSpell, tibetan-particles |  |
| `PAR-END-MO` | ending: after མ, གོ ངོ དོ ནོ བོ རོ ལོ སོ → མོ | -མ་གོ → -མ་མོ | active | buda-base/BoSpell, tibetan-particles |  |
| `PAR-END-RO` | ending: after ར, གོ ངོ དོ ནོ བོ མོ ལོ སོ → རོ | -ར་གོ → -ར་རོ | active | buda-base/BoSpell, tibetan-particles |  |
| `PAR-END-LO` | ending: after ལ, གོ ངོ དོ ནོ བོ མོ རོ སོ → ལོ | -ལ་གོ → -ལ་ལོ | active | buda-base/BoSpell, tibetan-particles |  |
| `PAR-END-SO` | ending: after ས, གོ ངོ དོ ནོ བོ མོ རོ ལོ → སོ | -ས་གོ → -ས་སོ | active | buda-base/BoSpell, tibetan-particles |  |
| `PAR-QUE-NAM` | question: after ན, གམ ཏམ འམ → ནམ | -ན་གམ → -ན་ནམ | active | buda-base/BoSpell, tibetan-particles |  |
| `PAR-QUE-DAM` | question: after ད, གམ ཏམ ནམ འམ → དམ | -ད་གམ → -ད་དམ | active | buda-base/BoSpell, tibetan-particles |  |
| `PAR-QUE-SAM` | question: after ས, གམ ཏམ ནམ འམ → སམ | -ས་གམ → -ས་སམ | active | buda-base/BoSpell, tibetan-particles |  |
| `PAR-LAD-TU` | ladon: after ག བ, དུ → ཏུ | -ག་དུ → -ག་ཏུ | active | buda-base/BoSpell, tibetan-particles |  |
| `PAR-LAD-DU` | ladon: after ང ད ན ར ལ མ, ཏུ → དུ | -ང་ཏུ → -ང་དུ | active | buda-base/BoSpell, tibetan-particles |  |
| `PAR-LAD-SU` | ladon: after ས, ཏུ དུ → སུ | -ས་ཏུ → -ས་སུ | active | buda-base/BoSpell, tibetan-particles |  |
| `PAR-CON-TE` | connective: after ས ན ར ལ, དེ སྟེ → ཏེ | -ས་དེ → -ས་ཏེ | active | buda-base/BoSpell, tibetan-particles |  |
| `PAR-CON-STE` | connective: after ང ག བ, ཏེ དེ → སྟེ | -ང་ཏེ → -ང་སྟེ | active | buda-base/BoSpell, tibetan-particles |  |
| `PAR-CNV-SHING` | converb: after ས, ཅིང ཞིང → ཤིང | -ས་ཅིང → -ས་ཤིང | active | buda-base/BoSpell, tibetan-particles |  |
| `PAR-CNV-CING` | converb: after ད ག བ, ཞིང ཤིང → ཅིང | -ད་ཞིང → -ད་ཅིང | active | buda-base/BoSpell, tibetan-particles |  |
| `PAR-IND-CIG` | indefinite: after ད, ཞིག ཤིག → ཅིག | -ད་ཞིག → -ད་ཅིག | active | buda-base/BoSpell, tibetan-particles |  |
| `PAR-IND-ZHIG` | indefinite: after མ, ཅིག ཤིག → ཞིག | -མ་ཅིག → -མ་ཞིག | active | buda-base/BoSpell, tibetan-particles |  |
