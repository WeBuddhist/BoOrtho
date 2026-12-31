"""The tsheg pass: what is done with where a model puts the tshegs."""

import pytest

from boortho import (
    APPLIED,
    DEFAULT_TYPES,
    SUGGESTED,
    explain,
    fix_tshegs,
    normalize,
    rules,
)
from boortho.tshegs import MARGIN, SURE_MARGIN


class FakeModel:
    """Knows how a text should be cut: `right` is the text with its tshegs in place.
    Every change needed gets the margin `sure`."""

    def __init__(self, right, sure=9.0):
        self.cuts = [0]
        for char in right:
            if char == "་":
                self.cuts[-1] = 1
            elif "ཀ" <= char <= "ྼ":
                self.cuts.append(0)
        self.sure = sure
        self.asked = []

    def judge(self, letters, marks):
        self.asked.append((letters, list(marks)))
        assert len(letters) == len(marks) == len(self.cuts) - 1
        return [self.sure if cut else -self.sure for cut in self.cuts[:-1]]


def changes(text, right, **options):
    result = fix_tshegs(text, tsheg_model=FakeModel(right), **options)
    return result, [
        (c.source, c.target, c.rule_id, c.status) for c in result.change_log
    ]


def test_a_lost_tsheg_is_suggested_with_its_whole_syllable():
    text = "རྟ་ལསོགས་པ།"
    result, found = changes(text, "རྟ་ལ་སོགས་པ།")

    assert result.text == text
    assert found == [("ལསོགས", "ལ་སོགས", "TSH-LOST", SUGGESTED)]
    [change] = result.change_log
    assert text[change.start : change.end] == "ལསོགས"


def test_a_tsheg_inside_a_syllable_is_suggested_with_both_halves():
    _, found = changes("རྟ་སོ་གས་པ།", "རྟ་སོགས་པ།")

    assert found == [("སོ་གས", "སོགས", "TSH-EXTRA", SUGGESTED)]


def test_a_tsheg_at_the_wrong_place_is_one_change():
    _, found = changes("ལ་གངན་ས་པ།", "ལ་གང་ནས་པ།")

    assert found == [("གངན་ས", "གང་ནས", "TSH-MOVED", SUGGESTED)]


def test_two_syllables_next_to_each_other_are_two_changes():
    _, found = changes("ལསོགས་ལསོགས།", "ལ་སོགས་ལ་སོགས།")

    assert len(found) == 2


def test_several_syllables_can_be_run_together():
    _, found = changes("རྟ་ལསོགསཔའི།", "རྟ་ལ་སོགས་པའི།")

    assert found == [("ལསོགསཔའི", "ལ་སོགས་པའི", "TSH-LOST", SUGGESTED)]


def test_in_a_text_from_ocr_what_is_sure_is_applied():
    result, found = changes("རྟ་ལསོགས་པ།", "རྟ་ལ་སོགས་པ།", from_ocr=True)

    assert result.text == "རྟ་ལ་སོགས་པ།"
    assert found == [("ལསོགས", "ལ་སོགས", "TSH-LOST", APPLIED)]


@pytest.mark.parametrize(
    "margin, rule",
    [(MARGIN, None), (SURE_MARGIN, "TSH-LOST-MAYBE"), (SURE_MARGIN + 0.1, "TSH-LOST")],
)
def test_the_margin_says_which_rule_it_is(margin, rule):
    model = FakeModel("ལ་སོགས་པ།", sure=margin)
    result = fix_tshegs("ལསོགས་པ།", from_ocr=True, tsheg_model=model)

    assert [c.rule_id for c in result.change_log] == ([rule] if rule else [])
    assert (result.text == "ལ་སོགས་པ།") == (rule == "TSH-LOST")


def test_a_rule_can_be_switched_off():
    text, right = "ལསོགས་པ།", "ལ་སོགས་པ།"

    assert changes(text, right, disable=["TSH-LOST"])[1] == []
    model = FakeModel(right)
    every = [r.id for r in rules("tsheg")]
    fix_tshegs(text, disable=every, tsheg_model=model)
    assert model.asked == []


@pytest.mark.parametrize(
    "text, right",
    [
        ("རྟ་པདྨ་པ།", "རྟ་པད་མ་པ།"),  # Sanskrit
        ("རྟ་སེཾས་པ།", "རྟ་སེཾ་ས་པ།"),  # short for སེམས
        ("རྟ་བཛྲ་པ།", "རྟ་བ་ཛྲ་པ།"),
    ],
)
def test_what_is_not_a_tibetan_syllable_is_left_alone(text, right):
    assert changes(text, right)[1] == []


def test_the_last_syllable_of_a_text_that_stops_short_is_left_alone():
    assert changes("རྟ་ལསོགས", "རྟ་ལ་སོགས")[1] == []
    assert changes("རྟ་ལསོགས།", "རྟ་ལ་སོགས།")[1]
    assert changes("རྟ་ལསོགས་", "རྟ་ལ་སོགས་")[1]


def test_a_line_break_or_a_shad_is_never_removed():
    assert changes("རྟ་སོ་\nགས་པ།", "རྟ་སོགས་པ།")[1] == []
    assert changes("རྟ་སོ\nགས་པ།", "རྟ་སོགས་པ།")[1] == []
    assert changes("རྟ་སོ།གས་པ།", "རྟ་སོགས་པ།")[1] == []


def test_the_model_reads_letters_and_what_is_before_each():
    model = FakeModel("ལ་སོ། ཀ་ཁ་ག་")
    fix_tshegs("ལ༌སོ། ཀ་\nཁ\nག་", tsheg_model=model)

    assert model.asked == [("ལསོཀཁག", [2, 1, 0, 2, 1, 1])]


def test_a_text_without_tibetan_is_not_sent_to_the_model():
    model = FakeModel("")

    assert fix_tshegs("abc 12\n", tsheg_model=model).text == "abc 12\n"
    assert model.asked == []


def test_the_pass_runs_when_asked_for_and_before_the_word_lists():
    assert "tsheg" not in DEFAULT_TYPES
    result = normalize(
        "རྟ་ལསོགས་པ།",
        types=["old-tibetan", "tsheg"],
        tsheg_model=FakeModel("རྟ་ལ་སོགས་པ།"),
        from_ocr=True,
    )
    assert result.change_log[0].replacement_type == "tsheg"


def test_every_rule_is_explained():
    assert explain("TSH-LOST").source == "ལསོགས"
    for rule in rules("tsheg"):
        _, found = changes(f"རྟ་{rule.source}་པ།", f"རྟ་{rule.target}་པ།")
        assert [f[:2] for f in found] == [(rule.source, rule.target)]
