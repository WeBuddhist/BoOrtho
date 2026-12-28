"""The README's examples do what the README says."""

import doctest
from pathlib import Path

README = Path(__file__).parent.parent / "README.md"


def test_the_examples_in_the_readme(monkeypatch):
    from tests.helpers import RecordedTokenSegmenter

    monkeypatch.setattr("boortho.particles.default_segmenter", RecordedTokenSegmenter)

    results = doctest.testfile(str(README), module_relative=False, encoding="utf-8")

    assert results.attempted > 0
    assert results.failed == 0
