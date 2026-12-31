"""The model behind the look-alike pass: KenLM, on a CPU.

This needs `pip install "boortho[look-alikes]"`. Nothing here is imported until
the look-alike pass runs.
"""

from __future__ import annotations

import os
from collections.abc import Sequence
from typing import Any

from boortho.model_files import LANGUAGE_MODEL, ModelUnavailable, load_kenlm


class LookalikeModelUnavailable(ModelUnavailable):
    """The libraries the look-alike pass needs are not installed."""


def load(language: str | os.PathLike[str] = LANGUAGE_MODEL) -> KenlmSyllables:
    """The model, from a local directory or from Hugging Face (`repo` or
    `repo@revision`), where it is downloaded once."""
    try:
        return KenlmSyllables(load_kenlm(language))
    except ImportError as error:
        raise LookalikeModelUnavailable(
            "the look-alike pass needs its model's libraries: "
            'pip install "boortho[look-alikes]"'
        ) from error


class KenlmSyllables:
    """A `boortho.lookalikes.SyllableModel` that asks a KenLM model."""

    def __init__(self, language_model: Any) -> None:
        self._lm = language_model

    def knows(self, syllable: str) -> bool:
        return syllable in self._lm

    def score(self, syllables: Sequence[str]) -> float:
        return self._lm.score(" ".join(syllables), bos=False, eos=False)
