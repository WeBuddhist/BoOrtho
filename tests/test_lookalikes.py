"""The look-alike pass: which letters it tries, and when it follows the model."""

import pytest

from boortho import DEFAULT_TYPES, SUGGESTED, explain, fix_lookalikes, normalize
from boortho.lookalike_model import KenlmSyllables
from boortho.lookalikes import MARGIN, confusions


class FakeModel:
    """Knows `words`, each with how well it fits wherever it stands."""

    def __init__(self, **words):
        self.words = words
        self.read = []

    def knows(self, syllable):
        return syllable in self.words

    def score(self, syllables):
        self.read.append(list(syllables))
        return sum(self.words.get(s, 0.0) for s in syllables)


def changes(text, disable=(), **words):
    result = fix_lookalikes(text, disable=disable, syllable_model=FakeModel(**words))
    assert result.text == text  # it only suggests
    return [(c.source, c.target, c.rule_id, c.status) for c in result.change_log]


def rate(written, right):
    return dict(confusions()[written])[right]


def test_a_letter_taken_for_another_is_suggested():
    assert changes("དེ་ཡི་མངུན་ན།", མདུན=9.0) == [
        ("མངུན", "མདུན", "LOK-LETTER", SUGGESTED)
    ]


@pytest.mark.parametrize(
    "written, right", [("ལྔན", "ལྡན"), ("རྔོ", "རྡོ"), ("སྡོན", "སྔོན"), ("དེད", "ངེད")]
)
def test_a_letter_is_the_same_wherever_it_stands(written, right):
    assert changes(f"ལྷ་{written}་དུ།", **{right: 9.0})[0][:2] == (written, right)


def test_a_common_confusion_needs_less_support():
    needed = MARGIN - rate("ང", "ད")

    assert changes("དེ་དང་སེལ།", དད=needed - 0.01) == []
    assert changes("དེ་དང་སེལ།", དད=needed + 0.01)
    assert rate("ང", "ད") > rate("ས", "ད")


def test_the_best_of_several_is_kept():
    assert changes("དེ་དང་སེལ།", དད=8.0, དར=9.5)[0][1] == "དར"


def test_what_the_model_does_not_know_is_not_suggested():
    assert changes("དེ་ཡི་མངུན་ན།") == []


def test_letters_that_nobody_confuses_are_not_tried():
    assert "ཧ" not in dict(confusions()["ང"])
    assert changes("དེ་དང་སེལ།", དཧ=9.0) == []


@pytest.mark.parametrize("text", ["ཨོཾ་མངུན་སྭཱ་ཧཱ།", "བཛྲ་མངུན་པ།"])
def test_what_is_near_sanskrit_is_left_alone(text):
    assert changes(text, མདུན=9.0) == []


def test_what_is_near_lha_is_read():
    assert changes("ལྷ་ཡི་མངུན་ན།", མདུན=9.0)


def test_the_model_reads_four_syllables_on_each_side_and_shads():
    model = FakeModel(མདུན=9.0)
    fix_lookalikes("ཀ་ཁ་ག་ང་། མངུན་ཅ་ཆ་ཇ་ཉ་ཏ།", syllable_model=model)

    assert ["ཁ", "ག", "ང", "།", "མདུན", "ཅ", "ཆ", "ཇ", "ཉ"] in model.read


def test_the_rule_can_be_switched_off():
    assert changes("དེ་ཡི་མངུན་ན།", disable=["LOK-LETTER"], མདུན=9.0) == []


def test_the_pass_only_runs_when_asked_for():
    assert "look-alike" not in DEFAULT_TYPES
    result = normalize(
        "དེ་ཡི་མངུན་ན།", types=["look-alike"], syllable_model=FakeModel(མདུན=9.0)
    )
    assert result.change_log[0].replacement_type == "look-alike"


def test_the_rule_is_explained():
    rule = explain("LOK-LETTER")
    assert changes(f"དེ་{rule.source}་ན།", **{rule.target: 9.0})[0][1] == rule.target


def test_kenlm_is_asked_without_sentence_marks():
    class Kenlm:
        def __contains__(self, word):
            return word == "ཀ"

        def score(self, sentence, bos, eos):
            return (sentence, bos, eos)

    model = KenlmSyllables(Kenlm())
    assert model.knows("ཀ") and not model.knows("ཁ")
    assert model.score(["ཀ", "།"]) == ("ཀ །", False, False)
