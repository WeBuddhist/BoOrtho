"""The public whole-text recognizer.

Where `lookup` answers whether one form is in the set, `find_matches` scans a
whole text and reports every in-set span it finds, without rewriting anything.
This is the "suggestions without applying" surface a downstream pipeline calls
to show a reader what BoOrtho would change and let it decide.

Matching reuses the same canonicalization and syllable tokenization as
`normalize`: each enabled type's lexicon is scanned over the canonical text,
then the canonical spans are mapped back to the original text, exactly the
pattern `run_pass` uses. So tsheg, Unicode normalization form and stack order
never cause a miss, and every reported span indexes the original text.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass

from boortho.canonical import CanonicalText
from boortho.lexicon import REPLACEMENT_TYPES, LexiconPath, lexicons_for, load_lexicon
from boortho.lookup import LookupMatch
from boortho.matching import Matcher


@dataclass(frozen=True)
class TextMatch(LookupMatch):
    """One lexicon's recognition of a form at a place in a whole text.

    It extends `LookupMatch` (the single-form recognition: `replacement_type`,
    `target`, `ambiguous`, `entry`, `reference`, `note`) with where the form
    sits. `[start, end)` is the half-open span in the ORIGINAL text and
    `source` is the form found there, so `source == text[start:end]`.

    `applicable` is whether `normalize` would act on this match. It is always
    True for now; a later single-syllable gate will set it from segmentation,
    and `normalize` will skip matches it leaves False.
    """

    start: int
    end: int
    source: str
    applicable: bool


def find_matches(
    text: str,
    types: str | Iterable[str] = REPLACEMENT_TYPES,
    lexicons: Mapping[str, LexiconPath] | None = None,
    replace: bool = False,
) -> list[TextMatch]:
    """Every in-set span in `text`, in text order, without rewriting it.

    `types`, `lexicons` and `replace` mean exactly what they mean in
    `boortho.normalize` and `boortho.lookup`: `types` are the enabled
    replacement types, or a single type as a string; `lexicons` maps a
    replacement type to a user lexicon file that extends the bundled one (or is
    used alone when `replace` is set). Every user lexicon given is loaded, even
    for a disabled type, so a missing or broken file is always an error.

    Each enabled type's lexicon is scanned over the whole text with the same
    whole-syllable, longest-match, canonicalization-aware behavior as
    `normalize`. A span may be recognized by more than one type; every match is
    returned. The list is ordered by start position in the original text (ties
    keep REPLACEMENT_TYPES order).
    """
    enabled = [types] if isinstance(types, str) else list(types)
    lexicons = dict(lexicons or {})
    for replacement_type in [*enabled, *lexicons]:
        if replacement_type not in REPLACEMENT_TYPES:
            raise ValueError(f"unknown replacement type: {replacement_type!r}")

    canonical = CanonicalText.of(text)
    matches: list[TextMatch] = []
    for replacement_type in REPLACEMENT_TYPES:
        user_path = lexicons.get(replacement_type)
        if replacement_type in enabled:
            matcher = Matcher(
                entry
                for lexicon in lexicons_for(replacement_type, user_path, replace)
                for entry in lexicon.entries
            )
            for match in matcher.find(canonical.text):
                start, end = canonical.original_span(match.start, match.end)
                matches.append(
                    TextMatch(
                        replacement_type=replacement_type,
                        target=match.entry.target,
                        ambiguous=match.entry.ambiguous,
                        entry=match.entry.ref,
                        reference=match.entry.reference,
                        note=match.entry.note,
                        start=start,
                        end=end,
                        source=text[start:end],
                        applicable=True,
                    )
                )
        elif user_path is not None:
            load_lexicon(user_path)
    matches.sort(key=lambda match: match.start)
    return matches
