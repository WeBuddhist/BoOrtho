"""In verse, the metre chooses between the two forms a particle has after a vowel."""

import pytest

from boortho import normalize
from boortho.metre import metre_swaps, verse_length, verse_lines
from tests.helpers import RecordedSegmenter

SEVEN = "སངས་རྒྱས་ཆོས་དང་དགེ་འདུན་ལ"


def verse(line, around=SEVEN):
    """`line` between two lines on each side."""
    return f"།{around}། །{around}།\n།{line}། །{around}། །{around}།"


def suggested(text):
    return [(s.rule.id, s.found, s.expected) for s in metre_swaps(text)]


@pytest.mark.parametrize(
    "line, rule, found, expected",
    [
        ("རྒྱལ་བའི་བཀའ་བཞིན་བྱེད་པ", "GEN-SEPARATE", "འི", "་ཡི"),
        ("དགའི་བཀའ་བཞིན་དུ་བྱེད་པ", "GEN-SEPARATE", "འི", "འ་ཡི"),
        ("བླ་མ་ཡི་བཀའ་བཞིན་དུ་བྱེད་པ", "GEN-ATTACHED", "་ཡི", "འི"),
        ("མཁའ་ཡི་དཀྱིལ་ན་ཟླ་བ་ཤར་བ", "GEN-ATTACHED", "འ་ཡི", "འི"),
        ("རྒྱལ་བས་བཀའ་དྲིན་གནང་ངོ", "AGT-SEPARATE", "ས", "་ཡིས"),
        ("བླ་མ་ཡིས་བཀའ་དྲིན་གནང་བ་ན", "AGT-ATTACHED", "་ཡིས", "ས"),
        ("བདེ་བའང་མེད་ཅིང་སྡུག་པ", "INC-SEPARATE", "འང", "་ཡང"),
        ("བདེ་བ་ཡང་ནི་མེད་ཅིང་སྡུག་པ", "INC-ATTACHED", "་ཡང", "འང"),
    ],
)
def test_the_other_form_gives_the_line_its_length(line, rule, found, expected):
    assert suggested(verse(line)) == [(f"PAR-MET-{rule}", found, expected)]


@pytest.mark.parametrize(
    "line",
    [
        "རྒྱལ་བའི་བཀའ་བཞིན་དུ་བྱེད་པ",  # the right length
        "རྒྱལ་བའི་བཀའ་བཞིན་བྱེད",  # two syllables short: something else is wrong
        "རྒྱལ་བའི་བཀའ་དང་བླ་མའི",  # two particles could be the one
        "རྒྱལ་བའི་བཀའ་བཞིན་བྱེད་པའོ",  # པའོ is read as two syllables
        "ཁྱེའུའི་དང་པོ་གཡས་པ་དབུག",  # so is ཁྱེའུ
        "རྒྱལ་བའི་པདྨ་དམར་པོ་མཐོང",  # པདྨ is read པད་མ
        "ལུས་ངག་ཡིད་གསུམ་གྱིས་ཕྱག",  # ས is part of the word
        "བླ་མ་ཡི་གེ་འབྲི་བར་བྱེད་པ",  # ཡི་གེ, not a genitive
    ],
)
def test_no_suggestion(line):
    assert suggested(verse(line)) == []


def test_prose_has_no_metre():
    text = f"།{SEVEN}། །རྒྱལ་བ། །རྒྱལ་བའི་བཀའ་བཞིན་བྱེད་པ། །{SEVEN}། །{SEVEN}།"

    assert metre_swaps(text) == []


def test_a_refrain_is_part_of_the_metre():
    stanza = f"།{SEVEN}། །{SEVEN}། །རྒྱལ་བའི་བཀའ་བཞིན་བྱེད་པ། "

    assert metre_swaps(stanza * 4) == []


def test_three_written_lengths_and_one_possible_make_a_metre():
    found = verse_lines(verse("རྒྱལ་བ").replace(SEVEN, "རིན་ཆེན་མགོན་པོ་རྒྱུ་བའོ", 1))

    assert [len(line) for line in found] == [6, 7, 2, 7, 7]
    assert verse_length(found, 2) == 7


def test_a_new_line_or_a_page_head_is_not_a_syllable_or_an_end():
    [line] = verse_lines("༄༅། །སངས་རྒྱས་\nཆོས་དང་\n")

    assert len(line) == 4


def test_a_swap_is_only_suggested_and_can_be_switched_off():
    text = verse("རྒྱལ་བའི་བཀའ་བཞིན་བྱེད་པ")
    result = normalize(text, types="particle", segmenter=RecordedSegmenter())
    off = normalize(
        text,
        types="particle",
        segmenter=RecordedSegmenter(),
        disable=["PAR-MET-GEN-SEPARATE"],
    )

    assert result.text == text
    assert [(r.rule_id, r.status) for r in result.change_log] == [
        ("PAR-MET-GEN-SEPARATE", "suggested")
    ]
    assert off.change_log == []
