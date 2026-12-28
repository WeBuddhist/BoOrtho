"""What the public functions return."""

from __future__ import annotations

from dataclasses import dataclass

from boortho.changelog import APPLIED, ChangeRecord, EntryRef, RuleRef


@dataclass(frozen=True)
class NormalizationResult:
    """The normalized text, and every change made or suggested on the way."""

    text: str
    change_log: list[ChangeRecord]


@dataclass(frozen=True)
class LookupMatch:
    """One rule's recognition of a form.

    `target` is the form it would be replaced with and `ambiguous` whether the
    rule is only a suggestion rather than applied by default. `entry` points at
    the rule: the lexicon row, or the rule itself when it is not a lexicon
    entry. `reference` and `note` are a lexicon entry's strings.
    """

    replacement_type: str
    target: str
    ambiguous: bool
    entry: EntryRef | RuleRef
    reference: str
    note: str

    @property
    def rule_id(self) -> str:
        """The persistent id of the rule (see `boortho.explain`)."""
        return self.entry.id


@dataclass(frozen=True)
class LookupResult:
    """Whether a form is something BoOrtho would normalize, and into what.

    `in_set` is whether any enabled pass recognizes the form. `matches` is one
    `LookupMatch` per recognizing pass, in pass order; it is empty when
    `in_set` is False.
    """

    in_set: bool
    matches: list[LookupMatch]


@dataclass(frozen=True)
class TextMatch(LookupMatch):
    """One rule's recognition of a form at a place in a whole text.

    It extends `LookupMatch` with where the form was found: `[start, end)` are
    offsets into the original text and `source` is the text there. `applicable`
    says whether `normalize` would act on a match at that place: False when a
    single-syllable form falls inside a longer word (see
    `boortho.matching.gate`).
    """

    start: int
    end: int
    source: str
    applicable: bool


@dataclass(frozen=True)
class ParticleEdit:
    """One particle swap that the particle pass would propose.

    `[start, end)` is the half-open span in the ORIGINAL text and `found` is
    the form there, so `found == text[start:end]`; `expected` is the form the
    rule wants, `group` the rule group that wants it and `rule_id` the rule's
    persistent id. `status` is APPLIED when `fix_particles` would make the swap
    and SUGGESTED when it would only record it.
    """

    start: int
    end: int
    found: str
    expected: str
    group: str
    status: str
    rule_id: str

    @property
    def applicable(self) -> bool:
        """Whether `fix_particles` would act on this edit (status APPLIED)."""
        return self.status == APPLIED
