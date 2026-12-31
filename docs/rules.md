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
| 1 | `visarga` | Tell a visarga (ཿ) from a terma shad (༔) where one is written for the other. | First, because ཿ is part of its syllable and ༔ is not: until this is settled, no other pass can read the syllable before it. | no |
| 2 | `abbreviation` | Write abbreviations (bskungs yig) out in full. | Before the rest, because an abbreviation is not a syllable: nothing below can read it, and what it stands for may itself need another pass. | yes |
| 3 | `tsheg` | Find a tsheg that was lost, or put inside a syllable. | Before every pass that reads syllables, because a lost tsheg hides two of them; after abbreviations, which are short on purpose. | no |
| 4 | `parallel` | Find a syllable that other texts write otherwise in the same passage. | After tshegs, because it reads syllables; before the passes that change spellings, because the other texts still have the old ones. | no |
| 5 | `old-tibetan` | Write Old Tibetan spellings the classical way. | Before the word lists, because it separates merged syllables and settles the letters those lists are written in. | no |
| 6 | `archaic` | Replace archaic words by their modern form. | Before variant spellings, because a modernized word can still have a more familiar spelling. | yes |
| 7 | `variant-spelling` | Replace a variant spelling by the familiar one. | After the passes that can produce a variant spelling. | yes |
| 8 | `look-alike` | Find a letter that was taken for another one that looks like it. | After the word lists, for the same reason as homophones. Before homophones, which only know words that sound like what is written. | no |
| 9 | `homophone` | Correct a syllable that sounds right but is misspelt here. | After the word lists, because it judges a syllable by its neighbours, and reads them better once they have their usual spelling. | no |
| 10 | `grammar` | Find a verb or a particle that does not suit the words around it. | After the passes that correct spellings, because it only knows verbs that are spelt right; before particles, which agree with the verb before them. | no |
| 11 | `particle` | Give a particle the form the syllable before it calls for. | Last, because it depends on the final letter of the syllable before, which every other pass can change. | no |

## `visarga`

Tell a visarga (ཿ) from a terma shad (༔) where one is written for the other.

| Id | Rule | Example | Status | Source | Note |
| --- | --- | --- | --- | --- | --- |
| `VIS-TERMA` | ཿ that ends a clause after a Tibetan syllable is a terma shad | བསྐྱེདཿ → བསྐྱེད༔ | active |  | Not after a syllable of a mantra (ཧོཿ), nor in Sanskrit or in a word of the visarga word list. |
| `VIS-TERMA-INSIDE` | ཿ between a closed Tibetan syllable and a letter may be a terma shad | ལསཿའགོས → ལས༔འགོས | suggestion |  |  |
| `VIS-WORD` | ༔ inside a word of the visarga word list is a visarga | ཀ༔ཐོག → ཀཿཐོག | active |  |  |
| `VIS-SEED` | ༔ between two syllables of a mantra may be a visarga | ཨཱ༔ཧཱུྃ → ཨཱཿཧཱུྃ | suggestion |  |  |

## `abbreviation`

Write abbreviations (bskungs yig) out in full.

Lexicon: [`abbreviation.tsv`](../src/boortho/lexicons/abbreviation.tsv), 337 entries, 16 of them only suggestions. The file gives each entry's id, forms, source and notes, and how often BoCorpus writes the two forms (see [the corpus page](corpus.md)).

## `tsheg`

Find a tsheg that was lost, or put inside a syllable.

