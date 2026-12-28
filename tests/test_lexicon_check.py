"""The lexicon check: errors and warnings found in lexicon files."""

import pytest

from boortho import ERROR, WARNING, check_lexicons
from tests.helpers import write_lexicon


def errors(findings):
    return [f for f in findings if f.severity == ERROR]


def test_a_clean_lexicon_has_no_findings(tmp_path):
    lexicon = write_lexicon(
        tmp_path / "clean.tsv",
        ("ཐཾད་", "ཐམས་ཅད་"),
        ("ཀོར་ཙེ", "ཀོར་ཚེ", "true"),
    )

    assert check_lexicons([lexicon]) == []


def test_a_duplicate_source_is_an_error(tmp_path):
    lexicon = write_lexicon(
        tmp_path / "dup.tsv",
        ("ཐཾད", "ཐམས་ཅད"),
        ("ཀོར་ཙེ", "ཀོར་ཚེ"),
        ("ཐཾད", "ཐམད"),
    )

    [finding] = check_lexicons([lexicon])

    assert finding.severity == ERROR
    assert finding.lexicon == str(lexicon)
    assert finding.row == 4
    assert "duplicate source" in finding.message


def test_two_encodings_of_one_source_are_duplicates(tmp_path):
    lexicon = write_lexicon(
        tmp_path / "dup.tsv",
        ("ཀཱི", "ཀི"),  # KA + U+0F73
        ("ཀཱི", "ཀི"),  # KA + U+0F71 U+0F72
    )

    [finding] = errors(check_lexicons([lexicon]))

    assert (finding.row, "duplicate source" in finding.message) == (3, True)


def test_one_source_with_and_without_a_final_tsheg_are_duplicates(tmp_path):
    lexicon = write_lexicon(
        tmp_path / "dup.tsv",
        ("ཐཾད་", "ཐམས་ཅད་"),
        ("ཐཾད", "ཐམས་ཅད"),
    )

    [finding] = errors(check_lexicons([lexicon]))

    assert (finding.row, "duplicate source" in finding.message) == (3, True)


def test_a_target_that_is_also_a_source_is_an_error(tmp_path):
    lexicon = write_lexicon(
        tmp_path / "chain.tsv",
        ("ཐཾད", "ཐམད"),
        ("ཐམད་", "ཐམས་ཅད"),
    )

    [finding] = check_lexicons([lexicon])

    assert finding.severity == ERROR
    assert finding.row == 2
    assert "also a source" in finding.message


def test_a_source_equal_to_its_target_is_an_error(tmp_path):
    lexicon = write_lexicon(
        tmp_path / "noop.tsv",
        ("ཀཱི", "ཀཱི་"),
    )

    [finding] = check_lexicons([lexicon])

    assert finding.severity == ERROR
    assert finding.row == 2
    assert "equals its target" in finding.message


@pytest.mark.parametrize(
    "source, target, column",
    [
        ("ཐཾདx", "ཐམས་ཅད", "source"),
        ("ཐཾད", "ཐམས ཅད", "target"),
        ("ཐཾད", "ཐམས་ཅད​", "target"),
    ],
)
def test_a_form_that_is_not_only_tibetan_is_an_error(tmp_path, source, target, column):
    lexicon = write_lexicon(tmp_path / "latin.tsv", (source, target))

    [finding] = check_lexicons([lexicon])

    assert finding.severity == ERROR
    assert finding.row == 2
    assert f"{column} " in finding.message
    assert "not valid Tibetan" in finding.message


@pytest.mark.parametrize(
    "source, target, column",
    [
        ("ཐཾད\u0f48", "ཐམས་ཅད", "source"),  # U+0F48 is unassigned
        ("ཐཾད", "\u0fb1", "target"),  # a subjoined ya standing alone
        ("\u0f72ཐཾད", "ཐམས་ཅད", "source"),  # starts with a vowel sign
    ],
)
def test_a_form_that_is_not_valid_tibetan_is_an_error(tmp_path, source, target, column):
    lexicon = write_lexicon(tmp_path / "invalid.tsv", (source, target))

    [finding] = check_lexicons([lexicon])

    assert finding.severity == ERROR
    assert finding.row == 2
    assert f"{column} " in finding.message
    assert "not valid Tibetan" in finding.message


def test_a_missing_required_column_is_an_error(tmp_path):
    lexicon = tmp_path / "columns.tsv"
    lexicon.write_text("source\ttarget\tnote\nཐཾད\tཐམས་ཅད\t\n", encoding="utf-8")

    [finding] = check_lexicons([lexicon])

    assert finding.severity == ERROR
    assert finding.row == 1
    assert "missing column" in finding.message
    assert "ambiguous" in finding.message


@pytest.mark.parametrize("value", ["yes", "True", ""])
def test_an_ambiguous_value_other_than_true_or_false_is_an_error(tmp_path, value):
    lexicon = write_lexicon(tmp_path / "flag.tsv", ("ཐཾད", "ཐམས་ཅད", value))

    [finding] = check_lexicons([lexicon])

    assert finding.severity == ERROR
    assert finding.row == 2
    assert "ambiguous" in finding.message


def test_a_source_in_more_than_one_lexicon_is_a_warning(tmp_path):
    first = write_lexicon(tmp_path / "abbreviation.tsv", ("གསུབ་", "གསུང་རབ་"))
    second = write_lexicon(
        tmp_path / "variant.tsv", ("ཀོར་ཙེ", "ཀོར་ཚེ"), ("གསུབ", "སུབ")
    )

    [finding] = check_lexicons([first, second])

    assert finding.severity == WARNING
    assert (finding.lexicon, finding.row) == (str(second), 3)
    assert str(first) in finding.message


def test_ids_must_be_given_and_unique_when_there_is_an_id_column(tmp_path):
    lexicon = tmp_path / "ids.tsv"
    lexicon.write_text(
        "id\tsource\ttarget\tambiguous\n"
        "X-1\tཐཾད\tཐམས་ཅད\tfalse\n"
        "X-1\tཀོར་ཙེ\tཀོར་ཚེ\tfalse\n"
        "\tསྐད་ཅ\tསྐད་ཆ\tfalse\n",
        encoding="utf-8",
    )

    findings = errors(check_lexicons([lexicon]))

    assert [(f.row, f.message.split(" (")[0]) for f in findings] == [
        (3, "duplicate id 'X-1'"),
        (4, "id is empty"),
    ]
