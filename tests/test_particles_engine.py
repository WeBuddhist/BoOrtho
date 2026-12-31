"""The engine's entry point: segmenter injection, group selection, loud failure without a backend."""

import pytest

from boortho import SegmenterUnavailableError
from boortho.particles import AMBIGUOUS, apply_particles, particle_edits
from boortho.rules import GROUPS, SAFE_WHITELIST
from tests.helpers import FakeSegmenter, RecordedTokenSegmenter

WRONG = "བོད་གྱི་སྐད་ཡིག།"
RIGHT = "བོད་ཀྱི་སྐད་ཡིག།"


def test_corrected_text_and_applied_list_come_back_together():
    report = apply_particles(WRONG, RecordedTokenSegmenter())

    assert report.text == RIGHT
    assert [(e.found, e.expected) for e in report.applied] == [("གྱི", "ཀྱི")]
    assert report.skipped == []


def test_every_one_of_the_nine_groups_can_be_enabled_alone():
    assert len(GROUPS) == 10
    for group in GROUPS:
        particle_edits(WRONG, RecordedTokenSegmenter(), groups=[group])  # no error


def test_a_disabled_genitive_group_leaves_the_text_alone():
    others = [g for g in GROUPS if g != "genitive"]

    assert apply_particles(WRONG, RecordedTokenSegmenter(), groups=others).text == WRONG


def test_an_unknown_group_is_an_error():
    with pytest.raises(ValueError):
        particle_edits(WRONG, RecordedTokenSegmenter(), groups=["nonsense"])


def test_the_default_segmenter_is_used_when_none_is_given(monkeypatch):
    monkeypatch.setattr("boortho.particles.default_segmenter", RecordedTokenSegmenter)

    assert apply_particles(WRONG).text == RIGHT


def test_no_importable_backend_raises_instead_of_degrading(monkeypatch):
    def unavailable():
        raise SegmenterUnavailableError("no backend installed")

    monkeypatch.setattr("boortho.particles.default_segmenter", unavailable)

    with pytest.raises(SegmenterUnavailableError):
        apply_particles(WRONG)


def test_a_segmenter_without_tagged_tokens_is_refused_loudly():
    with pytest.raises(TypeError, match="tokens"):
        apply_particles(WRONG, FakeSegmenter(word_spans=[(0, 3)]))


def test_the_ambiguous_data_ships_with_the_package():
    assert "agentive" in AMBIGUOUS and "རྐྱེན" in AMBIGUOUS["agentive"]
    assert "ཤིན་ཏུ" in SAFE_WHITELIST
