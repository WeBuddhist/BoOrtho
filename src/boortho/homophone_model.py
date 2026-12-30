"""The model behind the homophone pass, on a CPU.

Two models judge together, both trained on BoCorpus:

- one that writes a syllable from its sound and its neighbours. It reads 256
  syllables at a time, with every eighth one hidden, so in eight readings each
  syllable is judged without being seen;
- a KenLM language model, on the four syllables before and after.

A spelling's score is log10 p of the first plus half that of the second. What
the sounds are comes with the model, as a table of the spellings it knows. A
syllable outside that table is never judged.

This needs `pip install "boortho[homophones]"`. Nothing here is imported until
the homophone pass runs.
"""

from __future__ import annotations

import json
import os
from collections.abc import Sequence
from functools import lru_cache
from pathlib import Path
from typing import TYPE_CHECKING, Any

from boortho.canonical import canonicalize
from boortho.homophones import Judgement, Preferred

if TYPE_CHECKING:
    import numpy as np

SPELLING_MODEL = "BDRC/Bo-Sounds-to-Spelling@027c205de3e365fd5d930f960ca8bf22e44befa2"
LANGUAGE_MODEL = "BDRC/BoKenlm-syl-heldout@e1e9e1052e9f2a89e403c9946149a3d47445f02e"

KENLM_WEIGHT = 0.5
KENLM_REACH = 4  # syllables on each side
EVERY = 8  # one syllable in eight is hidden at a time
OVERLAP = 32  # syllables a window shares with the next, so that each has context
_NEVER = -1e9


class HomophoneModelUnavailable(ImportError):
    """The libraries the homophone pass needs are not installed."""


@lru_cache(maxsize=2)
def load(
    spelling: str | os.PathLike[str] = SPELLING_MODEL,
    language: str | os.PathLike[str] = LANGUAGE_MODEL,
) -> HomophoneModel:
    """The two models, each from a local directory or from Hugging Face
    (`repo` or `repo@revision`), where they are downloaded once."""
    try:
        import kenlm
        import onnxruntime
    except ImportError as error:
        raise HomophoneModelUnavailable(
            "the homophone pass needs its models' libraries: "
            'pip install "boortho[homophones]"'
        ) from error
    directory = _directory(spelling)
    session = onnxruntime.InferenceSession(
        str(directory / "model.int8.onnx"), providers=["CPUExecutionProvider"]
    )
    config = kenlm.Config()
    config.load_method = kenlm.LoadMethod.LAZY  # mapped, not read into memory
    language_model = kenlm.Model(str(_directory(language) / "model.binary"), config)
    return HomophoneModel(
        session,
        language_model,
        (directory / "spellings.tsv").read_text(encoding="utf-8"),
        json.loads((directory / "config.json").read_text(encoding="utf-8")),
    )


def _directory(where: str | os.PathLike[str]) -> Path:
    if Path(where).is_dir():
        return Path(where)
    from huggingface_hub import snapshot_download

    repo, _, revision = str(where).partition("@")
    wanted = ["model.int8.onnx", "model.binary", "spellings.tsv", "config.json"]
    return Path(
        snapshot_download(repo, revision=revision or None, allow_patterns=wanted)
    )