| Id | Rule | Example | Status | Source | Note |
| --- | --- | --- | --- | --- | --- |
| `TSH-LOST` | a tsheg is missing inside what is written as one syllable | ལསོགས → ལ་སོགས | suggestion |  | Decided by a model from the context. Applied when `from_ocr` is set. |
| `TSH-LOST-MAYBE` | a tsheg is missing inside what is written as one syllable | ལསོགས → ལ་སོགས | suggestion |  | Decided by a model from the context, with less certainty. |
| `TSH-EXTRA` | a tsheg stands inside a syllable | སོ་གས → སོགས | suggestion |  | Decided by a model from the context. Applied when `from_ocr` is set. |
| `TSH-EXTRA-MAYBE` | a tsheg stands inside a syllable | སོ་གས → སོགས | suggestion |  | Decided by a model from the context, with less certainty. |
| `TSH-MOVED` | a tsheg stands at the wrong place | གངན་ས → གང་ནས | suggestion |  | Decided by a model from the context. Applied when `from_ocr` is set. |
| `TSH-MOVED-MAYBE` | a tsheg stands at the wrong place | གངན་ས → གང་ནས | suggestion |  | Decided by a model from the context, with less certainty. |

## `parallel`

Find a syllable that other texts write otherwise in the same passage.

| Id | Rule | Example | Status | Source | Note |
| --- | --- | --- | --- | --- | --- |
| `PLL-PASSAGE` | other texts have the same passage with this syllable | མངུན → མདུན | suggestion |  | Decided by your own corpus: at least 2 texts, and 3 times more than have what is written here. |

## `old-tibetan`

Write Old Tibetan spellings the classical way.

| Id | Rule | Example | Status | Source | Note |
| --- | --- | --- | --- | --- | --- |
| `OLD-GIGU-VOCALIC` | reversed gigu after a lone ར or ལ, or a lone stack with one: ྀ → ི | རྀ → རི | suggestion |  | It may be the Sanskrit vowel r or l, as in ཀྲྀ་ཏ. Only in a text that has a ྀ which can only be an i. |
| `OLD-GIGU` | reversed gigu ྀ → ི | པའྀ → པའི | active | botok, normalize_old_tib | Not in a syllable with Sanskrit letters. |
| `OLD-MYA` | མྱ before ི or ེ → མ | མྱི → མི | active | botok, normalize_old_tib |  |
| `OLD-PYA` | པྱ at the start of a syllable → ཕྱ | པྱག → ཕྱག | active | botok, normalize_old_tib | དཔྱིད is classical and stays. |
| `OLD-ASP-PREFIX` | aspirated letter after མ or འ, unaspirated after ད, ག or བ | འཙལ → འཚལ | active | botok, normalize_old_tib |  |
| `OLD-ASP-SUPER` | unaspirated letter under ས, ར or ལ | སྠོན → སྟོན | active | botok, normalize_old_tib |  |
| `OLD-ASP-BARE` | unaspirated letter under ས or ར, in a syllable that is only that stack | སྠེ → སྟེ | suggestion |  | It may be Sanskrit, as in སྠ་བི་ར. |
| `OLD-DADRAG` | drop the second suffix ད after ན, ར or ལ | གྱུརད → གྱུར | active | classical spelling |  |
| `OLD-FINAL-A` | drop a final འ that nothing calls for | པའ → པ | active | classical spelling | དགའ and མཁའ need theirs and keep it. |
| `OLD-SPLIT-STE` | merged སྟེ: ས་ཏེ after a form that ends in ས, སྟེ after any other | དྲངསྟེ → དྲངས་ཏེ | active | botok, normalize_old_tib | The word list `final-sa` says which forms end in ས. |
| `OLD-SPLIT-TE` | merged ཏེ or ཏོ after ན, ར, ལ or ས | གཅལྟོ → གཅལ་ཏོ | active | botok, normalize_old_tib |  |
| `OLD-SPLIT-GI` | merged གི or གིས | སྟགི → སྟག་གི | active | botok, normalize_old_tib |  |
| `OLD-SPLIT-SU` | merged སུ | དུསུ → དུས་སུ | active | botok, normalize_old_tib |  |
| `OLD-SPLIT-O` | merged final particle | བཀུམོ → བཀུམ་མོ | active | botok, normalize_old_tib |  |

