"""Thin integration test: the engine on a real segmenter. Skipped when botok is not installed."""

import importlib.util

import pytest

from boortho import TaggedSegmenter
from boortho.particles import apply_particles
from boortho.segment import BotokSegmenter

botok_installed = importlib.util.find_spec("botok") is not None


def test_the_recorded_fake_is_a_tagged_segmenter():
    from tests.helpers import RecordedTokenSegmenter

    assert isinstance(RecordedTokenSegmenter(), TaggedSegmenter)


@pytest.mark.skipif(not botok_installed, reason="botok is not installed")
def test_python_botok_fixes_a_wrong_genitive():
    segmenter = BotokSegmenter()
    assert isinstance(segmenter, TaggedSegmenter)

    report = apply_particles("བོད་གྱི་སྐད་ཡིག།", segmenter)

    assert report.text == "བོད་ཀྱི་སྐད་ཡིག།"
