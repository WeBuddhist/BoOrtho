# 07: Evaluate on one real text

**What to build:** a Tibetan reader runs BoOrtho on one real text and reports how often each replacement type is right. This gives the first precision numbers, from which a target is set.

See the spec, **Testing Decisions → Evaluation on a real text** and **Further Notes**.

**Blocked by:** 06 (`boortho normalize` command)

**Status:** ready-for-human

- [ ] One real text is chosen, for example from an older edition, OCR or a digitized woodblock print, with enough archaic forms, abbreviations and variant spellings to sample.
- [ ] The text is normalized with all three replacement types, writing the change log.
- [ ] A Tibetan reader checks a sample of applied changes per replacement type and marks each correct or wrong.
- [ ] Precision is reported per replacement type, along with the sample size.
- [ ] The report lists wrong entries to fix, including any of the items the spec flags for review: the two abbreviation entries that look reversed, the variant-spelling entries whose direction is undecided, and archaic entries whose target is still archaic.
- [ ] A precision target for the next round is proposed from these numbers.