Lexicon: [`old_tibetan.tsv`](../src/boortho/lexicons/old_tibetan.tsv), 37 entries, 9 of them only suggestions. The file gives each entry's id, forms, source and notes, and how often BoCorpus writes the two forms (see [the corpus page](corpus.md)).

## `archaic`

Replace archaic words by their modern form.

Lexicon: [`archaic.tsv`](../src/boortho/lexicons/archaic.tsv), 275 entries, 73 of them only suggestions. The file gives each entry's id, forms, source and notes, and how often BoCorpus writes the two forms (see [the corpus page](corpus.md)).

Retired:

| Id | Rule | Why |
| --- | --- | --- |
| `ARC-0118` | ལོ་ཐོ → ལི་ཐོ | ལོ་ཐོ 'calendar' is a word of its own |
| `ARC-0010` | ག་དག → ག་ཐག | ག་དག is a word of its own |
| `ARC-0019` | གསག → གསེག | གསག "to accumulate" is a word of its own |
| `ARC-0110` | རྣ་རུ → ན་རོ | རྣ་རུ "horn" is a word of its own |

## `variant-spelling`

Replace a variant spelling by the familiar one.

Lexicon: [`variant_spelling.tsv`](../src/boortho/lexicons/variant_spelling.tsv), 1054 entries, 325 of them only suggestions. The file gives each entry's id, forms, source and notes, and how often BoCorpus writes the two forms (see [the corpus page](corpus.md)).

Retired:

| Id | Rule | Why |
| --- | --- | --- |
| `VAR-0880` | སོས་དལ → སོས་གདལ | backwards: སོས་གདལ is the archaic form (Monlam) and never occurs in BoCorpus; see ARC-0157 |

## `look-alike`

Find a letter that was taken for another one that looks like it.

| Id | Rule | Example | Status | Source | Note |
| --- | --- | --- | --- | --- | --- |
| `LOK-LETTER` | with a letter that is often confused with this one, it fits far better | མངུན → མདུན | suggestion |  | Decided by a model from the context. The margin is 2.5 (log10). |

## `homophone`

Correct a syllable that sounds right but is misspelt here.

| Id | Rule | Example | Status | Source | Note |
| --- | --- | --- | --- | --- | --- |
| `HOM-SAME` | another spelling of exactly the same sound fits far better here | བརྟན → བསྟན | active |  | Decided by a model from the context. The margin is 3.9 (log10). |
| `HOM-CLOSE` | a spelling that differs by tone, aspiration, nasalization or vowel length fits far better here | གང → ཁང | suggestion |  | Decided by a model from the context. The margin is 5 (log10). |

## `grammar`

Find a verb or a particle that does not suit the words around it.

