"""The visarga pass: ཿ and ༔ written for one another. See also cases/visarga.tsv."""

import pytest

from boortho import SUGGESTED, fix_visarga, normalize
from boortho.word_lists import VISARGA_WORDS, bundled_word_list
from tests.helpers import assert_round_trip


def test_the_change_is_the_sign_alone():
    text = "གནས་མཆོག་ནསཿ དཔའ་བོ་"
    result = fix_visarga(text)

    [change] = result.change_log
    assert (change.source, change.target, change.rule_id) == ("ཿ", "༔", "VIS-TERMA")
    assert change.start == text.index("ཿ")
    assert_round_trip(text, result)


@pytest.mark.parametrize(
    "text, rule, target",
    [
        ("སྙིང་གར་ཐིམཿའཁོར་དང་", "VIS-TERMA-INSIDE", "༔"),
        ("ཨོཾ་ཨཱ༔ཧཱུྃ༔", "VIS-SEED", "ཿ"),
    ],
)
def test_what_is_only_suggested(text, rule, target):
    result = fix_visarga(text)

    [change] = result.change_log
    assert result.text == text
    assert (change.rule_id, change.target, change.status) == (rule, target, SUGGESTED)


def test_a_rule_can_be_switched_off():
    assert not fix_visarga("གནས་མཆོག་ནསཿ", disable=["VIS-TERMA"]).change_log


def test_the_pass_only_runs_when_asked_for():
    assert normalize("གནས་མཆོག་ནསཿ").text == "གནས་མཆོག་ནསཿ"


def test_the_other_passes_read_the_syllable_once_the_sign_is_settled():
    result = normalize("དེ་དང་ག་ཕུརཿ", types=["archaic", "visarga"])

    assert result.text == "དེ་དང་ག་པུར༔"


def test_every_listed_word_keeps_its_visarga():
    for word in bundled_word_list(VISARGA_WORDS):
        assert "ཿ" in word
        assert fix_visarga(word).text == word


def test_the_word_list_can_be_extended(tmp_path):
    words = tmp_path / "words.txt"
    words.write_text("གནས་ནསཿ\n", encoding="utf-8")

    text = "གནས་ནསཿ"
    assert fix_visarga(text).text != text
    result = normalize(text, types="visarga", word_lists={"visarga": str(words)})
    assert result.text == text
