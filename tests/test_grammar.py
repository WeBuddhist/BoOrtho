"""The grammar pass: which constructions ask for another form, and which do not."""

import pytest

from boortho import SUGGESTED, explain, fix_grammar, normalize
from boortho.grammar import GRAMMAR_RULES, VERB_RULES, verb_forms


def changes(text, **options):
    result = fix_grammar(text, **options)
    assert result.text == text  # it only suggests
    assert all(c.status == SUGGESTED for c in result.change_log)
    assert all(text[c.start : c.end] == c.source for c in result.change_log)
    return [(c.source, c.target, c.rule_id) for c in result.change_log]


@pytest.mark.parametrize("rule", GRAMMAR_RULES, ids=lambda rule: rule.id)
def test_every_example_is_found_and_its_correction_left_alone(rule):
    [(source, target, rule_id)] = changes(f"{rule.source}།")

    assert rule_id == rule.id
    assert rule.source.replace(source, target, 1) == rule.target
    assert changes(f"{rule.target}།") == []


@pytest.mark.parametrize(
    "text",
    [
        "འབྲིར་བཅུག་པར་འགྱུར།",  # with an agent: as if he had had it written
        "མ་འགགས་པར་འགྱུར།",
        "བདེ་མཆོག་གི་སྐོར་ནས།",  # after a genitive, a noun
        "ད་ལྟ་ནས།",
        "འགྲོ་བའི་སྐྱབས་ཅིག",
        "གཏོར་མ་བྱིན་ནས།",  # མ is the end of a noun
        "ཕྲིན་ལས་སོགས།",  # and ལས a noun
        "བླང་། ནས།",  # another phrase
        "",
        "abc",
    ],
)
def test_what_is_left_alone(text):
    assert changes(text) == []


def test_the_particle_follows_the_new_form():
    assert changes("བཅིངས་པར་བྱ།") == [("བཅིངས་པར", "བཅིང་བར", "GRA-BYA")]
    assert changes("སྐྱོབ་ཅིག") == [("སྐྱོབ་ཅིག", "སྐྱོབས་ཤིག", "GRA-CIG")]


def test_a_particle_that_need_not_change_is_left_out():
    assert changes("བཟུང་བར་བྱ།") == [("བཟུང", "གཟུང", "GRA-BYA")]


def test_a_line_break_does_not_end_a_phrase():
    assert changes("བཟུང་\nབར་བྱ།") == [("བཟུང", "གཟུང", "GRA-BYA")]


def test_signs_of_emphasis_are_read_through():
    assert changes("བཟུང༵་བར་བྱ།") == [("བཟུང༵", "གཟུང", "GRA-BYA")]


def test_a_rule_can_be_switched_off():
    assert changes("བཟུང་བར་བྱ།", disable=["GRA-BYA"]) == []


def test_it_does_not_run_by_default():
    assert normalize("བཟུང་བར་བྱ།").change_log == []


def test_the_table_only_has_rules_that_exist():
    forms = verb_forms()

    assert {rule for rule, _ in forms} == {rule.id for rule in VERB_RULES}
    # What a construction takes is never replaced in it.
    assert not [k for k, right in forms.items() if (k[0], right) in forms]
    assert explain("GRA-BYA").description == "པར་བྱ takes the future"
