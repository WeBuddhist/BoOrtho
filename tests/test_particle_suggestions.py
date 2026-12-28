"""Particle rules that are only suggested: the text stays, the log says so."""

import pytest

from boortho import SUGGESTED, fix_particles, particle_preview
from boortho.particles import particle_edits
from tests.helpers import RecordedTokenSegmenter


@pytest.mark.parametrize(
    "text, target, rule_id",
    [
        ("བྱེད་ཏེ་", "དེ", "PAR-CON-DE-MAYBE"),
        ("ཐུབ་ཞེས་", "ཅེས", "PAR-QUO-CES-MAYBE"),
    ],
)
def test_a_rule_below_the_agreement_threshold_is_only_suggested(text, target, rule_id):
    segmenter = RecordedTokenSegmenter()

    result = fix_particles(text, segmenter=segmenter)

    assert result.text == text
    [record] = result.change_log
    assert (record.target, record.status, record.rule_id) == (
        target,
        SUGGESTED,
        rule_id,
    )
    assert [e.applicable for e in particle_preview(text, segmenter=segmenter)] == [
        False
    ]
    assert particle_edits(text, segmenter) == []
