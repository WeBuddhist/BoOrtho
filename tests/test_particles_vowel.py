"""After a vowel sign the genitive and agentive are only suggested: attached, or a
syllable of their own where a line of verse needs it."""

import pytest

from boortho import normalize
from tests.helpers import RecordedSegmenter

LINE = "སངས་རྒྱས་ཆོས་དང་དགེ་འདུན་ལ།"
VERSE = f"{LINE} །{LINE} །རྒྱལ་པོ་ཀྱི་ནི་བཀའ་བཞིན་བྱེད། །{LINE}"


@pytest.mark.parametrize(
    "text, rule, source, target",
    [
        ("རྒྱལ་པོ་ཀྱི་བཀའ།", "PAR-GEN-ATTACHED", "་ཀྱི", "འི"),
        ("རྒྱལ་པོ་ཀྱིས་བཀའ་གནང་།", "PAR-AGT-ATTACHED", "་ཀྱིས", "ས"),
        (VERSE, "PAR-GEN-YI", "ཀྱི", "ཡི"),
    ],
)
def test_the_form_follows_the_metre(text, rule, source, target):
    result = normalize(text, types="particle", segmenter=RecordedSegmenter())

    assert result.text == text
    assert [(r.rule_id, r.source, r.target, r.status) for r in result.change_log] == [
        (rule, source, target, "suggested")
    ]


@pytest.mark.parametrize("text", ["ཡོ་གི་ནཱི་", "འགྲོ་གི་རེད།"])
def test_what_is_not_a_genitive_is_left_alone(text):
    result = normalize(text, types="particle", segmenter=RecordedSegmenter())

    assert result.change_log == []
