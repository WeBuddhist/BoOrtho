"""Syllable matching: whole syllables only, left to right, longest entry first.

Text is split into tokens. A syllable token is a maximal run of Tibetan
syllable characters; every other character (tsheg, shad, space, newline,
anything non-Tibetan) is a token of its own. A lexicon source is tokenized
the same way, so an entry can only ever match a run of whole tokens, and
the tsheg between the syllables of a multi-syllable entry must be there.
"""

from __future__ import annotations

from collections.abc import Callable, Collection, Iterable, Sequence
from dataclasses import dataclass, replace
from typing import Protocol

from boortho.canonical import (
    NON_BREAKING_TSHEG,
    TSHEG,
    canonicalize,
    is_syllable_char,
    syllable_spans,
)
from boortho.lexicon import Entry
from boortho.lexicon_format import strip_tsheg
from boortho.segment import Segmenter, default_segmenter
from boortho.syllables import is_open

# Particles written onto a syllable that ends in a vowel. ས and ར are only
# looked for after a form of several syllables: on a single one they make
# another word too easily (ཆུ, ཆུས, ཆུར).
ATTACHED = ("འི", "འིའོ", "འོ", "འང", "འམ")
ATTACHED_TO_LONG_FORMS = ("ས", "ར")


def tokenize(text: str) -> list[tuple[int, int]]:
    """(start, end) of each token in `text`."""
    return syllable_spans(text, is_syllable_char)


def is_single_syllable(source: str) -> bool:
    """Whether `source` tokenizes to exactly one syllable.

    It uses the same tokenization as matching -- a syllable token is a maximal
    run of syllable characters, every other character a token of its own -- so
    a form is a single syllable when, canonicalized, it holds exactly one
    syllable token (whatever non-syllable characters sit around it). A match's
    `source` and the entry that recognized it share this count, since the match
    is a run of whole tokens equal to the entry's canonical tokens.
    """
    form = canonicalize(source)
    return sum(1 for s, _ in tokenize(form) if is_syllable_char(form[s])) == 1


@dataclass(frozen=True)
class CanonicalMatch:
    """An entry matched in the canonical text.

    [start, end) are offsets into the canonical text the matcher scanned, not
    into the text being normalized; a pass maps them back (see `boortho.passes`).
    """

    start: int
    end: int
    entry: Entry


class Matcher:
    """Entries keyed by their canonical source tokens.

    Entries are given lowest precedence first: on a clash of canonical
    source, the later entry wins. An entry whose id is in `disabled` is left
    out, as if its lexicon did not have it.

    An entry whose source and target both end in a vowel (or in a silent འ) is also recognized with
    a particle attached (ཕུང་བོ → ཕུང་པོ, so ཕུང་བོའི → ཕུང་པོའི), unless an entry
    for that very form says otherwise.
    """

    def __init__(
        self, entries: Iterable[Entry], disabled: Collection[str] = ()
    ) -> None:
        self._entries: dict[tuple[str, ...], Entry] = {}
        self._has_single_syllable = False
        for entry in entries:
            if entry.id in disabled:
                continue
            form = canonicalize(entry.source)
            spans = tokenize(form)
            key = tuple(form[s:e] for s, e in spans)
            self._entries[key] = entry
            if sum(1 for s, _ in spans if is_syllable_char(form[s])) == 1:
                self._has_single_syllable = True
        for key, entry in list(self._entries.items()):
            for particle in _attachable(key, entry):
                attached = replace(
                    entry,
                    source=entry.source + particle,
                    target=_open_form(entry.target) + particle,
                )
                self._entries.setdefault((*key[:-1], key[-1] + particle), attached)
        lengths: dict[str, set[int]] = {}
        for key in self._entries:
            lengths.setdefault(key[0], set()).add(len(key))
        # For each first token, the token counts to try, longest first.
        self._lengths = {
            first: sorted(counts, reverse=True) for first, counts in lengths.items()
        }

    @property
    def has_single_syllable(self) -> bool:
        """Whether any entry's source is a single syllable.

        This is what makes the single-syllable gate necessary: a matcher with no
        single-syllable entry can never gate anything out, so its callers need
        no segmenter at all.
        """
        return self._has_single_syllable

    def entry_for(self, form: str) -> Entry | None:
        """The entry whose canonical source tokens are exactly `form`'s, or None.

        Unlike `find`, this recognizes `form` as a whole rather than a span
        within a text, so a form is in the set only when it matches an entry
        end to end. A trailing tsheg on `form` is not significant, just as it
        is not on a lexicon source.
        """
        canonical = canonicalize(strip_tsheg(form))
        key = tuple(canonical[s:e] for s, e in tokenize(canonical))
        return self._entries.get(key)

    def find(self, text: str) -> list[CanonicalMatch]:
        """Scan canonical `text` left to right; the longest match wins."""
        spans = tokenize(text)
        tokens = [text[s:e] for s, e in spans]
        matches = []
        i = 0
        while i < len(tokens):
            for count in self._lengths.get(tokens[i], ()):
                after = i + count
                if after > len(tokens):
                    continue  # a truncated slice must not match a shorter entry
                entry = self._entries.get(tuple(tokens[i:after]))
                if entry is not None:
                    matches.append(
                        CanonicalMatch(spans[i][0], spans[after - 1][1], entry)
                    )
                    i = after
                    break
            else:
                i += 1
        return matches


