"""Shared test configuration.

The single-syllable gate resolves a word segmenter whenever an enabled lexicon
holds a single-syllable entry -- which the bundled lexicons, and many made-up
test lexicons, do. Left to itself every such test would build the real botok
backend. This autouse fixture makes the *default* segmenter a deterministic,
no-op `PerSyllableSegmenter` for every test, so the gate changes nothing unless
a test is specifically about it. Tests about the gate either inject their own
segmenter (which wins over this default) or re-patch `default_segmenter` to fail
on purpose.
"""

import pytest

from tests.helpers import PerSyllableSegmenter


@pytest.fixture(autouse=True)
def default_segmenter_is_per_syllable(monkeypatch):
    monkeypatch.setattr(
        "boortho.matching.default_segmenter", lambda: PerSyllableSegmenter()
    )
