"""The old-tibetan pass: how its rules combine, and how they are reported."""

import pytest

from boortho import (
    find_matches,
    fix_old_tibetan,
    load_bundled_lexicon,
    lookup,
    normalize,
)
from boortho.canonical import canonicalize
from boortho.old_tibetan import OLD_TIBETAN_RULES
from boortho.syllables import is_classical, is_open
from boortho.word_lists import FINAL_SA, bundled_word_list
from tests.helpers import assert_round_trip


class NoSegmenter:
    def word_spans(self, text):
        raise AssertionError("the segmenter must not be consulted")

    sentence_spans = word_spans


@pytest.mark.parametrize("rule", OLD_TIBETAN_RULES, ids=lambda rule: rule.id)
def test_a_rule_does_what_its_example_says(rule):
    final_sa = bundled_word_list(FINAL_SA)

    assert rule.rewrite(canonicalize(rule.source), final_sa) == rule.target
    assert rule.rewrite(rule.target, final_sa) is None


def test_each_habit_is_a_change_of_its_own():
    result = fix_old_tibetan("མྱྀང་")

    assert result.text == "མིང་"
    assert [(r.rule_id, r.source, r.target) for r in result.change_log] == [
        ("OLD-GIGU", "མྱྀང", "མྱིང"),
        ("OLD-MYA", "མྱིང", "མིང"),
    ]
    assert result.change_log[1].builds_on == 1
    assert_round_trip("མྱྀང་", result)


def test_a_doubtful_change_is_only_suggested():
    result = fix_old_tibetan("ཀྲྀ་ཏ་པའྀ་")

    assert result.text == "ཀྲྀ་ཏ་པའི་"
    assert [(r.rule_id, r.status) for r in result.change_log] == [
        ("OLD-GIGU-VOCALIC", "suggested"),
        ("OLD-GIGU", "applied"),
    ]
    # No other ྀ in the text says that it writes i that way.
    assert fix_old_tibetan("ཀྲྀ་ཏ་").change_log == []


def test_a_rule_can_be_switched_off():
    assert fix_old_tibetan("གྱུརད་མྱི་").text == "གྱུར་མི་"
    assert find_matches("མྱི་", types="old-tibetan", disable=["OLD-MYA"]) == []


def test_the_word_list_decides_how_ste_is_split(tmp_path):
    words = tmp_path / "words.txt"
    words.write_text("བྱུངས\n", encoding="utf-8")

    result = normalize(
        "བྱུངསྟེ་", types="old-tibetan", word_lists={"final-sa": str(words)}
    )

    assert result.text == "བྱུངས་ཏེ་"


def test_find_matches_and_lookup_know_the_coded_rules():
    [match] = find_matches("དེ་མྱི་", types="old-tibetan")
    assert (match.start, match.end, match.source, match.target) == (3, 6, "མྱི", "མི")
    assert match.entry.id == "OLD-MYA" and match.applicable

    found = lookup("གྱུརད་", types="old-tibetan")
    assert [(m.entry.id, m.target) for m in found.matches] == [("OLD-DADRAG", "གྱུར")]
    assert not lookup("གྱུར་", types="old-tibetan").in_set


def test_the_lexicon_needs_no_segmenter():
    # These forms are wrong inside a longer word too (སྩོགས་པ), and a segmenter made
    # for classical Tibetan cannot be trusted around them.
    for entry in load_bundled_lexicon("old-tibetan").entries:
        source = canonicalize(entry.source)
        if "་" not in source and not entry.ambiguous:
            text = f"དེ་{source}་"
            result = fix_old_tibetan(text, segmenter=NoSegmenter())
            assert result.text == f"དེ་{entry.target}་", entry.id


@pytest.mark.parametrize("syllable", "བསྟེན གནད དགའ བསྒྲུབས པའི པོའིའོ གྲྭ ཀའུ".split())
def test_classical_syllables(syllable):
    assert is_classical(syllable)


@pytest.mark.parametrize("syllable", "གྱུརད པའ མཅིས བཀུམོ ཨརྠ དག་པ བྷ".split())
def test_other_syllables(syllable):
    assert not is_classical(syllable)


def test_open_syllables():
    assert is_open("པོ") and is_open("པ") and is_open("རྡོེ")
    assert not is_open("བདག") and not is_open("དགའ")
