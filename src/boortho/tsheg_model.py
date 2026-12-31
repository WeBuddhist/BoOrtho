"""The model behind the tsheg pass, on a CPU.

Two models judge together, both trained on BoCorpus:

- a small recurrent network that reads the letters of a text both ways, with the
  tshegs as they are written, some of them wrong. It says before which letters a
  tsheg goes. It was trained on good texts in which tshegs were lost and added;
- a KenLM language model, on the four syllables before and after. It is only
  asked where the first one has some doubt about what is written.

The score is log10 of the odds the first gives, plus 0.6 times what the second
gains by the change.

This needs `pip install "boortho[tshegs]"`. Nothing here is imported until the
tsheg pass runs.
"""

from __future__ import annotations

import json
import math
import os
from collections.abc import Sequence
from functools import lru_cache
from typing import TYPE_CHECKING, Any

from boortho.model_files import (
    LANGUAGE_MODEL,
    ModelUnavailable,
    directory,
    load_kenlm,
    load_onnx,
)
from boortho.tshegs import A_TSHEG, ANOTHER_MARK, NOTHING

if TYPE_CHECKING:
    import numpy as np

TSHEG_MODEL = "BDRC/Bo-Tsheg-Tagger@3b7c2b4d301382ef80768376b0f259d4bf1b3844"

KENLM_WEIGHT = 0.6
KENLM_REACH = 4  # syllables on each side
DOUBT = -2.0  # KenLM is asked when a change scores more than this (log10)
WINDOW = 2000  # letters read at a time
OVERLAP = 60  # letters read again, so that each one has context
BATCH = 16
_UNKNOWN = 1
_PADDING_MARK = 3


class TshegModelUnavailable(ModelUnavailable):
    """The libraries the tsheg pass needs are not installed."""


@lru_cache(maxsize=2)
def load(
    tagger: str | os.PathLike[str] = TSHEG_MODEL,
    language: str | os.PathLike[str] = LANGUAGE_MODEL,
) -> LetterTshegModel:
    """The two models, each from a local directory or from Hugging Face
    (`repo` or `repo@revision`), where they are downloaded once."""
    try:
        where = directory(tagger, ["model.onnx", "config.json"])
        session = load_onnx(where / "model.onnx")
        language_model = load_kenlm(language)
    except ImportError as error:
        raise TshegModelUnavailable(
            'the tsheg pass needs its models\' libraries: pip install "boortho[tshegs]"'
        ) from error
    config = json.loads((where / "config.json").read_text(encoding="utf-8"))
    return LetterTshegModel(session, language_model, config["letters"])


class LetterTshegModel:
    """A `boortho.tshegs.TshegModel`.

    `session` runs the network and `language_model` is a KenLM model. `letters`
    are the letters the network knows, in the order it numbers them, from 2.
    """

    def __init__(self, session: Any, language_model: Any, letters: str) -> None:
        self._session = session
        self._lm = language_model
        self._ids = {letter: i for i, letter in enumerate(letters, start=2)}

    def judge(self, letters: str, marks: Sequence[int]) -> list[float]:
        scores = [float(x) / math.log(10) for x in self._odds(letters, marks)]
        for i in range(1, len(letters)):
            if marks[i] == ANOTHER_MARK:
                continue
            change = 1 if marks[i] == NOTHING else -1
            if change * scores[i] > DOUBT:
                scores[i] += change * KENLM_WEIGHT * self._gain(letters, marks, i)
        return scores

    def _odds(self, letters: str, marks: Sequence[int]) -> np.ndarray:
        """The network's log odds of a tsheg before each letter."""
        import numpy as np

        ids = np.array([self._ids.get(c, _UNKNOWN) for c in letters], np.int64)
        written = np.array(marks, np.int64)
        odds = np.zeros(len(ids), np.float32)
        starts = range(0, max(1, len(ids) - OVERLAP), WINDOW - 2 * OVERLAP)
        for b in range(0, len(starts), BATCH):
            batch = starts[b : b + BATCH]
            letter = np.zeros((len(batch), min(WINDOW, len(ids))), np.int64)
            mark = np.full(letter.shape, _PADDING_MARK, np.int64)
            for row, start in enumerate(batch):
                window = slice(start, start + WINDOW)
                letter[row, : len(ids[window])] = ids[window]
                mark[row, : len(ids[window])] = written[window]
            [found] = self._session.run(None, {"letter": letter, "mark": mark})
            for row, start in enumerate(batch):
                skip = OVERLAP if start else 0
                length = min(WINDOW, len(ids) - start)
                odds[start + skip : start + length] = found[row, skip:length]
        return odds

    def _gain(self, letters: str, marks: Sequence[int], i: int) -> float:
        """How much more likely KenLM finds the text with the tsheg before letter
        i added, or removed (log10)."""
        first, end = i, i
        for _ in range(KENLM_REACH):
            first = _syllable_start(marks, first - 1)
            end = _syllable_end(marks, end)
        changed = A_TSHEG if marks[i] == NOTHING else NOTHING
        now = _words(letters, marks, first, end)
        then = _words(
            letters,
            {**dict(enumerate(marks[first:end], first)), i: changed},
            first,
            end,
        )
        return self._score(then) - self._score(now)

    def _score(self, words: list[str]) -> float:
        return self._lm.score(" ".join(words), bos=False, eos=False)


def _syllable_start(marks: Sequence[int], i: int) -> int:
    while i > 0 and not marks[i]:
        i -= 1
    return max(i, 0)


def _syllable_end(marks: Sequence[int], i: int) -> int:
    i += 1
    while i < len(marks) and not marks[i]:
        i += 1
    return min(i, len(marks))


def _words(letters: str, marks: Any, first: int, end: int) -> list[str]:
    """Letters [first, end) as KenLM reads them: syllables, and a shad for any
    other mark between them."""
    words = [letters[first]]
    for i in range(first + 1, end):
        if marks[i] == NOTHING:
            words[-1] += letters[i]
            continue
        if marks[i] == ANOTHER_MARK:
            words.append("།")
        words.append(letters[i])
    return words
