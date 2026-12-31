"""An index of the passages of a corpus, for the parallel pass.

    build_index(texts, "my-index")      # once, from any corpus
    PassageIndex("my-index")            # what the parallel pass reads

It needs `pip install "boortho[parallels]"`.

A passage is seven syllables in a row. For each of the five in the middle, the
index has what the other six are (as one number, a hash) and which syllables stand
there, with how many texts have each. A place is so looked up five times, with one to
five syllables before it and the rest after. A mistake can be found even when there
is another one near it, but not right next to it.

Most passages of a corpus are in one text only and say nothing, so an index keeps
those where some reading is in several. It is a directory:

    index.json      what the index was made from, in numbers
    syllables.txt   the readings, one a line
    keys.bin        for each passage and reading: the passage (sorted),
    readings.bin    the reading, as a line of syllables.txt,
    texts.bin       and the number of texts

It does not hold the texts, but someone who has a passage can find out whether they
do. The index of a private corpus is private too.
"""

from __future__ import annotations

import json
import os
import re
import tempfile
from collections.abc import Iterable, Sequence
from functools import lru_cache
from hashlib import blake2b
from pathlib import Path
from typing import Any

from boortho.canonical import canonicalize, is_syllable_char
from boortho.model_files import ModelUnavailable
from boortho.parallels import MIN_TEXTS, without_emphasis

FORMAT = 1
WINDOW = 7
GAPS = range(1, WINDOW - 1)  # the places in a window that are looked at

_BATCH = 2_000_000  # syllables read before the disk is written to
_PARTS = 256  # files the passages are sorted in, one after the other
_PRIME = 0x9E3779B97F4A7C15
_SYLLABLE = re.compile(
    "[" + "".join(c for c in map(chr, range(0x0F00, 0x1000)) if is_syllable_char(c)) + "]+"
)


def _numpy() -> Any:
    try:
        import numpy
    except ImportError as error:
        raise ModelUnavailable(
            'an index of passages needs numpy: pip install "boortho[parallels]"'
        ) from error
    return numpy


@lru_cache(maxsize=1 << 16)
def _hash(syllable: str) -> int:
    return int.from_bytes(blake2b(syllable.encode(), digest_size=8).digest(), "little")


def _passages(hashes: Any, gap: int) -> Any:
    """The number of each window of `hashes`, without the syllable at `gap`."""
    np = _numpy()
    count = len(hashes) - WINDOW + 1
    keys = np.full(count, gap, "<u8")
    for i in range(WINDOW):
        if i != gap:
            keys ^= hashes[i : i + count]
            keys *= np.uint64(_PRIME)
            keys ^= keys >> np.uint64(32)
    return keys


class PassageIndex:
    """A `boortho.parallels.Passages` that reads the index in `directory`. The files
    are mapped, not read into memory."""

    def __init__(self, directory: str | os.PathLike[str]) -> None:
        np = _numpy()
        where = Path(directory)
        try:
            self.about = json.loads((where / "index.json").read_text("utf-8"))
        except FileNotFoundError:
            raise FileNotFoundError(
                f"no index of passages in {str(where)!r}: make one with `boortho index`"
            ) from None
        if self.about.get("format") != FORMAT:
            raise ValueError(
                f"the index in {str(where)!r} was made by another version of BoOrtho: "
                "make it again"
            )
        self._syllables = (where / "syllables.txt").read_text("utf-8").split("\n")
        self._keys = np.memmap(where / "keys.bin", "<u8", "r")
        self._readings = np.memmap(where / "readings.bin", "<u4", "r")
        self._texts = np.memmap(where / "texts.bin", "<u4", "r")

    def found(self, syllables: Sequence[str]) -> list[dict[str, int]]:
        """What the corpus has in the place of each of `syllables`. When several of
        the passages around a place are known, the highest count is given."""
        np = _numpy()
        found: list[dict[str, int]] = [{} for _ in syllables]
        if len(syllables) < WINDOW:
            return found
        hashes = np.array([_hash(s) for s in syllables], "<u8")
        for gap in GAPS:
            keys = _passages(hashes, gap)
            order = np.argsort(keys)  # so that the index is read from start to end
            starts = np.searchsorted(self._keys, keys[order], "left")
            ends = np.searchsorted(self._keys, keys[order], "right")
            for i in np.flatnonzero(ends > starts):
                place = found[order[i] + gap]
                rows = slice(starts[i], ends[i])
                for reading, texts in zip(
                    self._readings[rows].tolist(), self._texts[rows].tolist()
                ):
                    syllable = self._syllables[reading]
                    place[syllable] = max(texts, place.get(syllable, 0))
        return found


