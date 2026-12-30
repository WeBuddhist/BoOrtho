"""Spans of text the particle fixer must leave alone.

Two kinds, both deliberately conservative (when unsure, a span is not protected):

  mantra  a clause between shads that is Sanskrit transliteration: it has at least two
          syllables with a mark only Sanskrit uses (see SANSKRIT_MARKS), or it opens with
          ཨོཾ. The whole clause is protected.
  quote   text between a matching pair of quotation marks: “…”, ‘…’, «…», 「…」, 『…』, "…", ༺…༻.

Quotation in running Tibetan is mostly marked with ཞེས / ཅེས after the quoted words, with no
bracket at all. That form is not detected here, so it is not protected.

This module only reports spans. The neural model still corrects these blocks; only the
particle rule is kept out of them.
"""
import re
from collections import namedtuple

Span = namedtuple("Span", "start end kind")

# Marks used in Sanskrit transliteration but not in ordinary Tibetan words: ཱ ཱི ཱུ and the
# vocalic vowels, the candrabindu family ྀ ཱྀ ྂ ྃ ྄, and the letters ཎ ཛྷ ཀྵ with ྵ ྐྵ ྫྷ.
SANSKRIT_MARKS = frozenset(
    "ཱཱཱིུྲྀཷླྀཹ"   # long and vocalic vowel signs
    "྄ཱྀྀྂྃ"                # reversed i, ཱྀ, ྂ, ྃ, halanta
    "ཎཛཀྵ"                             # ཎ ཛྷ ཀྵ
    "ྫྵྐྵ"                             # ྫྷ ྵ ྐྵ
)
OPENS_WITH_OM = re.compile(r"\s*ཨོ[ཾྃ]")
CLAUSE = re.compile(r"[^།]+")
QUOTES = re.compile("|".join([
    "“[^”]*”", "‘[^’]*’", "«[^»]*»", "「[^」]*」", "『[^』]*』", '"[^"]*"', "༺[^༻]*༻",
]))


def _marked_syllables(clause):
    return sum(1 for syl in clause.split("་") if any(c in SANSKRIT_MARKS for c in syl))


def _merge(spans):
    out: list[Span] = []
    for s in sorted(spans, key=lambda s: (s.start, s.end)):
        if out and s.start <= out[-1].end:
            last = out[-1]
            kind = last.kind if last.kind == s.kind else "mantra+quote"
            out[-1] = Span(last.start, max(last.end, s.end), kind)
        else:
            out.append(s)
    return out


def protected_spans(text):
    """Spans (start, end, kind) of mantra clauses and bracket quotes in `text`, sorted, merged."""
    spans = []
    for m in CLAUSE.finditer(text):
        clause = m.group()
        if OPENS_WITH_OM.match(clause) or _marked_syllables(clause) >= 2:
            spans.append(Span(m.start(), m.end(), "mantra"))
    spans += [Span(m.start(), m.end(), "quote") for m in QUOTES.finditer(text)]
    return _merge(spans)


# Signs and letters that no Tibetan word is written with. ཾ is not one of them on its own: manuscripts also
# use it to abbreviate མ (གནཾ).
NOT_TIBETAN = re.compile(
    "[\u0f71\u0f7f\u0f82\u0f83\u0f84"      # long vowel, visarga, the two nasal signs with a moon, virama
    "\u0f4a-\u0f4e\u0f65\u0f69"            # retroflex letters, ssa, kssa
    "\u0f9a-\u0f9e\u0fb5\u0fb9]"            # the same below another letter
    "|(?<!\u0f63)\u0fb7"                   # ha below another letter, except in lha
    "|\u0f68\u0f7c?\u0f7e"                  # om, am
    "|\u0f5b\u0fb2"                         # dzra, as in vajra
    "|[\u0f40\u0f42\u0f4f\u0f51\u0f54\u0f56\u0f58][\u0f90-\u0fac]"  # a stack under k g t d p b m
)
BREAK = "།༎༔༑\n"


def near_sanskrit(text, start, end, reach=3):
    """Whether one of the `reach` syllables before or after text[start:end], in the same clause, is Sanskrit."""
    left = max(text.rfind(b, 0, start) for b in BREAK) + 1
    right = min((i for b in BREAK if (i := text.find(b, end)) >= 0), default=len(text))
    before = re.split("[་\\s]+", text[max(left, start - 60):start].rstrip("་ "))[-reach:]
    after = re.split("[་\\s]+", text[end:min(right, end + 60)].lstrip("་ "))[:reach]
    return any(NOT_TIBETAN.search(s) for s in before + after)
