"""The particle rules, as data.

Absorbed from the `tibetan-particles` package (see boortho/particles.py for provenance).

Every rule has the same shape: a particle takes the form its preceding syllable's final letter
calls for. A `Variant` lists the forms to look for and, for each final letter, the form it must
have. A `Group` is one family of particles made of one or more variants.

Only final letters where at least 95% of the 77,521 corrected lines of the spell-check corpus use
the form are in a table, and BoCorpus (600 million characters) agrees: see docs/corpus.md. Beside that:

  * གྱང, an old form of ཀྱང and ཡང, is rewritten after every letter.
  * where a grammar has a rule but the corpus agrees less than 95% of the time, or most of what the rule
    finds is another word, the rule is only suggested (`Variant.suggested`).
  * the metre group chooses between the two forms a particle has after a vowel, in verse: see metre.py.
  * after a vowel sign the genitive and agentive are not a form to swap but a choice: attached (འི, ས), or
    a syllable of their own (ཡི, ཡིས) when a line of verse needs it. See `Variant.attached`.

One-letter syllables, and open syllables with no vowel sign, never decide a form.
"""
import re
from dataclasses import dataclass, field
from typing import Dict, FrozenSet, Optional, Tuple

from boortho.word_lists import DA_DRAG as DA_DRAG_LIST
from boortho.word_lists import FIXED_EXPRESSIONS, bundled_word_list

# The bundled word lists the rules consult (see `boortho.word_lists`).
SAFE_WHITELIST = bundled_word_list(FIXED_EXPRESSIONS)
DA_DRAG = bundled_word_list(DA_DRAG_LIST)

# How each form is written in a rule id. Ids are persistent: never change one.
FORM_NAMES = {
    "གི": "GI", "ཀྱི": "KYI", "གྱི": "GYI", "གིས": "GIS", "ཀྱིས": "KYIS", "གྱིས": "GYIS",
    "ཅེས": "CES", "ཞེས": "ZHES", "ཀྱང": "KYANG", "ཡང": "YANG",
    "གོ": "GO", "ངོ": "NGO", "དོ": "DO", "ནོ": "NO", "བོ": "BO", "མོ": "MO", "རོ": "RO", "ལོ": "LO", "སོ": "SO",
    "ཡི": "YI", "ཡིས": "YIS", "དེ": "DE", "ནམ": "NAM", "དམ": "DAM", "སམ": "SAM", "དུ": "DU", "ཏུ": "TU", "སུ": "SU",
    "ཏེ": "TE", "སྟེ": "STE", "ཅིང": "CING", "ཤིང": "SHING", "ཅིག": "CIG", "ཞིག": "ZHIG",
}


NAMED_MAYBE = frozenset({("QUO", "ཅེས"), ("CON", "དེ")})


@dataclass(frozen=True)
class ParticleRule:
    """One rule: after a syllable that ends in one of `letters`, write `form`.

    `name` is what a grammar calls the particle; it is the group's name, except that the genitive
    group also holds the agentive."""

    id: str
    name: str
    letters: str
    form: str
    found: Tuple[str, ...]   # the forms it replaces
    suggested: bool = False  # only suggested, never applied


@dataclass(frozen=True)
class Variant:
    code: str                      # the middle of its rules' ids: PAR-<code>-<form>
    forms: FrozenSet[str]          # forms of the particle this variant looks for
    table: Dict[str, str]          # final letter of the syllable before -> the form it calls for
    da_drag: Optional[str] = None  # the form after a ད་དྲག syllable, when it is not the form for ད
    suggested: Dict[str, str] = field(default_factory=dict)  # the same as `table`, but only suggested
    attached: Optional[str] = None  # after a vowel sign: what is written onto the syllable, in prose
    separate: Optional[str] = None  # after a vowel sign: the syllable of its own, where the metre needs one

    def rule_id(self, form, suggested=False):
        """The persistent id of the rule that writes `form`. A rule keeps its id when it becomes a
        suggestion; -MAYBE tells the suggested rule of `NAMED_MAYBE` from the one that is applied."""
        maybe = suggested and (self.code, form) in NAMED_MAYBE
        return f"PAR-{self.code}-{FORM_NAMES[form]}" + ("-MAYBE" if maybe else "")

    def expected(self, letter):
        """The form called for after `letter`, and whether it is only suggested; None if there is no rule."""
        if letter in self.table:
            return self.table[letter], False
        if letter in self.suggested:
            return self.suggested[letter], True
        return None

    def rules(self, group):
        """This variant as rules, one for each form it can write."""
        name = "agentive" if self.forms == AGENTIVE else group
        for table, suggested in ((self.table, False), (self.suggested, True)):
            for form in dict.fromkeys(table.values()):
                letters = "".join(letter for letter, f in table.items() if f == form)
                found = tuple(sorted(self.forms - {form}))
                yield ParticleRule(self.rule_id(form, suggested), name, letters, form, found, suggested)
        if self.attached and self.separate:
            found = tuple(sorted(self.forms))
            yield ParticleRule(self.attached_id, name, VOWEL_SIGNS, self.attached, found, True)
            yield ParticleRule(self.rule_id(self.separate), name, VOWEL_SIGNS, self.separate, found, True)

    @property
    def attached_id(self):
        return f"PAR-{self.code}-ATTACHED"

    def accepted(self, syllable, letter, da_drag=DA_DRAG):
        """The forms that are right after `syllable` (final letter `letter`). A ད་དྲག syllable also
        accepts the form for ད, so neither is rewritten into the other."""
        form, _ = self.expected(letter)
        forms = {form}
        if syllable in da_drag:
            forms.add(self.da_drag or self.table.get("ད") or form)
        return forms

    @property
    def regex(self):
        """Matches `<syllable><final letter>་<form>` where the form ends at a tsheg, shad or space.
        At least two characters before the tsheg, so a one-letter syllable never counts."""
        letters = "".join(self.table)
        forms = "|".join(sorted(self.forms))
        return re.compile(r"([^་།\s]+([" + letters + r"]))་(" + forms + r")(?=[་།\s]|$)")


