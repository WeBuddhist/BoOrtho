"""The grammar pass: a verb whose form does not suit the words around it.

A Tibetan verb has up to four forms, often of nearly the same sound: འགྲུབ present,
གྲུབ past. Some constructions only take one of them. པར་བྱ wants the future, ནས the
past, and so on. A few others want one particle: ལ་སོགས, never ལས་སོགས.

A verb is only suggested when three things agree: the construction, the
dictionaries (they do not give the written form for that tense, and give another
form of the same verb), and a corpus, where that verb has the other form in this
construction much more often. The last two are settled beforehand, in
`data/verb_forms.tsv`: see `scripts/build_verb_forms.py`. No model is needed.

It only suggests: the tenses of many verbs differ between dictionaries and authors.
"""

from __future__ import annotations

import re
from collections.abc import Collection, Iterator, Sequence
from dataclasses import dataclass
from functools import lru_cache
from importlib.resources import files

from boortho.canonical import CanonicalText
from boortho.changelog import SUGGESTED, RuleRef
from boortho.lexicon_format import read_lexicon_file
from boortho.parallels import without_emphasis
from boortho.passes import Proposal
from boortho.syllables import is_open

PAST, PRESENT, FUTURE, IMPERATIVE = "past", "present", "future", "imperative"
SHAD = "།"  # stands for any end of phrase

_TOKEN = re.compile("[\u0f35\u0f37\u0f39\u0f40-\u0fbc]+|[།༎༏༐༑༔]+")


@dataclass(frozen=True)
class GrammarRule:
    """One construction. `tenses` are those it takes; it is empty for a rule about
    a particle. `source` and `target` are an example."""

    id: str
    tenses: tuple[str, ...]
    source: str
    target: str
    description: str
    note: str = ""

    @property
    def ref(self) -> RuleRef:
        return RuleRef("grammar", self.id)


GRAMMAR_RULES = (
    GrammarRule(
        "GRA-BYA", (FUTURE,), "བཟུང་བར་བྱ", "གཟུང་བར་བྱ", "པར་བྱ takes the future"
    ),
    GrammarRule(
        "GRA-GSOL",
        (FUTURE,),
        "བརླབས་ཏུ་གསོལ",
        "བརླབ་ཏུ་གསོལ",
        "a request with དུ་གསོལ takes the future",
    ),
    GrammarRule(
        "GRA-RUNG",
        (FUTURE,),
        "སྤོང་དུ་མེད",
        "སྤང་དུ་མེད",
        "དུ་རུང, དུ་ཡོད and དུ་མེད, what can or cannot be done, take the future",
    ),
    GrammarRule(
        "GRA-DKA", (FUTURE,), "ཟློག་པར་དཀའ", "བཟློག་པར་དཀའ", "པར་དཀའ takes the future"
    ),
    GrammarRule(
        "GRA-BYED", (PRESENT,), "བསྟན་པར་བྱེད", "སྟོན་པར་བྱེད", "པར་བྱེད takes the present"
    ),
    GrammarRule(
        "GRA-PAPO",
        (PRESENT,),
        "བསྒྲུབ་པ་པོ",
        "སྒྲུབ་པ་པོ",
        "པ་པོ, the one who does it, takes the present",
    ),
    GrammarRule(
        "GRA-MA-CIG",
        (PRESENT,),
        "མ་བལྟ་ཞིག",
        "མ་ལྟ་ཞིག",
        "a prohibition, མ with ཅིག, takes the present",
        "Grammars do not all agree: some give the imperative.",
    ),
    GrammarRule(
        "GRA-CIG",
        (IMPERATIVE,),
        "སྐྱོབ་ཅིག",
        "སྐྱོབས་ཤིག",
        "ཅིག at the end of an order takes the imperative",
    ),
    GrammarRule("GRA-NAS", (PAST,), "བླང་ནས", "བླངས་ནས", "ནས takes the past"),
    GrammarRule(
        "GRA-THAG", (PAST,), "འགག་མ་ཐག", "འགགས་མ་ཐག", "མ་ཐག, as soon as, takes the past"
    ),
    GrammarRule(
        "GRA-ZIN", (PAST,), "བསྒོམ་ཟིན", "བསྒོམས་ཟིན", "ཟིན, already, takes the past"
    ),
    GrammarRule(
        "GRA-MA",
        (PAST,),
        "མ་འཇིག་པའི",
        "མ་ཞིག་པའི",
        "མ before a verb that is not an order takes the past",
    ),
    GrammarRule(
        "GRA-SHOG",
        (PRESENT, FUTURE),
        "གྲུབ་པར་ཤོག",
        "འགྲུབ་པར་ཤོག",
        "a wish with པར་ཤོག does not take the past",
    ),
    GrammarRule(
        "GRA-GYUR",
        (PRESENT, FUTURE),
        "འགགས་པར་འགྱུར",
        "འགག་པར་འགྱུར",
        "པར་འགྱུར does not take the past of a verb that has no agent",
        "With an agent the past is right: བྱས་པར་འགྱུར, it will be as if it were done.",
    ),
    GrammarRule("GRA-LA-SOGS", (), "པ་ལས་སོགས", "པ་ལ་སོགས", "སོགས takes ལ"),
    GrammarRule("GRA-LA-BRTEN", (), "དེ་ལས་བརྟེན", "དེ་ལ་བརྟེན", "བརྟེན takes ལ"),
    GrammarRule(
        "GRA-LAS-DAS", (), "མྱ་ངན་ལ་འདས", "མྱ་ངན་ལས་འདས", "འདས, to go beyond, takes ལས"
    ),
    GrammarRule(
        "GRA-BRLABS", (), "བྱིན་གྱི་བརླབས", "བྱིན་གྱིས་བརླབས", "བརླབས takes the agentive"
    ),
)
_RULES = {rule.id: rule for rule in GRAMMAR_RULES}
VERB_RULES = tuple(rule for rule in GRAMMAR_RULES if rule.tenses)