def build_index(
    texts: Iterable[str],
    directory: str | os.PathLike[str],
    min_texts: int = MIN_TEXTS,
) -> dict[str, int]:
    """Index `texts` into `directory`, and return its numbers.

    Each text should be a whole work, or a whole volume: a reading counts once for
    each text that has it, however often it does. Only passages with a reading
    that `min_texts` texts have are kept.

    The texts are read one at a time. Sorting them takes 80 bytes of disk for each
    syllable of the corpus, in `directory`, until the index is written.
    """
    np = _numpy()
    where = Path(directory)
    if (where / "index.json").exists():
        raise FileExistsError(f"there is already an index in {str(where)!r}")
    where.mkdir(parents=True, exist_ok=True)
    row = np.dtype([("key", "<u8"), ("reading", "<u4"), ("text", "<u4")])
    vocabulary = _Vocabulary()
    counts = {"texts": 0, "syllables": 0, "passages": 0}

    with tempfile.TemporaryDirectory(prefix="sorting-", dir=where) as temporary:
        parts = [Path(temporary) / f"{i:03}" for i in range(_PARTS)]
        batch: list[Any] = []
        waiting = 0

        def write() -> None:
            readings = np.concatenate(batch)
            sizes = [len(x) for x in batch]
            first = counts["texts"] - len(batch)
            owner = np.repeat(np.arange(first, counts["texts"], dtype="<u4"), sizes)
            _spill(readings, owner, vocabulary.hashes(), parts, row)

        for text in texts:
            readings = vocabulary.read(text)
            counts["texts"] += 1
            counts["syllables"] += len(readings)
            batch.append(readings)
            waiting += len(readings)
            if waiting >= _BATCH:
                write()
                batch, waiting = [], 0
        if batch:
            write()

        used = np.zeros(len(vocabulary.syllables), bool)
        names = ("keys.bin", "readings.bin", "texts.bin")
        with (
            open(where / names[0], "wb") as keys_file,
            open(where / names[1], "wb") as readings_file,
            open(where / names[2], "wb") as texts_file,
        ):
            for part in parts:
                if not part.exists():
                    continue
                keys, readings, numbers = _count(np.fromfile(part, row), min_texts)
                part.unlink()
                used[readings] = True
                keys.tofile(keys_file)
                readings.tofile(readings_file)
                numbers.tofile(texts_file)
                counts["passages"] += len(np.unique(keys))

    if not counts["passages"]:
        for name in names:
            (where / name).unlink()
        raise ValueError(
            f"no passage of this corpus is in {min_texts} texts: there is nothing to "
            "compare with. Is each text given on its own?"
        )
    # Only the readings that were kept are named, so they are numbered again.
    lines = np.cumsum(used, dtype="<u4") - np.uint32(1)
    lines[np.fromfile(where / names[1], "<u4")].astype("<u4").tofile(where / names[1])
    kept = [vocabulary.syllables[i] for i in np.flatnonzero(used)]
    (where / "syllables.txt").write_text("\n".join(kept), "utf-8", newline="\n")
    about = {"format": FORMAT, "min_texts": min_texts, **counts}
    (where / "index.json").write_text(json.dumps(about, indent=2) + "\n", "utf-8")
    return counts


class _Vocabulary:
    """The syllables of a corpus, numbered as they come."""

    def __init__(self) -> None:
        self.syllables: list[str] = []
        self._hashes: list[int] = []
        numbers: dict[str, int] = {}
        vocabulary = self

        class Written(dict[str, int]):
            """The number of a syllable as a text writes it."""

            def __missing__(self, written: str) -> int:
                syllable = without_emphasis(canonicalize(written))
                number = numbers.get(syllable)
                if number is None:
                    number = numbers[syllable] = len(numbers)
                    vocabulary.syllables.append(syllable)
                    vocabulary._hashes.append(_hash(syllable))
                self[written] = number
                return number

        self._written = Written()

    def read(self, text: str) -> Any:
        """The numbers of the syllables of `text`."""
        written = map(self._written.__getitem__, _SYLLABLE.findall(text))
        return _numpy().fromiter(written, "<u4")

    def hashes(self) -> Any:
        return _numpy().array(self._hashes, "<u8")


def _spill(readings: Any, owner: Any, hashes: Any, parts: Sequence[Path], row: Any) -> None:
    """Write every passage of `readings` to the file its number belongs in."""
    np = _numpy()
    count = len(readings) - WINDOW + 1
    if count <= 0:
        return
    whole = owner[:count] == owner[WINDOW - 1 :]  # not across two texts
    hashed = hashes[readings]
    for gap in GAPS:
        rows = np.empty(int(whole.sum()), row)
        rows["key"] = _passages(hashed, gap)[whole]
        rows["reading"] = readings[gap : gap + count][whole]
        rows["text"] = owner[:count][whole]
        part = (rows["key"] >> np.uint64(56)).astype("u1")
        rows = rows[np.argsort(part, kind="stable")]
        ends = np.cumsum(np.bincount(part, minlength=_PARTS))
        for path, start, end in zip(parts, [0, *ends[:-1]], ends):
            if end > start:
                with open(path, "ab") as f:
                    rows[start:end].tofile(f)


def _count(rows: Any, min_texts: int) -> tuple[Any, Any, Any]:
    """The passages and readings of `rows`, with the number of texts of each, where
    a reading of the passage is in `min_texts` texts."""
    np = _numpy()
    rows = rows[np.argsort(rows["key"])]
    if min_texts > 1:  # most passages are there once: drop them before the long sort
        same = rows["key"][1:] == rows["key"][:-1]
        rows = rows[np.append(same, False) | np.insert(same, 0, False)]
    rows = rows[np.lexsort((rows["text"], rows["reading"], rows["key"]))]
    keys, readings, texts = rows["key"], rows["reading"], rows["text"]
    new_key = np.ones(len(rows), bool)
    new_key[1:] = keys[1:] != keys[:-1]
    new_reading = new_key.copy()
    new_reading[1:] |= readings[1:] != readings[:-1]
    new_text = new_reading.copy()
    new_text[1:] |= texts[1:] != texts[:-1]
    if not len(rows):
        return keys, readings, texts
    numbers = np.add.reduceat(new_text.astype("<u4"), np.flatnonzero(new_reading))
    firsts = np.flatnonzero(new_key[new_reading])  # of each passage, among readings
    most = np.maximum.reduceat(numbers, firsts)
    sizes = np.diff(np.append(firsts, len(numbers)))
    kept = np.repeat(most >= min_texts, sizes)
    return keys[new_reading][kept], readings[new_reading][kept], numbers[kept].astype("<u4")
