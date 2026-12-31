"""The rule catalogue: every rule BoOrtho has, by persistent id.

Every change-log record carries the id of the rule behind it. This module turns
an id back into something a reader can understand: what the rule does, where it
comes from, and whether it is applied or only suggested.

Ids are persistent. An id always means the same rule: a rule keeps its id when
its target is corrected or it moves in its file, and the id of a rule that is
removed is never given to another. Removed rules stay listed in
`lexicons/retired.tsv`, with the reason, so an old change log can still be read.

    ABB-0001     an entry of a lexicon: the pass, then a number
    PAR-GEN-KYI  any other rule: the pass, then what it does
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from functools import lru_cache
from importlib.resources import files

from boortho.changelog import APPLIED
from boortho.lexicon import load_bundled_lexicon
from boortho.lexicon_format import read_lexicon_file, read_rows
from boortho.grammar import GRAMMAR_RULES
from boortho.homophones import HOMOPHONE_RULES
from boortho.old_tibetan import OLD_TIBETAN_RULES
from boortho.metre import METRE_RULES
from boortho.order import (
    GRAMMAR,
    HOMOPHONE,
    OLD_TIBETAN,
    LOOKALIKE,
    PARALLEL,
    PARTICLE,
    PASS_ORDER,
    PASSES,
    TSHEGS,
    VISARGA,
    in_pass_order,
)
from boortho.lookalikes import LOOKALIKE_RULE
from boortho.parallels import PARALLEL_RULE
from boortho.rules import PARTICLE_RULES, VOWEL_SIGNS, ParticleRule
from boortho.tshegs import TSHEG_RULES
from boortho.visarga import VISARGA_RULES

ACTIVE = "active"
SUGGESTION = "suggestion"
RETIRED = "retired"


@dataclass(frozen=True)
class Rule:
    """One rule, as a reader needs it.

    `status` is ACTIVE (applied), SUGGESTION (reported, never applied) or
    RETIRED (no longer run). `source` and `target` are a lexicon entry's forms;
    for any other rule they are an example of what it does. `description` says
    it in words. `reference` is where the rule comes from and `note` whatever
    else is known about it. `corpus` is how often BoCorpus writes the source and
    the target of a lexicon entry ("12:340").
    """

    id: str
    replacement_type: str
    status: str
    source: str
    target: str
    description: str
    reference: str = ""
    note: str = ""
    corpus: str = ""


def _lexicon_rules(replacement_type: str) -> list[Rule]:
    return [
        Rule(
            id=entry.id,
            replacement_type=replacement_type,
            status=SUGGESTION if entry.ambiguous else ACTIVE,
            source=entry.source,
            target=entry.target,
            description=f"{entry.source} → {entry.target}",
            reference=entry.reference,
            note=entry.note,
            corpus=entry.corpus,
        )
        for entry in load_bundled_lexicon(replacement_type).entries
    ]


def _old_tibetan_rules() -> list[Rule]:
    return [
        Rule(
            id=rule.id,
            replacement_type=OLD_TIBETAN,
            status=ACTIVE if rule.status == APPLIED else SUGGESTION,
            source=rule.source,
            target=rule.target,
            description=rule.description,
            reference=rule.reference,
            note=rule.note,
        )
        for rule in OLD_TIBETAN_RULES
    ]


def _visarga_rules() -> list[Rule]:
    return [
        Rule(
            id=rule.id,
            replacement_type=VISARGA,
            status=ACTIVE if rule.status == APPLIED else SUGGESTION,
            source=rule.source,
            target=rule.target,
            description=rule.description,
            note=rule.note,
        )
        for rule in VISARGA_RULES
    ]


def _homophone_rules() -> list[Rule]:
    return [
        Rule(
            id=rule.id,
            replacement_type=HOMOPHONE,
            status=ACTIVE if rule.status == APPLIED else SUGGESTION,
            source=rule.source,
            target=rule.target,
            description=rule.description,
            note=rule.note,
        )
        for rule in HOMOPHONE_RULES
    ]


def _tsheg_rules() -> list[Rule]:
    return [
        Rule(
            id=rule.id,
            replacement_type=TSHEGS,
            status=SUGGESTION,
            source=rule.source,
            target=rule.target,
            description=rule.description,
            note=rule.note,
        )
        for rule in TSHEG_RULES
    ]


def _parallel_rules() -> list[Rule]:
    rule = PARALLEL_RULE
    return [
        Rule(
            id=rule.id,
            replacement_type=PARALLEL,
            status=SUGGESTION,
            source=rule.source,
            target=rule.target,
            description=rule.description,
            note=rule.note,
        )
    ]


def _grammar_rules() -> list[Rule]:
    return [
        Rule(
            id=rule.id,
            replacement_type=GRAMMAR,
            status=SUGGESTION,
            source=rule.source,
            target=rule.target,
            description=rule.description,
            note=rule.note,
        )
        for rule in GRAMMAR_RULES
    ]


def _lookalike_rules() -> list[Rule]:
    rule = LOOKALIKE_RULE
    return [
        Rule(
            id=rule.id,
            replacement_type=LOOKALIKE,
            status=SUGGESTION,
            source=rule.source,
            target=rule.target,
            description=rule.description,
            note=rule.note,
        )
    ]


def _example(rule: ParticleRule) -> str:
    letter = rule.letters[0]
    return f"པ{letter}" if letter in VOWEL_SIGNS else letter


def _letters(rule: ParticleRule) -> str:
    """The letters a particle rule applies after, in words."""
    letters = [letter for letter in rule.letters if letter not in VOWEL_SIGNS]
    vowels = ["a vowel sign"] if set(VOWEL_SIGNS) & set(rule.letters) else []
    return " or ".join([" ".join(letters)] * bool(letters) + vowels)


def _particle_rules() -> list[Rule]:
    return [
        Rule(
            id=rule.id,
            replacement_type=PARTICLE,
            status=SUGGESTION if rule.suggested else ACTIVE,
            source=f"-{_example(rule)}་{rule.found[0]}",
            target=f"-{_example(rule)}་{rule.form}",
            description=(
                f"{rule.name}: after {_letters(rule)}, "
                f"{' '.join(rule.found)} → {rule.form}"
            ),
            reference="buda-base/BoSpell, tibetan-particles",
        )
        for rule in PARTICLE_RULES
    ]


def _metre_rules() -> list[Rule]:
    return [
        Rule(
            id=rule.id,
            replacement_type=PARTICLE,
            status=SUGGESTION,
            source=rule.source,
            target=rule.target,
            description=rule.description,
            reference="docs/corpus.md",
        )
        for rule in METRE_RULES
    ]


def _retired_rules() -> list[Rule]:
    resource = files("boortho") / "lexicons" / "retired.tsv"
    types = {spec.id_prefix: spec.name for spec in PASSES}
    return [
        Rule(
            id=row["id"],
            replacement_type=types[row["id"].split("-")[0]],
            status=RETIRED,
            source=row["source"],
            target=row["target"],
            description=f"{row['source']} → {row['target']}",
            note=row["reason"],
        )
        for _, row in read_rows(read_lexicon_file(resource))[1]
    ]


@lru_cache(maxsize=None)
def _catalogue() -> dict[str, Rule]:
    found = []
    for spec in PASSES:
        if spec.name == VISARGA:
            found += _visarga_rules()
        if spec.name == OLD_TIBETAN:
            found += _old_tibetan_rules()
        if spec.has_lexicon:
            found += _lexicon_rules(spec.name)
        if spec.name == TSHEGS:
            found += _tsheg_rules()
        if spec.name == PARALLEL:
            found += _parallel_rules()
        if spec.name == LOOKALIKE:
            found += _lookalike_rules()
        if spec.name == HOMOPHONE:
            found += _homophone_rules()
        if spec.name == GRAMMAR:
            found += _grammar_rules()
        if spec.name == PARTICLE:
            found += _particle_rules()
            found += _metre_rules()
    found += _retired_rules()
    catalogue = {rule.id: rule for rule in found}
    if len(catalogue) != len(found):
        raise ValueError("two rules share an id")
    return catalogue


def rules(types: str | Iterable[str] = PASS_ORDER, retired: bool = False) -> list[Rule]:
    """The bundled rules of the given types, in pass order.

    Retired rules are left out unless `retired` is set.
    """
    order = in_pass_order(types)
    return [
        rule
        for name in order
        for rule in _catalogue().values()
        if rule.replacement_type == name and (retired or rule.status != RETIRED)
    ]


def explain(rule_id: str) -> Rule:
    """The bundled rule with this id, retired or not; KeyError if there is none.

    A rule of a user lexicon is not in the catalogue: its `EntryRef` says which
    file and row it is.
    """
    try:
        return _catalogue()[rule_id]
    except KeyError:
        raise KeyError(f"unknown rule id: {rule_id}") from None


def all_ids() -> frozenset[str]:
    """Every id ever given to a bundled rule."""
    return frozenset(_catalogue())
