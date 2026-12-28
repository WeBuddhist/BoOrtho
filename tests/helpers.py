"""Shared helpers for normalization tests."""

import json
import os
from collections import Counter
from pathlib import Path

from boortho import APPLIED, Span, Token, load_bundled_lexicon, normalize
from boortho.canonical import is_syllable_char
from boortho.matching import tokenize

HEADER = "source\ttarget\tambiguous\treference\tnote"


class FakeSegmenter:
    """An in-memory `Segmenter` that returns spans chosen by the caller.

    It proves the `Segmenter` interface is usable by injection, without any
    backend. Pass the word and sentence spans it should return; `text` is
    ignored.
    """

    def __init__(
        self,
        word_spans: list[Span] | None = None,
        sentence_spans: list[Span] | None = None,
    ) -> None:
        self._word_spans = list(word_spans or [])
        self._sentence_spans = list(sentence_spans or [])

    def word_spans(self, text: str) -> list[Span]:
        return list(self._word_spans)

    def sentence_spans(self, text: str) -> list[Span]:
        return list(self._sentence_spans)


class PerSyllableSegmenter:
    """A `Segmenter` that calls every syllable its own word.

    Under it every single-syllable match sits on a word boundary, so the
    single-syllable gate applies every match -- exactly the behavior before the
    gate existed. Tests that are not about the gate inject it to keep the gate a
    transparent, deterministic no-op without pulling in a real backend. Unlike
    `FakeSegmenter`, it reads `text`, so it stays correct across the successive
    texts of a multi-pass `normalize`.
    """

    def word_spans(self, text: str) -> list[Span]:
        return [(s, e) for s, e in tokenize(text) if is_syllable_char(text[s])]

    def sentence_spans(self, text: str) -> list[Span]:
        return [(0, len(text))] if text else []


def write_lexicon(path: Path, *rows: tuple[str, ...]) -> Path:
    """Write a small lexicon TSV. Each row is (source, target[, ambiguous])."""
    lines = [HEADER]
    for row in rows:
        source, target, *rest = row
        ambiguous = rest[0] if rest else "false"
        lines.append(f"{source}\t{target}\t{ambiguous}\t\t")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def normalize_with(tmp_path: Path, text: str, lexicon_rows: dict, **kwargs):
    """Normalize with one small user lexicon per type, used alone.

    `lexicon_rows` maps a replacement type to its rows (see `write_lexicon`).
    Other keyword arguments go to `normalize`. Every result is checked to
    round-trip.
    """
    lexicons = {
        replacement_type: write_lexicon(tmp_path / f"{replacement_type}.tsv", *rows)
        for replacement_type, rows in lexicon_rows.items()
    }
    result = normalize(text, lexicons=lexicons, replace=True, **kwargs)
    assert_round_trip(text, result)
    return result


def assert_round_trip(original: str, result) -> None:
    """Undo the applied records, last first, and check the original comes back.

    Positions in a record point into the original text. The spans of applied
    records are disjoint or nested: a record that builds on earlier
    replacements spans all of them. So once records 1..k are applied, the text
    is the original with each outermost span replaced by what it now reads.
    Tracking how long each outermost span reads after every record places
    record k's span in the text when it is undone.

    A record whose span holds no earlier record must read exactly its target
    there. In a span that holds earlier records (a record that rewrote part
    of an earlier replacement's text), the target can sit anywhere the
    earlier spans' edges allow, so each such place is tried, keeping one from
    which the rest of the undo succeeds.
    """
    applied = [r for r in result.change_log if r.status == APPLIED]
    shared = Counter((r.replacement_type, (r.start, r.end)) for r in applied)
    outermost: dict[tuple[int, int], int] = {}  # span -> length it now reads
    steps = []
    for record in applied:
        span = (record.start, record.end)
        inside = {}
        for (start, end), length in outermost.items():
            if record.start <= start and end <= record.end:
                inside[start, end] = length
            else:
                assert (
                    end <= record.start or record.end <= start
                ), f"record {record.id}: span {span} overlaps span {(start, end)}"
        for inner in inside:
            del outermost[inner]
        before = record.end - record.start
        before += sum(length - (e - s) for (s, e), length in inside.items())
        after = before + len(record.target) - len(record.source)
        outermost[span] = after
        shift = sum(
            length - (e - s)
            for (s, e), length in outermost.items()
            if e <= record.start
        )
        # An edge of the span that is not an edge of an earlier span is the
        # edge of the match itself, so the target must reach it. Unless the
        # span is shared with another record of the same pass: matches of one
        # pass whose spans overlap share the union of their spans.
        joined = shared[record.replacement_type, span] > 1
        flush_start = not joined and record.start not in {s for s, _ in inside}
        flush_end = not joined and record.end not in {e for _, e in inside}
        steps.append((record, record.start + shift, after, flush_start, flush_end))

    failures = []

    def undo(text: str, k: int) -> bool:
        if k < 0:
            if text != original:
                failures.append(f"undoing every record gives {text!r}")
            return text == original
        record, at, length, flush_start, flush_end = steps[k]
        until = at + length
        before, reads, after = text[:at], text[at:until], text[until:]
        places = [
            i
            for i in range(len(reads) - len(record.target) + 1)
            if reads.startswith(record.target, i)
            and (i == 0 or not flush_start)
            and (i + len(record.target) == len(reads) or not flush_end)
        ]
        if not places:
            failures.append(
                f"record {record.id}: expected target {record.target!r} "
                f"in {reads!r} at {at}"
            )
        for i in places:
            rest = reads[i:].removeprefix(record.target)
            if undo(before + reads[:i] + record.source + rest + after, k - 1):
                return True
        return False

    assert undo(result.text, len(steps) - 1), failures[0]


