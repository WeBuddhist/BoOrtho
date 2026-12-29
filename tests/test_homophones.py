"""The homophone pass: what is done with what a model prefers."""

import pytest

from boortho import (
    APPLIED,
    DEFAULT_TYPES,
    SUGGESTED,
    Judgement,
    Preferred,
    fix_homophones,
    normalize,
)
from boortho.homophones import CLOSE_SOUND, SAME_SOUND


class FakeModel:
    """Prefers what it is told to, wherever the syllable stands."""

    def __init__(self, same=None, close=None):
        self.same = same or {}
        self.close = close or {}
        self.asked = []

    def judge(self, syllables, close):
        self.asked.append((list(syllables), close))
        return [
            Judgement(self.same.get(s), self.close.get(s) if close else None)
            for s in syllables
        ]


def sure(spelling):
    return Preferred(spelling, 9.0)


def test_a_misspelt_homophone_is_corrected_in_place_and_logged():
    model = FakeModel(same={"བརྟན": sure("བསྟན")})

    result = fix_homophones("སངས་རྒྱས་ཀྱི་བརྟན་པ།", spelling_model=model)

    assert result.text == "སངས་རྒྱས་ཀྱི་བསྟན་པ།"
    [change] = result.change_log
    assert (change.start, change.end) == (13, 17)
    assert (change.source, change.target) == ("བརྟན", "བསྟན")
    assert (change.rule_id, change.status) == ("HOM-SAME", APPLIED)


def test_a_close_sound_is_only_suggested():
    text = "གང་པ།"
    result = fix_homophones(text, spelling_model=FakeModel(close={"གང": sure("ཁང")}))

    assert result.text == text
    [change] = result.change_log
    assert (change.target, change.rule_id, change.status) == (
        "ཁང",
        "HOM-CLOSE",
        SUGGESTED,
    )


def test_the_same_sound_comes_before_a_close_one():
    model = FakeModel(same={"ཀ": sure("ཁ")}, close={"ཀ": sure("ག")})

    assert fix_homophones("ཀ་", spelling_model=model).text == "ཁ་"


@pytest.mark.parametrize("rule", [SAME_SOUND, CLOSE_SOUND])
def test_a_model_that_is_not_sure_enough_is_not_followed(rule):
    preferred = {"ཀ": Preferred("ཁ", rule.margin)}
    kind = "same" if rule is SAME_SOUND else "close"

    assert not fix_homophones(
        "ཀ་", spelling_model=FakeModel(**{kind: preferred})
    ).change_log


def test_a_model_reads_syllables_and_shads_in_canonical_form():
    model = FakeModel()

    fix_homophones("༄༅། །བཀྲ་ཤིས། 12 abc\nབདེ༌ལེགས༎", spelling_model=model)

    assert model.asked == [
        (["།", "།", "བཀྲ", "ཤིས", "།", "བདེ", "ལེགས", "།"], True),
    ]


def test_sanskrit_and_what_is_near_it_is_left_alone():
    model = FakeModel(same={"མ": sure("སྨ"), "ཎི": sure("ནི")})

    assert not fix_homophones("ཨོཾ་མ་ཎི་པདྨེ་ཧཱུྃ།", spelling_model=model).change_log
    assert fix_homophones("མ་ཡི་བུ།", spelling_model=model).change_log


def test_each_rule_can_be_switched_off_and_a_close_sound_is_then_not_asked_for():
    model = FakeModel(same={"ཀ": sure("ཁ")}, close={"ཀ": sure("ག")})

    [change] = fix_homophones(
        "ཀ་", disable=["HOM-SAME"], spelling_model=model
    ).change_log
    assert change.rule_id == "HOM-CLOSE"

    fix_homophones("ཀ་", disable=["HOM-CLOSE"], spelling_model=model)
    assert model.asked[-1][1] is False

    model.asked.clear()
    fix_homophones("ཀ་", disable=["HOM-SAME", "HOM-CLOSE"], spelling_model=model)
    assert model.asked == []


def test_the_pass_only_runs_when_asked_for():
    assert "homophone" not in DEFAULT_TYPES
    normalize("ཀ་", spelling_model=None)  # nothing is loaded


def test_homophones_are_settled_before_particles():
    # The particle depends on the final letter the homophone pass writes.
    model = FakeModel(same={"གངས": sure("གང")})

    result = normalize(
        "གངས་གིས་", types=["particle", "homophone"], spelling_model=model
    )

    assert model.asked == [(["གངས", "གིས"], True)]
    assert [c.replacement_type for c in result.change_log] == ["homophone"]
    assert result.text == "གང་གིས་"


def test_a_text_without_tibetan_is_not_sent_to_the_model():
    model = FakeModel()

    assert fix_homophones("abc 123\n", spelling_model=model).text == "abc 123\n"
    assert fix_homophones("", spelling_model=model).text == ""
    assert model.asked == []
