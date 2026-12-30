# 6. The metre chooses between two forms of a particle, as a suggestion

Date: 2026-12-30

## Decision

After a vowel the genitive, the agentive and འང have two correct forms, written
onto the syllable (པའི, པས, པའང) or separate (པ་ཡི, པ་ཡིས, པ་ཡང). In a line of verse
that is one syllable too short or too long, BoOrtho suggests the other form when
that gives the line its length (rules `PAR-MET-*`, group `metre`).

- The length comes from the two lines before and the two after. They must agree.
- Some syllables count as one or two: པའོ, པའམ, ལེའུ, and Sanskrit such as པདྨ. A
  line is only wrong when no way of counting gives it its length.
- A shorter line that comes back every few lines is a refrain, not a mistake.
- When two particles in the line could make up the difference, nothing is
  suggested.
- Nothing is ever applied.

`verse_lines` and `verse_length` are public, so that BoCritic can use the same
definition to choose between witnesses.

## Why

In BoCorpus the metre agrees with the written form 97.7% to 99.8% of the time,
depending on the particle ([corpus.md](../corpus.md)). In an earlier test on
texts held out of the language model's training, the metre was right for 96% to
98% of these particles and a KenLM model for 90% to 93%: both forms are good
Tibetan, and only the count tells them apart.

It stays a suggestion because a line can be short for another reason, such as a
lost word, and because a list in prose can look like verse.

## Left out

- ར and རུ: a separate རུ is so rare that a language model does as well.
- འམ: poets count པའམ as two syllables without writing it differently, so the
  metre says nothing about its spelling.