@dataclass(frozen=True)
class Group:
    name: str
    variants: Tuple[Variant, ...]
    clause_final: bool = False     # only the last syllable before a shad (or the end of the text)


def _by_letters(*pairs):
    return {letter: form for letters, form in pairs for letter in letters}


_LADON = _by_letters(("གབ", "ཏུ"), ("ངདནརལམ", "དུ"), ("ས", "སུ"))

VOWEL_SIGNS = "ིེོུ"
GENITIVE_FORM = _by_letters(("གང", "གི"), ("སདབ", "ཀྱི"), ("ནམརལ", "གྱི"))
GENITIVE = frozenset({"ཀྱི", "གྱི", "གི"})
OLD_INCLUSIVE = frozenset({"གྱང"})
AGENTIVE = frozenset({"ཀྱིས", "གྱིས", "གིས"})

GROUP_SPECS = {g.name: g for g in (
    Group("genitive", (
        Variant("GEN", GENITIVE, dict(GENITIVE_FORM), da_drag="ཀྱི", attached="འི", separate="ཡི"),            # ཀྱི གྱི གི
        Variant("AGT", AGENTIVE, {k: v + "ས" for k, v in GENITIVE_FORM.items()}, da_drag="ཀྱིས",             # ཀྱིས གྱིས གིས
                attached="ས", separate="ཡིས"),
    )),
    Group("quote", (
        Variant("QUO", frozenset({"ཅེས", "ཞེས"}), _by_letters(("གད", "ཅེས"), ("ངནམརས", "ཞེས")), da_drag="ཅེས",
                suggested={"བ": "ཅེས"}),
    )),
    Group("inclusive", (
        Variant("INC", frozenset({"ཀྱང", "ཡང"}), _by_letters(("ངམ", "ཡང")), da_drag="ཀྱང",
                suggested={"ག": "ཀྱང"}),               # a ཡང after ག is mostly "again": སྙིང་ཏིག་ཡང་ཟབ
        Variant("GYANG", OLD_INCLUSIVE, _by_letters(("གདབས", "ཀྱང"), ("ངནམརལ" + VOWEL_SIGNS, "ཡང")), da_drag="ཀྱང"),
    )),
    Group("ending", (
        Variant("END", frozenset({"གོ", "ངོ", "དོ", "ནོ", "བོ", "མོ", "རོ", "ལོ", "སོ"}),
                _by_letters(("ག", "གོ"), ("ང", "ངོ"), ("ད", "དོ"), ("ན", "ནོ"), ("བ", "བོ"),
                            ("མ", "མོ"), ("ར", "རོ"), ("ལ", "ལོ"), ("ས", "སོ")), da_drag="ཏོ"),
    ), clause_final=True),
    Group("question", (
        Variant("QUE", frozenset({"ནམ", "འམ"}), _by_letters(("ན", "ནམ"), ("ད", "དམ"), ("ས", "སམ")), da_drag="ཏམ"),
    )),
    Group("ladon", (                                   # དུ ཏུ become སུ after ས; ལ ར སུ are never rewritten
        Variant("LAD", frozenset({"དུ", "ཏུ"}), _LADON, da_drag="ཏུ"),      # (སུ is also the word "who" and is tagged as an adposition)
    )),
    Group("connective", (
        Variant("CON", frozenset({"ཏེ", "དེ", "སྟེ"}), _by_letters(("སནརལ", "ཏེ"), ("ངགབམ", "སྟེ")), da_drag="ཏེ",
                suggested={"ད": "དེ"}),
    )),
    Group("converb", (                                 # ཞིང is also "field, realm" (སངས་རྒྱས་ཞིང་དུ), so it is never touched; ན has no rule (ཅིང and ཞིང both occur)
        Variant("CNV", frozenset({"ཅིང", "ཤིང"}), _by_letters(("ས", "ཤིང"), ("དགབ", "ཅིང")), da_drag="ཅིང"),
    )),
    Group("indefinite", (                              # ཤིག is mostly the imperative (བཅོམ་ཤིག), so it is never touched
        Variant("IND", frozenset({"ཅིག", "ཞིག"}), _by_letters(("ད", "ཅིག")), da_drag="ཅིག",
                suggested={"མ": "ཞིག"}),               # 90% of BoCorpus
    )),
)}

METRE = "metre"                                               # its rules have their own shape: see metre.py
GROUPS = (*GROUP_SPECS, METRE)                                # names, in the order they run
DEFAULT_GROUPS = GROUPS                                       # every rule


PARTICLE_RULES = tuple(rule for g in GROUP_SPECS.values() for v in g.variants for rule in v.rules(g.name))