class HomophoneModel:
    """A `boortho.homophones.SpellingModel`.

    `session` runs the sounds-to-spelling model and `language_model` is a KenLM
    model. `spellings` is the table that comes with the first: one line for each
    spelling, in the order the model numbers them, with its count in the training
    texts, its close sound and its exact sound (0: none).
    """

    def __init__(
        self, session: Any, language_model: Any, spellings: str, config: dict[str, int]
    ) -> None:
        import numpy as np

        self._session = session
        self._lm = language_model
        self._window = config["window"]
        self._hidden = config["hidden"]
        self._unknown = config["unknown"]
        self._not_told = config["exact_not_told"]
        rows = [line.split("\t") for line in spellings.splitlines()[1:]]
        self.spellings = [row[0] for row in rows]
        self.counts = [int(row[1]) for row in rows]
        self._close = np.array([int(row[2]) for row in rows], dtype=np.int64)
        self.exact_sounds = np.array([int(row[3]) for row in rows], dtype=np.int64)
        self._ids: dict[str, int] = {}
        for i, spelling in enumerate(self.spellings):
            self._ids.setdefault(canonicalize(spelling), i)
        # For each close sound, its spellings, the most frequent ones first.
        most = config["candidates"]
        self._candidates = np.zeros((self._close.max() + 1, most), dtype=np.int64)
        filled = [0] * len(self._candidates)
        for i, sound in enumerate(self._close):
            if sound and filled[sound] < most:
                self._candidates[sound, filled[sound]] = i
                filled[sound] += 1

    def number_of(self, syllable: str) -> int:
        """The number of a spelling in the table, 0 if it is not there."""
        return self._ids.get(canonicalize(syllable), 0)

    def judge(self, syllables: Sequence[str], close: bool) -> list[Judgement]:
        import numpy as np

        ids = np.array([self._ids.get(s, self._unknown) for s in syllables], np.int64)
        words = [
            self.spellings[i] if i != self._unknown else s
            for i, s in zip(ids, syllables)
        ]
        same: dict[int, Preferred] = {}
        near: dict[int, Preferred] = {}
        for first, start, end, last in self._windows(len(ids)):
            window = ids[first:last]
            asked = np.arange(start - first, end - first)
            asked = asked[self.exact_sounds[window[asked]] > 0]
            same.update(self._preferred(words, window, first, asked, exact=True))
            if close:
                near.update(self._preferred(words, window, first, asked, exact=False))
        return [Judgement(same.get(i), near.get(i)) for i in range(len(ids))]

    def _windows(self, length: int) -> list[tuple[int, int, int, int]]:
        """(first, start, end, last): read [first, last), judge [start, end)."""
        windows = []
        start = 0
        while start < length:
            first = max(0, min(start - OVERLAP, length - self._window))
            last = min(length, first + self._window)
            end = last if last == length else last - OVERLAP
            windows.append((first, start, end, last))
            start = end
        return windows

    def _preferred(
        self,
        words: list[str],
        window: np.ndarray,
        first: int,
        asked: np.ndarray,
        exact: bool,
    ) -> dict[int, Preferred]:
        """What is preferred to the syllables at `asked` in `window`, by their
        place in the whole text. `exact` compares the spellings that sound exactly
        the same; otherwise only those with a close, different sound are kept."""
        import numpy as np

        if not len(asked):
            return {}
        candidates, scores = self._spelling_scores(window, asked, exact)
        written = window[asked]
        same_sound = (
            self.exact_sounds[candidates] == self.exact_sounds[written][:, None]
        )
        possible = (candidates > 0) & (same_sound if exact else True)
        found = {}
        for row, position in enumerate(asked):
            slots = np.flatnonzero(possible[row])
            here = np.flatnonzero(candidates[row, slots] == written[row])
            if len(slots) < 2 or not len(here):
                continue
            total = scores[row, slots] + KENLM_WEIGHT * self._fits(
                words, first + position, candidates[row, slots]
            )
            best = int(total.argmax())
            margin = float(total[best] - total[here[0]])
            if margin > 0 and (exact or not same_sound[row, slots[best]]):
                spelling = self.spellings[candidates[row, slots[best]]]
                found[int(first + position)] = Preferred(spelling, margin)
        return found

    def _spelling_scores(
        self, window: np.ndarray, asked: np.ndarray, exact: bool
    ) -> tuple[np.ndarray, np.ndarray]:
        """The candidate spellings of each syllable asked, and their log10 scores."""
        import numpy as np

        groups = [asked[asked % EVERY == k] for k in range(EVERY)]
        groups = [group for group in groups if len(group)]
        shape = (len(groups), len(window))
        spelling = np.broadcast_to(window, shape).copy()
        exact_sound = np.broadcast_to(self.exact_sounds[window], shape).copy()
        for row, group in enumerate(groups):
            spelling[row, group] = self._hidden
            if not exact:
                exact_sound[row, group] = self._not_told
        rows = np.concatenate([np.full(len(g), i) for i, g in enumerate(groups)])
        positions = np.concatenate(groups)
        candidates = self._candidates[self._close[window[positions]]]
        [logits] = self._session.run(
            None,
            {
                "spelling": spelling,
                "close": np.broadcast_to(self._close[window], shape).copy(),
                "exact": exact_sound,
                "present": np.ones(shape, dtype=bool),
                "row": rows.astype(np.int64),
                "position": positions.astype(np.int64),
                "candidates": candidates,
            },
        )
        # Only differences between candidates are used, so logits do as they are.
        order = np.argsort(positions)
        logits = np.where(candidates > 0, logits, _NEVER)
        return candidates[order], logits[order] / np.log(10)

    def _fits(self, words: list[str], at: int, candidates: np.ndarray) -> np.ndarray:
        """KenLM's log10 p of the words around `at`, with each candidate there."""
        import numpy as np

        before = words[max(0, at - KENLM_REACH) : at]
        after = words[at + 1 : at + 1 + KENLM_REACH]
        return np.array(
            [
                self._lm.score(
                    " ".join([*before, self.spellings[i], *after]),
                    bos=False,
                    eos=False,
                )
                for i in candidates
            ]
        )
