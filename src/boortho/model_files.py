"""What the passes that ask a model share: finding its files, and KenLM.

Nothing here needs a library until a model is loaded.
"""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from typing import Any

LANGUAGE_MODEL = "BDRC/BoKenlm-syl-heldout@e1e9e1052e9f2a89e403c9946149a3d47445f02e"


class ModelUnavailable(ImportError):
    """The libraries a pass needs for its model are not installed."""


def directory(where: str | os.PathLike[str], wanted: list[str]) -> Path:
    """The directory of a model: `where` itself, or its copy of `repo` or
    `repo@revision` from Hugging Face, where it is downloaded once."""
    if Path(where).is_dir():
        return Path(where)
    from huggingface_hub import snapshot_download

    repo, _, revision = str(where).partition("@")
    return Path(
        snapshot_download(repo, revision=revision or None, allow_patterns=wanted)
    )


@lru_cache(maxsize=2)
def load_kenlm(where: str | os.PathLike[str] = LANGUAGE_MODEL) -> Any:
    """A KenLM model, mapped rather than read into memory."""
    import kenlm

    config = kenlm.Config()
    config.load_method = kenlm.LoadMethod.LAZY
    return kenlm.Model(str(directory(where, ["model.binary"]) / "model.binary"), config)


def load_onnx(path: Path) -> Any:
    """An ONNX model, run on the CPU."""
    import onnxruntime

    return onnxruntime.InferenceSession(str(path), providers=["CPUExecutionProvider"])
