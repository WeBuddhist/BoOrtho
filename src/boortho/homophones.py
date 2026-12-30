"""The homophone pass: a syllable that sounds right and is misspelt.

Most spelling mistakes in Tibetan are homophones: བརྟན for བསྟན. No list can
hold them, because both spellings are words and only the context says which one
is meant. So this pass asks a model (`boortho.homophone_model`): given how every
syllable sounds and how its neighbours are written, which spelling fits here?

This module decides what is done with the answer. A model never writes anything
that sounds different from what is written, and is only followed when it prefers
another spelling by a wide margin.
"""

from __future__ import annotations

from collections.abc import Collection, Sequence
from dataclasses import dataclass
from typing import Protocol

from boortho.canonical import CanonicalText, is_syllable_char
from boortho.changelog import APPLIED, SUGGESTED, RuleRef
from boortho.matching import tokenize
from boortho.passes import Proposal
from boortho.protect import NOT_TIBETAN, near_sanskrit

SHAD = "།"
_SHADS = "།༎"


@dataclass(frozen=True)
class Preferred:
    """The spelling a model prefers to the one in the text.

    `margin` says by how much, as a log10: at 3 the model finds it a thousand
    times more likely in this context.
    """

    spelling: str
    margin: float


@dataclass(frozen=True)
class Judgement:
    """What a model prefers to one syllable; None where it prefers nothing else.

    `same` is chosen among the spellings that sound exactly like the syllable.
    `close` is chosen among those that differ from it only by tone, aspiration,
    nasalization or vowel length.
    """

    same: Preferred | None = None
    close: Preferred | None = None


class SpellingModel(Protocol):
    """Anything that can judge how the syllables of a text are spelt."""

    def judge(self, syllables: Sequence[str], close: bool) -> list[Judgement]:
        """One judgement for each of `syllables`, a text's syllables and shads in
        order. `close` says whether the close sounds are asked for as well."""


@dataclass(frozen=True)
class HomophoneRule:
    """One rule of the pass: which judgements it follows, and from which margin.

    `source` and `target` are an example.
    """

    id: str
    margin: float
    status: str
    source: str
    target: str
    description: str
    note: str

    @property
    def ref(self) -> RuleRef:
        return RuleRef("homophone", self.id)


SAME_SOUND = HomophoneRule(
    id="HOM-SAME",
    margin=3.9,
    status=APPLIED,
    source="བརྟན",
    target="བསྟན",
    description="another spelling of exactly the same sound fits far better here",
    note="Decided by a model from the context. The margin is 3.9 (log10).",
)
CLOSE_SOUND = HomophoneRule(
    id="HOM-CLOSE",
    margin=5.0,
    status=SUGGESTED,
    source="གང",
    target="ཁང",
    description=(
        "a spelling that differs by tone, aspiration, nasalization or vowel "
        "length fits far better here"
    ),
    note="Decided by a model from the context. The margin is 5 (log10).",
)
HOMOPHONE_RULES = (SAME_SOUND, CLOSE_SOUND)


def homophone_proposals(
    text: str, model: SpellingModel, disabled: Collection[str] = frozenset()
) -> list[Proposal]:
    """What the homophone pass proposes on `text`.

    Sanskrit is left alone, and so is a syllable near it: its spelling follows
    another language's sounds.
    """
    active = [rule for rule in HOMOPHONE_RULES if rule.id not in disabled]
    canonical = CanonicalText.of(text)
    spans = [
        (start, end)
        for start, end in tokenize(canonical.text)
        if is_syllable_char(canonical.text[start]) or canonical.text[start] in _SHADS
    ]
    if not active or not spans:
        return []
    syllables = [
        SHAD if canonical.text[start] in _SHADS else canonical.text[start:end]
        for start, end in spans
    ]
    proposals = []
    judgements = model.judge(syllables, close=CLOSE_SOUND in active)
    for (start, end), syllable, judgement in zip(spans, syllables, judgements):
        found = _followed(judgement, active)
        if found is None or NOT_TIBETAN.search(syllable):
            continue
        if near_sanskrit(canonical.text, start, end):
            continue
        rule, target = found
        start, end = canonical.original_span(start, end)
        proposals.append(
            Proposal(start, end, text[start:end], target, rule.status, rule.ref)
        )
    return proposals


def _followed(
    judgement: Judgement, active: Sequence[HomophoneRule]
) -> tuple[HomophoneRule, str] | None:
    """The rule that follows this judgement and the spelling it wants, if any."""
    for rule, preferred in (
        (SAME_SOUND, judgement.same),
        (CLOSE_SOUND, judgement.close),
    ):
        if rule in active and preferred and preferred.margin > rule.margin:
            return rule, preferred.spelling
    return None