def _attachable(key: tuple[str, ...], entry: Entry) -> tuple[str, ...]:
    """The particles `entry` is also recognized with."""
    target = canonicalize(entry.target)
    start, end = tokenize(target)[-1]
    if not is_open(key[-1]) or not is_open(_open_form(target[start:end])):
        return ()
    return ATTACHED if len(key) == 1 else ATTACHED + ATTACHED_TO_LONG_FORMS


def _open_form(form: str) -> str:
    """`form` as a particle is attached to it: without the final འ that only marks
    where its vowel is (ནམ་མཁའ, ནམ་མཁའི)."""
    return form.removesuffix("འ")


def segmenter_provider(
    segmenter: Segmenter | None,
) -> Callable[[], Segmenter]:
    """A zero-arg source of the segmenter the gate should use.

    An injected `segmenter` is returned as given. With none injected, the
    default backend is resolved on first call via `default_segmenter` (itself
    cached, so it is built at most once), which raises
    `SegmenterUnavailableError` if no backend is installed. The gate calls this
    only when a segmenter is actually needed, so passing nothing is free until
    a single-syllable entry forces the issue.
    """
    if segmenter is None:
        return default_segmenter
    return lambda: segmenter


class GatedMatch(Protocol):
    """What the gate needs of a match: where it sits and what was found there.

    The members are read-only, so a frozen dataclass (`EntryMatch`) satisfies
    the protocol.
    """

    @property
    def start(self) -> int: ...

    @property
    def end(self) -> int: ...

    @property
    def source(self) -> str: ...


def gate(
    matches: Sequence[GatedMatch],
    text: str,
    needed: bool,
    segmenter: Callable[[], Segmenter],
) -> list[bool]:
    """Whether each match may be applied, under the single-syllable gate.

    The rule: a single-syllable match is applicable only when its span is
    exactly one whole segmented word -- both edges coincide with a word
    boundary. A multi-syllable match is always applicable.

    `matches` each carry their `[start, end)` span into `text` and the `source`
    found there, in the same order as the returned flags. `needed` says whether
    a gate is required at all: it is true only when an enabled lexicon holds a
    single-syllable entry. When it is false, every match is applicable and no
    segmenter is touched.

    `segmenter` is called -- at most once -- only when the gate is needed, to
    obtain the backend; it may raise `SegmenterUnavailableError`, which is left
    to propagate so a needed-but-missing segmenter fails loudly rather than
    letting a lone syllable be rewritten unchecked. Segmentation itself runs
    only when there is a single-syllable match to decide.
    """
    if not needed:
        return [True] * len(matches)
    backend = segmenter()
    single = [is_single_syllable(match.source) for match in matches]
    if not any(single):
        return [True] * len(matches)
    # Real segmenters return a word with its trailing tsheg (དགུང་) while a
    # match is the bare syllable (དགུང), so compare spans without that tsheg.
    words = {_without_trailing_tsheg(text, span) for span in backend.word_spans(text)}
    return [
        (
            (_without_trailing_tsheg(text, (match.start, match.end)) in words)
            if is_single
            else True
        )
        for match, is_single in zip(matches, single)
    ]


def _without_trailing_tsheg(text: str, span: Sequence[int]) -> tuple[int, int]:
    """`span` with one trailing tsheg dropped, if the span is more than it."""
    start, end = span
    if end - start > 1 and text[end - 1] in (TSHEG, NON_BREAKING_TSHEG):
        end -= 1
    return start, end
