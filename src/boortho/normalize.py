"""The public normalization function."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass

from boortho.changelog import ChangeRecord
from boortho.lexicon import REPLACEMENT_TYPES, LexiconPath, lexicons_for, load_lexicon
from boortho.matching import Matcher, segmenter_provider
from boortho.origins import OriginMap
from boortho.passes import run_pass
from boortho.segment import Segmenter


@dataclass(frozen=True)
class NormalizationResult:
    text: str
    change_log: list[ChangeRecord]


def normalize(
    text: str,
    types: str | Iterable[str] = REPLACEMENT_TYPES,
    lexicons: Mapping[str, LexiconPath] | None = None,
    replace: bool = False,
    segmenter: Segmenter | None = None,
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

    A single-syllable source form is only applied where it stands as a whole
    segmented word; where it falls inside a longer word it is skipped silently,
    leaving no change-log record (see `boortho.matching.gate`). `segmenter` is
    the word segmenter this gate uses; when it is omitted and the gate is
    actually needed -- an enabled lexicon holds a single-syllable entry -- the
    default backend is built once via `default_segmenter`, which raises
    `SegmenterUnavailableError` if none is installed. When no enabled entry is
    single-syllable, no segmenter is built.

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

    provider = segmenter_provider(segmenter)

    change_log: list[ChangeRecord] = []
    origins = OriginMap(len(text))
    for replacement_type, matcher in matchers.items():
        result = run_pass(text, matcher, provider)
        first_id = len(change_log) + 1
        edits = [match.edit(first_id + i) for i, match in enumerate(result.matches)]
        for edit, match, origin in zip(edits, result.matches, origins.apply(edits)):
            change_log.append(
                match.change_record(edit.record_id, origin, replacement_type)
            )
        text = result.text
    return NormalizationResult(text, change_log)