| Id | Rule | Example | Status | Source | Note |
| --- | --- | --- | --- | --- | --- |
| `GRA-BYA` | པར་བྱ takes the future | བཟུང་བར་བྱ → གཟུང་བར་བྱ | suggestion |  |  |
| `GRA-GSOL` | a request with དུ་གསོལ takes the future | བརླབས་ཏུ་གསོལ → བརླབ་ཏུ་གསོལ | suggestion |  |  |
| `GRA-RUNG` | དུ་རུང, དུ་ཡོད and དུ་མེད, what can or cannot be done, take the future | སྤོང་དུ་མེད → སྤང་དུ་མེད | suggestion |  |  |
| `GRA-DKA` | པར་དཀའ takes the future | ཟློག་པར་དཀའ → བཟློག་པར་དཀའ | suggestion |  |  |
| `GRA-BYED` | པར་བྱེད takes the present | བསྟན་པར་བྱེད → སྟོན་པར་བྱེད | suggestion |  |  |
| `GRA-PAPO` | པ་པོ, the one who does it, takes the present | བསྒྲུབ་པ་པོ → སྒྲུབ་པ་པོ | suggestion |  |  |
| `GRA-MA-CIG` | a prohibition, མ with ཅིག, takes the present | མ་བལྟ་ཞིག → མ་ལྟ་ཞིག | suggestion |  | Grammars do not all agree: some give the imperative. |
| `GRA-CIG` | ཅིག at the end of an order takes the imperative | སྐྱོབ་ཅིག → སྐྱོབས་ཤིག | suggestion |  |  |
| `GRA-NAS` | ནས takes the past | བླང་ནས → བླངས་ནས | suggestion |  |  |
| `GRA-THAG` | མ་ཐག, as soon as, takes the past | འགག་མ་ཐག → འགགས་མ་ཐག | suggestion |  |  |
| `GRA-ZIN` | ཟིན, already, takes the past | བསྒོམ་ཟིན → བསྒོམས་ཟིན | suggestion |  |  |
| `GRA-MA` | མ before a verb that is not an order takes the past | མ་འཇིག་པའི → མ་ཞིག་པའི | suggestion |  |  |
| `GRA-SHOG` | a wish with པར་ཤོག does not take the past | གྲུབ་པར་ཤོག → འགྲུབ་པར་ཤོག | suggestion |  |  |
| `GRA-GYUR` | པར་འགྱུར does not take the past of a verb that has no agent | འགགས་པར་འགྱུར → འགག་པར་འགྱུར | suggestion |  | With an agent the past is right: བྱས་པར་འགྱུར, it will be as if it were done. |
| `GRA-LA-SOGS` | སོགས takes ལ | པ་ལས་སོགས → པ་ལ་སོགས | suggestion |  |  |
| `GRA-LA-BRTEN` | བརྟེན takes ལ | དེ་ལས་བརྟེན → དེ་ལ་བརྟེན | suggestion |  |  |
| `GRA-LAS-DAS` | འདས, to go beyond, takes ལས | མྱ་ངན་ལ་འདས → མྱ་ངན་ལས་འདས | suggestion |  |  |
| `GRA-BRLABS` | བརླབས takes the agentive | བྱིན་གྱི་བརླབས → བྱིན་གྱིས་བརླབས | suggestion |  |  |

## `particle`

Give a particle the form the syllable before it calls for.

