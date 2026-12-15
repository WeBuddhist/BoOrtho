"""The public single-form recognizer.

Where `normalize` rewrites a whole text, `lookup` answers a narrower
question about one form: is this something BoOrtho would normalize, and into
what? A downstream pipeline can ask this per form without running a whole-text
pass. Matching reuses the same canonicalization and syllable tokenization as
`normalize`, so tsheg, Unicode normalization form and stack order never cause
a miss.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass

from boortho.changelog import EntryRef
from boortho.lexicon import REPLACEMENT_TYPES, LexiconPath, lexicons_for, load_lexicon
from boortho.matching import Matcher


@dataclass(frozen=True)
class LookupMatch:
    """One lexicon's recognition of a form.

    `target` is the form it would be replaced with and `ambiguous` whether the
    entry is reported as a suggestion rather than replaced by default. `entry`
    points at the lexicon row (name and line number); `reference` and `note`
    are that entry's strings.
    """

    replacement_type: str
    target: str
    ambiguous: bool
    entry: EntryRef
    reference: str
    note: str


@dataclass(frozen=True)
class LookupResult:
    """Whether a form is something BoOrtho would normalize, and into what.

    `in_set` is whether any lexicon recognizes the form. `matches` is one
    `LookupMatch` per recognizing lexicon, ordered by the fixed
    REPLACEMENT_TYPES order; it is empty when `in_set` is False.
    """

    in_set: bool
    matches: list[LookupMatch]


def lookup(
    form: str,
    types: str | Iterable[str] = REPLACEMENT_TYPES,
    lexicons: Mapping[str, LexiconPath] | None = None,
    replace: bool = False,
) -> LookupResult:
    """Recognize a single form against the lexicons.

    `types`, `lexicons` and `replace` mean exactly what they mean in
    `boortho.normalize`: `types` are the enabled replacement types, or a
    single type as a string; `lexicons` maps a replacement type to a user
    lexicon file that extends the bundled one (or is used alone when `replace`
    is set). Every user lexicon given is loaded, even for a disabled type, so a
    missing or broken file is always an error.

    The form is matched against each enabled type's lexicon as a whole, with
    the same canonicalization as `normalize`. A form may be recognized by more
    than one type; every match is returned, ordered by REPLACEMENT_TYPES.
    """
    enabled = [types] if isinstance(types, str) else list(types)
    lexicons = dict(lexicons or {})
    for replacement_type in [*enabled, *lexicons]:
        if replacement_type not in REPLACEMENT_TYPES:
            raise ValueError(f"unknown replacement type: {replacement_type!r}")

    matches: list[LookupMatch] = []
    for replacement_type in REPLACEMENT_TYPES:
        user_path = lexicons.get(replacement_type)
        if replacement_type in enabled:
            matcher = Matcher(
                entry
                for lexicon in lexicons_for(replacement_type, user_path, replace)
                for entry in lexicon.entries
            )
            entry = matcher.entry_for(form)
            if entry is not None:
                matches.append(
                    LookupMatch(
                        replacement_type=replacement_type,
                        target=entry.target,
                        ambiguous=entry.ambiguous,
                        entry=entry.ref,
                        reference=entry.reference,
                        note=entry.note,
                    )
                )
        elif user_path is not None:
            load_lexicon(user_path)
    return LookupResult(in_set=bool(matches), matches=matches)
