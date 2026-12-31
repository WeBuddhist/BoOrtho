# What a large corpus says about the rules

On 2026-12-28 every rule, including the passes that are off by default, was run
over [BoCorpus](https://huggingface.co/datasets/openpecha/BoCorpus): 1,039 texts,
603 million characters, among them the Derge Kangyur and Tengyur, the Bon
Kangyur and the Rinchen Terdzod. Rules were then corrected and the run repeated.

## How a rule is judged

The corpus has no corrected version, so it cannot say that a change is right. It
can say what scribes and editors usually write:

- **For a lexicon entry**: how often each form occurs. The `corpus` column of the
  lexicons has it as `source:target`.
- **For each change**: how often the old and the new form occur between the same
  two neighbours. The change is *supported* if the new form is more frequent
  there, *contradicted* if the old one is (and occurs more than once), and
  otherwise the corpus says nothing.

A contradicted change is not always wrong. The Derge Kangyur really writes མྱེད
and the Bon Kangyur ནམ་ཀ, thousands of times, and undoing that is the purpose of
the rule. And when two rules act together (གཏན་ཚིག་གི → གཏན་ཚིགས་ཀྱི), each looks
contradicted on its own.

## Before and after

| | Before | After |
|---|---|---|
| changes applied | 264,165 | 226,227 |
| the same without `OLD-MYA` (མྱི → མི) | 111,060 | 73,997 |
| of these, supported | 36,008 | 37,501 |
| of these, contradicted | 35,627 | 15,208 |
| changes only suggested | 54,743 | 70,004 |

The rules were corrected on the corpus they are measured on, so the second
column is what they do on these texts, not a forecast for others.

## The genitive after a vowel: འི or ཡི

| after ི ེ ོ ུ | འི | ཡི |
|---|---|---|
| prose | 1,268,512 (94%) | 76,125 (6%) |
| verse | 208,679 (71%) | 87,302 (29%) |

ཡི is a form of verse, used where the line needs the syllable. A separate ཀྱི,
གྱི or གི after a vowel is rare (5,767, with the agentive), and mostly not a
genitive: ཡོ་གི is Sanskrit, འགྲོ་གི་རེད is the spoken language. The rule that
wrote ཡི was contradicted 2,167 times and supported 93 times. It now only
suggests, འི in general and ཡི in a line of verse that would come out one
syllable short. The agentive (ས, ཡིས) works the same way.

## The metre

Measured on 2026-12-30 on BoCorpus without the Pagen Project: 1,038 texts, 154
million syllables. In 2.48 million lines the lines around call for one length, and
97.0% of these can be read with it.

Where a line has its length with one form of a particle and not with the other,
this is how often the form in the text is the one that fits:

| | written onto the syllable | separate |
|---|---|---|
| genitive, འི / ཡི | 570,389 of 575,407 (99.1%) | 115,624 of 116,119 (99.6%) |
| agentive, ས / ཡིས | 127,901 of 128,221 (99.8%) | 50,657 of 50,798 (99.7%) |
| འང / ཡང | 10,242 of 10,484 (97.7%) | 34,579 of 34,734 (99.6%) |

The agentive was only counted in པས and བས, where the ས is sure to be one.

- The rules make 5,142 suggestions, about one in 30,000 syllables. Of these, 4,021
  are འི → ཡི.
- To test them, 18,207 right forms were swapped for the other one. The rules
  suggested the right form again for 88.0%, said nothing for 12.0% and suggested
  something wrong 3 times.
- Final པའོ is counted as one syllable in 17,082 lines and as two in 13,658, final
  པའམ as one in 537 and as two in 1,386. That is why both counts are allowed.
  ལེའུ, ཁྱེའུ and the like were added after this measurement, on the same grounds.

## The unwritten second suffix

Counted on 2026-12-31. A syllable with an unwritten ད (ད་དྲག) takes ཏོ, པ, ཅིང, ཀྱང
where its written letter would call for རོ, བ, ཞིང, ཡང. The corpus shows which ones do:

| after | ཏོ | པ | ཅིང | ཀྱང | ཏུ |
|---|---|---|---|---|---|
| གྱུར | 98% | 98% | 94% | 96% | 3% |
| བསྩལ | 98% | 62% | 57% | 60% | 1% |
| ཟིན | 95% | (100%) | 91% | 96% | 1% |
| བསྟན | 93% | (100%) | 81% | 78% | 1% |
| རོལ | 3% | 94% | 34% | 10% | 82% |
| འགྱུར | 0% | 1% | 0% | 11% | 0% |

After ན, པ is the rule and says nothing.

A syllable is in the `da-drag` list if it takes ཏོ more than half of the time, and
also ཅིང or ཀྱང (after ན) or པ (after ར and ལ), each seen 20 times or more. རོལ is there
because of ཏུ: the rule wrote ཕྱི་རོལ་དུ for ཕྱི་རོལ་ཏུ, with others like it some 10,000
times (ཕ་རོལ་ཏུ was already a fixed expression), against 82% of the corpus.
འགྱུར is not, although some dictionaries give it a ད: the corpus treats it as a plain ར.

The rules leave both forms alone after these syllables, so a few hundred changes
of a rare form (འཛིན་ཀྱི, བསྟན་ཏུ) are no longer made.

## What fired too much

| Rule | What it hit | Now |
|---|---|---|
| `PAR-QUE-NAM` | འཛིན་ཏམ, where ཏམ is the trace of a ད་དྲག | ཏམ is left alone |
| `PAR-LAD-SU`, `-TU` | དུ "how many": ཆོས་དུ་དང་ལྡན, གཅིག་དུ་བྲལ | skipped before such words |
| `PAR-CNV-CING` | ཤིང "tree": སྐྱེད་ཤིང་ལྕང་མ | the same |
| `PAR-IND-CIG`, `-ZHIG` | ཅིག "one", ཞིག "destroyed", the imperative ཤིག | the same; after མ only suggested |
| `PAR-INC-KYANG` | ཡང "again": སྙིང་ཏིག་ཡང་ཟབ | only suggested |
| all particle rules | half a word at the end of a page: དུ་༄༅། །མ | skipped |
| `OLD-GIGU`, `-VOCALIC`, `-PYA`, `-ASP-*`, `-SPLIT-TE` | mantras and Sanskrit grammar | not next to a Sanskrit syllable |
| `OLD-0030` ཆེན་ཕོ | ཆེན་ཕོ་བྲང, ཆེན་ཕོ་མོ | an entry never cuts a fixed expression in two |

About a quarter of the variant-spelling entries turned a common spelling into one
that is no more common. They are now suggestions: see
[ADR 4](adr/0004-the-corpus-decides-what-is-applied.md).

## Entries from the Monlam dictionary

The Monlam dictionary marks archaic words (བརྡ་རྙིང). Its glosses are of two
kinds: another spelling of the same word (ཐེ་ཙོམ, ཐེ་ཚོམ) or a synonym. Only the
first kind became entries, `ARC-0157` and after. Frequent words were left out,
such as ཅུ, which is glossed ཆུ but is nearly always part of a number.

It also showed that `VAR-0880` was backwards: སོས་གདལ is the archaic form of
སོས་དལ.

## Still open

- `PAR-CNV-CING` and `PAR-LAD-SU` are still contradicted often.
- The merged-syllable rules (`OLD-SPLIT-*`) mostly fire on the Pagen manuscripts,
  too few to judge them by.
- There is no Old Tibetan text here with a normalized version to compare with.
