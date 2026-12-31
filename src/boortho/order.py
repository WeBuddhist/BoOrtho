"""The passes, and the order they run in.

This table is the one place that says what BoOrtho runs and in which order.
Each pass works on the text the pass before it wrote, so the order matters: a
pass may rely on every pass above it having run. Callers choose which passes
run, never their order.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

VISARGA = "visarga"
ABBREVIATION = "abbreviation"
TSHEGS = "tsheg"
PARALLEL = "parallel"
OLD_TIBETAN = "old-tibetan"
ARCHAIC = "archaic"
VARIANT_SPELLING = "variant-spelling"
LOOKALIKE = "look-alike"
HOMOPHONE = "homophone"
GRAMMAR = "grammar"
PARTICLE = "particle"


@dataclass(frozen=True)
class PassSpec:
    """One pass: its replacement type, and why it runs where it does.

    `has_lexicon` says whether the pass reads a lexicon file, `default` whether
    `normalize` runs it when no types are given. `id_prefix` starts the id of
    every rule of the pass.
    """

    name: str
    id_prefix: str
    has_lexicon: bool
    default: bool
    summary: str
    why_here: str


PASSES = (
    PassSpec(
        VISARGA,
        "VIS",
        has_lexicon=False,
        default=False,
        summary="Tell a visarga (ཿ) from a terma shad (༔) where one is written for the other.",
        why_here=(
            "First, because ཿ is part of its syllable and ༔ is not: until this is "
            "settled, no other pass can read the syllable before it."
        ),
    ),
    PassSpec(
        ABBREVIATION,
        "ABB",
        has_lexicon=True,
        default=True,
        summary="Write abbreviations (bskungs yig) out in full.",
        why_here=(
            "Before the rest, because an abbreviation is not a syllable: nothing below can "
            "read it, and what it stands for may itself need another pass."
        ),
    ),
    PassSpec(
        TSHEGS,
        "TSH",
        has_lexicon=False,
        default=False,
        summary="Find a tsheg that was lost, or put inside a syllable.",
        why_here=(
            "Before every pass that reads syllables, because a lost tsheg hides "
            "two of them; after abbreviations, which are short on purpose."
        ),
    ),
    PassSpec(
        PARALLEL,
        "PLL",
        has_lexicon=False,
        default=False,
        summary="Find a syllable that other texts write otherwise in the same passage.",
        why_here=(
            "After tshegs, because it reads syllables; before the passes that "
            "change spellings, because the other texts still have the old ones."
        ),
    ),
    PassSpec(
        OLD_TIBETAN,
        "OLD",
        has_lexicon=True,
        default=False,
        summary="Write Old Tibetan spellings the classical way.",
        why_here=(
            "Before the word lists, because it separates merged syllables and "
            "settles the letters those lists are written in."
        ),
    ),
    PassSpec(
        ARCHAIC,
        "ARC",
        has_lexicon=True,
        default=True,
        summary="Replace archaic words by their modern form.",
        why_here=(
            "Before variant spellings, because a modernized word can still have "
            "a more familiar spelling."
        ),
    ),
    PassSpec(
        VARIANT_SPELLING,
        "VAR",
        has_lexicon=True,
        default=True,
        summary="Replace a variant spelling by the familiar one.",
        why_here="After the passes that can produce a variant spelling.",
    ),
    PassSpec(
        LOOKALIKE,
        "LOK",
        has_lexicon=False,
        default=False,
        summary="Find a letter that was taken for another one that looks like it.",
        why_here=(
            "After the word lists, for the same reason as homophones. Before "
            "homophones, which only know words that sound like what is written."
        ),
    ),
    PassSpec(
        HOMOPHONE,
        "HOM",
        has_lexicon=False,
        default=False,
        summary="Correct a syllable that sounds right but is misspelt here.",
        why_here=(
            "After the word lists, because it judges a syllable by its neighbours, "
            "and reads them better once they have their usual spelling."
        ),
    ),
    PassSpec(
        GRAMMAR,
        "GRA",
        has_lexicon=False,
        default=False,
        summary="Find a verb or a particle that does not suit the words around it.",
        why_here=(
            "After the passes that correct spellings, because it only knows verbs that "
            "are spelt right; before particles, which agree with the verb before them."
        ),
    ),
    PassSpec(
        PARTICLE,
        "PAR",
        has_lexicon=False,
        default=False,
        summary="Give a particle the form the syllable before it calls for.",
        why_here=(
            "Last, because it depends on the final letter of the syllable "
            "before, which every other pass can change."
        ),
    ),
)

PASS_ORDER = tuple(p.name for p in PASSES)
# The passes that read a lexicon, in pass order.
REPLACEMENT_TYPES = tuple(p.name for p in PASSES if p.has_lexicon)
# What runs when the caller names no types.
DEFAULT_TYPES = tuple(p.name for p in PASSES if p.default)


def pass_spec(name: str) -> PassSpec:
    """The pass called `name`."""
    for spec in PASSES:
        if spec.name == name:
            return spec
    raise ValueError(f"unknown replacement type: {name!r}")


def in_pass_order(types: str | Iterable[str]) -> tuple[str, ...]:
    """`types` (or one type) without repeats, in the order they run.

    An unknown type is a ValueError.
    """
    wanted = {types} if isinstance(types, str) else set(types)
    for name in sorted(wanted - set(PASS_ORDER)):
        raise ValueError(f"unknown replacement type: {name!r}")
    return tuple(name for name in PASS_ORDER if name in wanted)
