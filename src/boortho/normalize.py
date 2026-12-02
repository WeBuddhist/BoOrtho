"""The public normalization function."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass

from boortho.changelog import APPLIED, ChangeRecord, EntryRef
from boortho.lexicon import (
    REPLACEMENT_TYPES,
    LexiconPath,
    lexicons_for,
    load_lexicon,
)
from boortho.matching import Matcher
from boortho.origins import Edit, OriginMap
from boortho.passes import run_pass


@dataclass(frozen=True)
class NormalizationResult:
    text: str
    change_log: list[ChangeRecord]


def normalize(
    text: str,
    types: str | Iterable[str] = REPLACEMENT_TYPES,
    lexicons: Mapping[str, LexiconPath] | None = None,
    replace: bool = False,
) -> NormalizationResult:
    """Normalize a Tibetan text.

    `types` are the enabled replacement types, or a single type as a string.
    `lexicons` maps a replacement type to a user lexicon file, which extends
    the bundled lexicon (the user's entry wins on a clash of source), or is
    used alone when `replace` is set.

    Each enabled type runs as one pass, in the fixed order of
    REPLACEMENT_TYPES, on the previous pass's output. Every change-log record
    points into the original text; a record that rewrites text an earlier
    replacement produced builds on it (see `boortho.origins`).

    Every user lexicon given is loaded, even for a disabled type, so a missing
    or broken file is always an error.
    """
    enabled = [types] if isinstance(types, str) else list(types)
    lexicons = dict(lexicons or {})
    for replacement_type in [*enabled, *lexicons]:
        if replacement_type not in REPLACEMENT_TYPES:
            raise ValueError(f"unknown replacement type: {replacement_type!r}")

    matchers: dict[str, Matcher] = {}  # in pass order
    for replacement_type in REPLACEMENT_TYPES:
        user_path = lexicons.get(replacement_type)
        if replacement_type in enabled:
            matchers[replacement_type] = Matcher(
                entry
                for lexicon in lexicons_for(replacement_type, user_path, replace)
                for entry in lexicon.entries
            )
        elif user_path is not None:
            load_lexicon(user_path)

    change_log: list[ChangeRecord] = []
    origins = OriginMap(len(text))
    for replacement_type, matcher in matchers.items():
        result = run_pass(text, matcher)
        first_id = len(change_log) + 1
        edits = [
            Edit(
                match.start,
                match.end,
                len(match.entry.target) if match.status == APPLIED else None,
                first_id + i,
            )
            for i, match in enumerate(result.matches)
        ]
        for edit, match, origin in zip(edits, result.matches, origins.apply(edits)):
            change_log.append(
                ChangeRecord(
                    id=edit.record_id,
                    start=origin.start,
                    end=origin.end,
                    source=match.source,
                    target=match.entry.target,
                    replacement_type=replacement_type,
                    entry=EntryRef(match.entry.lexicon, match.entry.row),
                    status=match.status,
                    builds_on=origin.builds_on,
                )
            )
        text = result.text
    return NormalizationResult(text, change_log)