_PA = ("པར", "བར")
_BYA = ("བྱ", "བྱའོ", "བྱའི", "བགྱི", "བགྱིའོ")
_CIG = ("ཅིག", "ཞིག", "ཤིག")
_DU = ("དུ", "ཏུ", "སུ")
_AFTER_ORDER = (SHAD, "ཅེས", "ཞེས", "ཤེས")
_GENITIVE = ("གི", "ཀྱི", "གྱི", "ཡི")
_AFTER_NOT = tuple("ནས ཀྱང ཡང པའི བའི པས བས".split())
# What may stand before the negation མ. After anything else it can be the end of a
# noun: གཏོར་མ, བར་མ.
_BEFORE_NOT = frozenset(
    "། ལ ན ནས ལས དུ ཏུ སུ རུ ར པར བར ཡང ཀྱང འང ནི གིས ཀྱིས གྱིས ཡིས པས བས དང གང ཅི "
    "སུས ངས ཁོས དེས བདག ཁྱོད ནམ ཅིག ཞིག ཤིག ཅིང ཞིང ཤིང ཏེ སྟེ དེ འདི སྔར སྔོན ད རང "
    "གཞན ཁོང སླར ཕྱིར མངོན རབ ཡོངས རྣམ ཉེ".split()
)
# Before ལས it is the particle; elsewhere it may be the noun, as in ཕྲིན་ལས་སོགས.
_BEFORE_LAS = frozenset("པ བ པོ བོ མོ ཅན དེ འདི ཉིད གཞན".split())


def verb_rules(before: Sequence[str], after: Sequence[str]) -> Iterator[str]:
    """The ids of the constructions around a verb. `before` is the two syllables
    before it and `after` the three that follow, with `SHAD` for an end of phrase."""
    far, near = before
    a, b, c = after
    if near in _GENITIVE or near.endswith("འི") or (near, a) == ("ད", "ནས"):
        return  # a noun: གི་སྐོར་ནས. And ད་ལྟ་ནས is "from now on"
    negated = near == "མ" and far in _BEFORE_NOT
    if a in _PA:
        verb = c if b in ("མི", "མ", "རབ", "ནི", "ཡང") else b
        if verb in _BYA:
            yield "GRA-BYA"
        elif verb == "བྱེད":
            yield "GRA-BYED"
        elif verb == "དཀའ":
            yield "GRA-DKA"
        elif verb == "ཤོག":
            yield "GRA-SHOG"
        elif verb == "འགྱུར" and near != "མ":
            yield "GRA-GYUR"
    elif a in _DU:
        if b == "གསོལ":
            yield "GRA-GSOL"
        elif b in ("རུང", "མེད", "ཡོད") or (b, c) == ("མི", "རུང"):
            yield "GRA-RUNG"
    elif a in _CIG:
        if negated:
            yield "GRA-MA-CIG"
        elif near not in ("མ", "མི") and b in _AFTER_ORDER:
            yield "GRA-CIG"
    elif a == "པ" and b in ("པོ", "པོའི", "པོར", "པོས"):
        yield "GRA-PAPO"
    elif a == "ནས":
        yield "GRA-NAS"
    elif (a, b) == ("མ", "ཐག"):
        yield "GRA-THAG"
    elif a == "ཟིན":
        yield "GRA-ZIN"
    if negated and a in _AFTER_NOT:
        yield "GRA-MA"