| Id | Rule | Example | Status | Source | Note |
| --- | --- | --- | --- | --- | --- |
| `PAR-GEN-GI` | genitive: after ག ང, ཀྱི གྱི → གི | -ག་ཀྱི → -ག་གི | active | buda-base/BoSpell, tibetan-particles |  |
| `PAR-GEN-KYI` | genitive: after ས ད བ, གི གྱི → ཀྱི | -ས་གི → -ས་ཀྱི | active | buda-base/BoSpell, tibetan-particles |  |
| `PAR-GEN-GYI` | genitive: after ན མ ར ལ, ཀྱི གི → གྱི | -ན་ཀྱི → -ན་གྱི | active | buda-base/BoSpell, tibetan-particles |  |
| `PAR-GEN-ATTACHED` | genitive: after a vowel sign, ཀྱི གི གྱི → འི | -པི་ཀྱི → -པི་འི | suggestion | buda-base/BoSpell, tibetan-particles |  |
| `PAR-GEN-YI` | genitive: after a vowel sign, ཀྱི གི གྱི → ཡི | -པི་ཀྱི → -པི་ཡི | suggestion | buda-base/BoSpell, tibetan-particles |  |
| `PAR-AGT-GIS` | agentive: after ག ང, ཀྱིས གྱིས → གིས | -ག་ཀྱིས → -ག་གིས | active | buda-base/BoSpell, tibetan-particles |  |
| `PAR-AGT-KYIS` | agentive: after ས ད བ, གིས གྱིས → ཀྱིས | -ས་གིས → -ས་ཀྱིས | active | buda-base/BoSpell, tibetan-particles |  |
| `PAR-AGT-GYIS` | agentive: after ན མ ར ལ, ཀྱིས གིས → གྱིས | -ན་ཀྱིས → -ན་གྱིས | active | buda-base/BoSpell, tibetan-particles |  |
| `PAR-AGT-ATTACHED` | agentive: after a vowel sign, ཀྱིས གིས གྱིས → ས | -པི་ཀྱིས → -པི་ས | suggestion | buda-base/BoSpell, tibetan-particles |  |
| `PAR-AGT-YIS` | agentive: after a vowel sign, ཀྱིས གིས གྱིས → ཡིས | -པི་ཀྱིས → -པི་ཡིས | suggestion | buda-base/BoSpell, tibetan-particles |  |
| `PAR-QUO-CES` | quote: after ག ད, ཞེས → ཅེས | -ག་ཞེས → -ག་ཅེས | active | buda-base/BoSpell, tibetan-particles |  |
| `PAR-QUO-ZHES` | quote: after ང ན མ ར ས, ཅེས → ཞེས | -ང་ཅེས → -ང་ཞེས | active | buda-base/BoSpell, tibetan-particles |  |
| `PAR-QUO-CES-MAYBE` | quote: after བ, ཞེས → ཅེས | -བ་ཞེས → -བ་ཅེས | suggestion | buda-base/BoSpell, tibetan-particles |  |
| `PAR-INC-YANG` | inclusive: after ང མ, ཀྱང → ཡང | -ང་ཀྱང → -ང་ཡང | active | buda-base/BoSpell, tibetan-particles |  |
| `PAR-INC-KYANG` | inclusive: after ག, ཡང → ཀྱང | -ག་ཡང → -ག་ཀྱང | suggestion | buda-base/BoSpell, tibetan-particles |  |
| `PAR-GYANG-KYANG` | inclusive: after ག ད བ ས, གྱང → ཀྱང | -ག་གྱང → -ག་ཀྱང | active | buda-base/BoSpell, tibetan-particles |  |
| `PAR-GYANG-YANG` | inclusive: after ང ན མ ར ལ or a vowel sign, གྱང → ཡང | -ང་གྱང → -ང་ཡང | active | buda-base/BoSpell, tibetan-particles |  |
| `PAR-END-GO` | ending: after ག, ངོ དོ ནོ བོ མོ རོ ལོ སོ → གོ | -ག་ངོ → -ག་གོ | active | buda-base/BoSpell, tibetan-particles |  |
| `PAR-END-NGO` | ending: after ང, གོ དོ ནོ བོ མོ རོ ལོ སོ → ངོ | -ང་གོ → -ང་ངོ | active | buda-base/BoSpell, tibetan-particles |  |
| `PAR-END-DO` | ending: after ད, གོ ངོ ནོ བོ མོ རོ ལོ སོ → དོ | -ད་གོ → -ད་དོ | active | buda-base/BoSpell, tibetan-particles |  |
| `PAR-END-NO` | ending: after ན, གོ ངོ དོ བོ མོ རོ ལོ སོ → ནོ | -ན་གོ → -ན་ནོ | active | buda-base/BoSpell, tibetan-particles |  |
| `PAR-END-BO` | ending: after བ, གོ ངོ དོ ནོ མོ རོ ལོ སོ → བོ | -བ་གོ → -བ་བོ | active | buda-base/BoSpell, tibetan-particles |  |
| `PAR-END-MO` | ending: after མ, གོ ངོ དོ ནོ བོ རོ ལོ སོ → མོ | -མ་གོ → -མ་མོ | active | buda-base/BoSpell, tibetan-particles |  |
| `PAR-END-RO` | ending: after ར, གོ ངོ དོ ནོ བོ མོ ལོ སོ → རོ | -ར་གོ → -ར་རོ | active | buda-base/BoSpell, tibetan-particles |  |
| `PAR-END-LO` | ending: after ལ, གོ ངོ དོ ནོ བོ མོ རོ སོ → ལོ | -ལ་གོ → -ལ་ལོ | active | buda-base/BoSpell, tibetan-particles |  |
| `PAR-END-SO` | ending: after ས, གོ ངོ དོ ནོ བོ མོ རོ ལོ → སོ | -ས་གོ → -ས་སོ | active | buda-base/BoSpell, tibetan-particles |  |
| `PAR-QUE-NAM` | question: after ན, འམ → ནམ | -ན་འམ → -ན་ནམ | active | buda-base/BoSpell, tibetan-particles |  |
| `PAR-QUE-DAM` | question: after ད, ནམ འམ → དམ | -ད་ནམ → -ད་དམ | active | buda-base/BoSpell, tibetan-particles |  |
| `PAR-QUE-SAM` | question: after ས, ནམ འམ → སམ | -ས་ནམ → -ས་སམ | active | buda-base/BoSpell, tibetan-particles |  |
| `PAR-LAD-TU` | ladon: after ག བ, དུ → ཏུ | -ག་དུ → -ག་ཏུ | active | buda-base/BoSpell, tibetan-particles |  |
| `PAR-LAD-DU` | ladon: after ང ད ན ར ལ མ, ཏུ → དུ | -ང་ཏུ → -ང་དུ | active | buda-base/BoSpell, tibetan-particles |  |
| `PAR-LAD-SU` | ladon: after ས, ཏུ དུ → སུ | -ས་ཏུ → -ས་སུ | active | buda-base/BoSpell, tibetan-particles |  |
| `PAR-CON-TE` | connective: after ས ན ར ལ, དེ སྟེ → ཏེ | -ས་དེ → -ས་ཏེ | active | buda-base/BoSpell, tibetan-particles |  |
| `PAR-CON-STE` | connective: after ང ག བ མ, ཏེ དེ → སྟེ | -ང་ཏེ → -ང་སྟེ | active | buda-base/BoSpell, tibetan-particles |  |
| `PAR-CON-DE-MAYBE` | connective: after ད, ཏེ སྟེ → དེ | -ད་ཏེ → -ད་དེ | suggestion | buda-base/BoSpell, tibetan-particles |  |
| `PAR-CNV-SHING` | converb: after ས, ཅིང ཞིང → ཤིང | -ས་ཅིང → -ས་ཤིང | active | buda-base/BoSpell, tibetan-particles |  |
| `PAR-CNV-CING` | converb: after ད ག བ, ཞིང ཤིང → ཅིང | -ད་ཞིང → -ད་ཅིང | active | buda-base/BoSpell, tibetan-particles |  |
| `PAR-IND-CIG` | indefinite: after ད, ཞིག → ཅིག | -ད་ཞིག → -ད་ཅིག | active | buda-base/BoSpell, tibetan-particles |  |
| `PAR-IND-ZHIG` | indefinite: after མ, ཅིག → ཞིག | -མ་ཅིག → -མ་ཞིག | suggestion | buda-base/BoSpell, tibetan-particles |  |
| `PAR-MET-GEN-SEPARATE` | genitive: in a line of verse one syllable too short, -འི → -་ཡི | པའི → པ་ཡི | suggestion | docs/corpus.md |  |
| `PAR-MET-GEN-ATTACHED` | genitive: in a line of verse one syllable too long, -་ཡི → -འི | པ་ཡི → པའི | suggestion | docs/corpus.md |  |
| `PAR-MET-AGT-SEPARATE` | agentive: in a line of verse one syllable too short, -ས → -་ཡིས | པས → པ་ཡིས | suggestion | docs/corpus.md |  |
| `PAR-MET-AGT-ATTACHED` | agentive: in a line of verse one syllable too long, -་ཡིས → -ས | པ་ཡིས → པས | suggestion | docs/corpus.md |  |
| `PAR-MET-INC-SEPARATE` | inclusive: in a line of verse one syllable too short, -འང → -་ཡང | པའང → པ་ཡང | suggestion | docs/corpus.md |  |
| `PAR-MET-INC-ATTACHED` | inclusive: in a line of verse one syllable too long, -་ཡང → -འང | པ་ཡང → པའང | suggestion | docs/corpus.md |  |
