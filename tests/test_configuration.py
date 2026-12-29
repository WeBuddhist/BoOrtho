"""Configuring what runs: several lexicons, word lists, rules switched off."""

import pytest

from boortho import Normalizer, find_matches, fix_particles, lookup, normalize
from boortho.cli import main
from tests.helpers import RecordedTokenSegmenter, write_lexicon

SEG = RecordedTokenSegmenter()
PROSE = "བོད་གྱི་སྐད་ཡིག།"


def test_one_normalizer_serves_many_texts(tmp_path):
    lexicon = write_lexicon(tmp_path / "a.tsv", ("ཀཀ", "ཀ་ཀ"))
    normalizer = Normalizer("abbreviation", {"abbreviation": lexicon}, replace=True)
    lexicon.unlink()  # it was read once, when the normalizer was built

    assert normalizer.normalize("ཀཀ།").text == "ཀ་ཀ།"
    assert normalizer.normalize("ཁ་ཀཀ།").text == "ཁ་ཀ་ཀ།"
    assert [m.target for m in normalizer.find_matches("ཀཀ།")] == ["ཀ་ཀ"]
    assert normalizer.lookup("ཀཀ").in_set


def test_several_lexicons_for_one_type_the_last_one_wins(tmp_path):
    first = write_lexicon(tmp_path / "1.tsv", ("ཀཀ", "ཀ་ཀ"), ("ཁཁ", "ཁ་ཁ"))
    second = write_lexicon(tmp_path / "2.tsv", ("ཁཁ", "ཁ"))

    result = normalize(
        "ཀཀ་ཁཁ་ཐཾད།",
        types="abbreviation",
        lexicons={"abbreviation": [first, second]},
    )

    assert result.text == "ཀ་ཀ་ཁ་ཐམས་ཅད།"


def test_an_entry_can_be_switched_off_by_id():
    assert normalize("ཐཾད།", disable=["ABB-0090"]).text == "ཐཾད།"
    assert find_matches("ཐཾད།", disable=["ABB-0090"]) == []
    assert not lookup("ཐཾད", disable=["ABB-0090"]).in_set


def test_a_particle_rule_can_be_switched_off_by_id():
    assert fix_particles(PROSE, SEG).text != PROSE
    assert fix_particles(PROSE, SEG, disable=["PAR-GEN-KYI"]).text == PROSE


def test_a_user_entry_can_have_an_id_of_its_own(tmp_path):
    lexicon = tmp_path / "mine.tsv"
    lexicon.write_text(
        "id\tsource\ttarget\tambiguous\nMINE-1\tཀཀ\tཀ་ཀ\tfalse\n", encoding="utf-8"
    )
    lexicons = {"abbreviation": lexicon}

    [record] = normalize("ཀཀ།", lexicons=lexicons).change_log

    assert record.rule_id == "MINE-1"
    assert normalize("ཀཀ།", lexicons=lexicons, disable=["MINE-1"]).text == "ཀཀ།"


def test_a_user_entry_without_an_id_is_named_by_its_file_and_row(tmp_path):
    lexicon = write_lexicon(tmp_path / "mine.tsv", ("ཀཀ", "ཀ་ཀ"))

    [record] = normalize("ཀཀ།", lexicons={"abbreviation": lexicon}).change_log

    assert record.rule_id == f"{lexicon}:2"


def test_switching_off_a_rule_that_does_not_exist_is_an_error():
    with pytest.raises(ValueError, match="unknown rule id: ABB-9999"):
        normalize("ཐཾད།", disable=["ABB-9999"])


def test_a_word_list_can_be_extended(tmp_path):
    fixed = tmp_path / "fixed.txt"
    fixed.write_text("# mine\n\nབོད་གྱི་སྐད་\n", encoding="utf-8")

    result = fix_particles(PROSE, SEG, word_lists={"fixed-expressions": fixed})

    assert result.text == PROSE


def test_an_unknown_word_list_is_an_error(tmp_path):
    with pytest.raises(ValueError, match="unknown word list: 'nope'"):
        normalize("ཀ", word_lists={"nope": tmp_path / "x.txt"})


def test_the_command_line_takes_the_same_configuration(tmp_path):
    source, out = tmp_path / "in.txt", tmp_path / "out.txt"
    source.write_text("ཀཀ་ཁཁ་ཐཾད།", encoding="utf-8")
    first = write_lexicon(tmp_path / "1.tsv", ("ཀཀ", "ཀ་ཀ"))
    second = write_lexicon(tmp_path / "2.tsv", ("ཁཁ", "ཁ་ཁ"))

    status = main(
        ["normalize", str(source), "-o", str(out), "--types", "abbreviation"]
        + ["--abbreviation-lexicon", str(first)]
        + ["--abbreviation-lexicon", str(second)]
        + ["--disable", "ABB-0090"]
    )

    assert status == 0
    assert out.read_text(encoding="utf-8") == "ཀ་ཀ་ཁ་ཁ་ཐཾད།"
