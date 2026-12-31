# 11. A verb has the form its construction takes

Date: 2026-12-31

## Decision

An optional pass, `grammar`, suggests another form of a verb when the words around it
do not take the one that is written. It knows 14 constructions, and 4 where a
particle is wrong. It never changes the text by itself, and it is off by default.

A form is only suggested when three things agree:

- **the construction** takes other tenses: པར་བྱ the future, ནས the past;
- **the dictionaries** do not give the written form for such a tense, and give another
  form of the same verb, at most two letters away. They are the nine that Nathan
  Hill's *verbinator* compares (CC0);
- **a corpus** has that other form in this construction at least 20 times, and 5 times
  more often than the written one.

This is settled beforehand, in `data/verb_forms.tsv`. `scripts/build_verb_forms.py`
makes it from the lexicon and any corpus. The published one comes from
[BoCorpus](https://huggingface.co/datasets/openpecha/BoCorpus).

## Why

Many forms of a verb sound alike (འགྲུབ, གྲུབ), so they are often mistaken for one
another, and both are words. The models mostly do not see it.

Grammars state the rules, but not all of them hold in the texts, and dictionaries
disagree on many verbs. So each rule was first measured on 119 verbs whose forms each
have a single tense. Any verb form is a present 40% of the time there, a past 29%, a
future 24% and an imperative 7%. After it comes པར་བྱ or བར་བྱ: then it is a future 75% or
98% of the time. Before མ་ཐག it is a past 92% of the time, before པ་པོ a present 83%.

## How well it does

The table was made from half of the texts of BoCorpus and tried on the other half.
"Departs" is how often the text does not have what the rule asks for, among the places
where it has an opinion.

| Rule | Departs | Places it objects to |
|---|---|---|
| GRA-NAS | 3.7% | 5,830 |
| GRA-BYA | 3.4% | 4,758 |
| GRA-BYED | 4.0% | 2,668 |
| GRA-RUNG | 2.8% | 827 |
| GRA-GYUR | 1.8% | 644 |
| GRA-LA-SOGS | 0.3% | 375 |
| GRA-MA | 1.2% | 225 |
| GRA-CIG | 1.1% | 213 |
| GRA-BRLABS | 0.9% | 154 |
| GRA-ZIN | 1.9% | 120 |
| GRA-PAPO | 0.9% | 107 |
| GRA-LA-BRTEN | 0.8% | 75 |
| GRA-SHOG | 5.3% | 67 |
| GRA-THAG | 1.9% | 62 |
| GRA-DKA | 3.0% | 45 |
| GRA-GSOL | 0.6% | 44 |
| GRA-MA-CIG | 1.6% | 29 |
| GRA-LAS-DAS | 0.1% | 19 |

This says that the texts follow the rules, not that every place that departs from one
is a mistake. Nobody has counted that.

On the validation and test splits of
[tibetan-spelling-correction-dataset](https://huggingface.co/datasets/BDRC/tibetan-spelling-correction-dataset)
it makes 70 suggestions. The reviewer made exactly that change in 5, another one in 7,
and none in 58. Some of the 58 are clear departures from the rule, such as བླང་ནས for
བླངས་ནས: the reviewers seldom corrected a tense.

In a book of prayers of 240,000 characters it makes 9 suggestions. Two of them are
corrections that its proofreaders had made. They had corrected 63 verbs in all, most
of them in no construction that decides the tense.

## Consequences

- It finds little, and costs nothing: a lookup in a table.
- It runs before the particle pass, because པར or བར depends on the verb. It gives the
  particle its new form in the same suggestion: བཅིངས་པར་བྱ → བཅིང་བར་བྱ.
- An author who always writes འབུལ་བར་བགྱི gets the same suggestion each time.

## Left out

- **པར་འགྱུར after the past of a verb with an agent.** བྱས་པར་འགྱུར is right in the sūtras: it
  will be as if it were done.
- **མི before a past.** མི is also "person", and མི་གཡེངས is common.
- **མཁན, པར་གྱུར, and བྱ or བྱེད right after the verb.** Too many good exceptions: in
  ལུང་བསྟན་བྱེད the first two syllables are a noun.
- **Particles that the next word usually goes with**, found by counting. Most of them
  are only frequent phrases, and what departs from them is right.