def bundled_row(replacement_type: str, source: str) -> int:
    """The row of the bundled entry for `source`, so tests do not hard-code it."""
    [entry] = [
        e for e in load_bundled_lexicon(replacement_type).entries if e.source == source
    ]
    return entry.row


def normalize_bundled(text: str, types):
    """Normalize with the bundled lexicons, checking the result round-trips."""
    result = normalize(text, types=types)
    assert_round_trip(text, result)
    return result


class RecordedTokenSegmenter:
    """A `TaggedSegmenter` that replays tagged tokens recorded from a real botok.

    The particle engine needs part-of-speech tags, which a span-only fake cannot
    give faithfully. `tests/data/particle_tokens.json` holds, for each text the
    particle tests use, the tokens botok produced (text offsets, pos, chunk
    type). Replaying them keeps those tests offline and deterministic while
    still exercising the engine on real botok tagging.

    To (re)record after adding or changing test texts, run the suite with
    `BOORTHO_RECORD_TOKENS=1` in an environment where botok is installed; any
    text missing from the fixture is tokenized with the real default segmenter
    and the fixture is rewritten.
    """

    PATH = Path(__file__).parent / "data" / "particle_tokens.json"

    def __init__(self) -> None:
        self._data: dict = json.loads(self.PATH.read_text(encoding="utf-8"))

    def tokens(self, text: str) -> list[Token]:
        if text not in self._data:
            if not os.environ.get("BOORTHO_RECORD_TOKENS"):
                raise KeyError(
                    f"no recorded tokens for {text!r}; "
                    "run with BOORTHO_RECORD_TOKENS=1 and botok installed"
                )
            from boortho.segment import resolve_segmenter

            toks = resolve_segmenter().tokens(text)
            self._data[text] = [[t.text, t.start, t.end, t.pos, t.chunk] for t in toks]
            self.PATH.write_text(
                json.dumps(self._data, ensure_ascii=False, indent=0, sort_keys=True) + "\n",
                encoding="utf-8",
            )
        return [Token(*row) for row in self._data[text]]

    def word_spans(self, text: str) -> list[Span]:
        return [(t.start, t.end) for t in self.tokens(text)]

    def sentence_spans(self, text: str) -> list[Span]:
        return [(0, len(text))] if text else []


class RecordedSegmenter(RecordedTokenSegmenter):
    """`RecordedTokenSegmenter`, with botok's real word spans as well.

    A real backend splits an attached particle off for `word_spans` but not for
    `tokens`, so the two are recorded separately, both keyed by text.
    """

    WORDS_PATH = Path(__file__).parent / "data" / "word_spans.json"

    def __init__(self) -> None:
        super().__init__()
        self._words: dict = json.loads(self.WORDS_PATH.read_text(encoding="utf-8"))

    def word_spans(self, text: str) -> list[Span]:
        if text not in self._words:
            if not os.environ.get("BOORTHO_RECORD_TOKENS"):
                raise KeyError(
                    f"no recorded words for {text!r}; "
                    "run with BOORTHO_RECORD_TOKENS=1 and botok installed"
                )
            from boortho.segment import resolve_segmenter

            self._words[text] = resolve_segmenter().word_spans(text)
            self.WORDS_PATH.write_text(
                json.dumps(self._words, ensure_ascii=False, indent=0, sort_keys=True)
                + "\n",
                encoding="utf-8",
            )
        return [(start, end) for start, end in self._words[text]]


def fix(text: str, groups=None, protect: bool = False):
    """Run the particle engine on `text` with the recorded-token segmenter."""
    from boortho.particles import apply_particles

    return apply_particles(text, RecordedTokenSegmenter(), groups, protect)


def fixed(text: str, groups=None) -> str:
    return fix(text, groups).text


def edits(text: str, groups=None):
    from boortho.particles import particle_edits

    return particle_edits(text, RecordedTokenSegmenter(), groups)