def particle_rule(
    word: str, before: Sequence[str], after: Sequence[str]
) -> tuple[str, str] | None:
    """The rule that `word`, a particle, does not follow, and what it asks for."""
    far, near = before
    a = after[0]
    if word == "ལས" and near in _BEFORE_LAS:
        if a == "སོགས":
            return "GRA-LA-SOGS", "ལ"
        if a == "བརྟེན":
            return "GRA-LA-BRTEN", "ལ"
    if word == "ལ" and (far, near) == ("མྱ", "ངན") and a.startswith("འདས"):
        return "GRA-LAS-DAS", "ལས"
    if word == "གྱི" and near == "བྱིན" and a.startswith("བརླབ"):
        return "GRA-BRLABS", "གྱིས"
    return None


def syllables_and_shads(text: str) -> list[tuple[str, int, int]]:
    """The syllables of `text`, and `SHAD` for each end of phrase, with their place."""
    return [
        (
            SHAD if m[0][0] in "།༎༏༐༑༔" else without_emphasis(m[0]),
            m.start(),
            m.end(),
        )
        for m in _TOKEN.finditer(text)
    ]


def around(words: Sequence[str], i: int) -> tuple[Sequence[str], Sequence[str]]:
    """The two words before `words[i]` and the three after it."""
    before = [SHAD, SHAD, *words[max(0, i - 2) : i]][-2:]
    after = [*words[i + 1 : i + 4], SHAD, SHAD, SHAD][:3]
    return before, after


@lru_cache(maxsize=1)
def verb_forms() -> dict[tuple[str, str], str]:
    """(rule id, written form) -> the form that the construction takes."""
    text = read_lexicon_file(files("boortho") / "data" / "verb_forms.tsv")
    rows = (line.split("\t") for line in text.splitlines() if line[:1] not in ("", "#"))
    return {(rule, written): right for rule, written, right, *_ in rows}


def grammar_proposals(
    text: str, disabled: Collection[str] = frozenset()
) -> list[Proposal]:
    """What the grammar pass proposes on `text`."""
    canonical = CanonicalText.of(text)
    found = syllables_and_shads(canonical.text)
    words = [word for word, _, _ in found]
    forms = verb_forms()
    written = {form for _, form in forms}
    proposals = []
    for i, (word, start, end) in enumerate(found):
        before, after = around(words, i)
        target = None
        if word in written:
            for rule in verb_rules(before, after):
                target = forms.get((rule, word))
                if target is not None and rule not in disabled:
                    break
            else:
                target = None
        if target is None:
            asked = particle_rule(word, before, after)
            if asked is None or asked[0] in disabled:
                continue
            rule, target = asked
        elif (particle := _particle_after(word, target, after[0])) != after[0]:
            target += canonical.text[end : found[i + 1][1]] + particle
            end = found[i + 1][2]
        first, last = canonical.original_span(start, end)
        proposals.append(
            Proposal(
                first, last, text[first:last], target, SUGGESTED, _RULES[rule].ref
            )
        )
    return proposals


# The particles whose form depends on the end of the verb, and the ends that call for
# each. "" is a vowel, or the འ that stands for one.
_AGREEING = (
    {"པར": "གདནབམས", "བར": "ངརལ"},
    {"པའི": "གདནབམས", "བའི": "ངརལ"},
    {"པས": "གདནབམས", "བས": "ངརལ"},
    {"པ": "གདནབམས", "བ": "ངརལ"},
    {"ཅིག": "གདབ", "ཞིག": "ངནམརལ", "ཤིག": "ས"},
    {"ཏུ": "གབ", "དུ": "ངདནམརལ", "སུ": "ས"},
    {"ཀྱང": "གདབས", "ཡང": "ངནམརལ"},
)
_AFTER_VOWEL = frozenset(("བར", "བའི", "བས", "བ", "ཞིག", "ཡང"))


def _particle_after(written: str, right: str, particle: str) -> str:
    """`particle` as it is after `right`, if it agreed with `written`."""
    if _end(written) == _end(right):
        return particle
    for forms in _AGREEING:
        if particle in forms and _suits(written, particle, forms):
            return next((p for p in forms if _suits(right, p, forms)), particle)
    return particle


def _suits(verb: str, particle: str, forms: dict[str, str]) -> bool:
    end = _end(verb)
    return end in forms[particle] if end else particle in _AFTER_VOWEL


def _end(syllable: str) -> str:
    return "" if is_open(syllable) or syllable[-1] == "འ" else syllable[-1]
