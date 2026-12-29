"""Archaic normalization with the bundled lexicon.

These tests run on real entries in archaic.tsv, not on made-up lexicons, so
they check the spellings the lexicon fixes as well as how the pass works.
"""

from boortho import APPLIED, SUGGESTED, load_bundled_lexicon, normalize
from tests.helpers import bundled_row, normalize_bundled

BUNDLED = "boortho/lexicons/archaic.tsv"


def test_archaic_word_is_modernized_and_recorded():
    text = "ཁ་མྱེད་པ།"

    result = normalize_bundled(text, "archaic")

    assert result.text == "ཁ་མེད་པ།"
    [record] = result.change_log
    assert (record.start, record.end) == (0, 6)
    assert (record.source, record.target) == ("ཁ་མྱེད", "ཁ་མེད")
    assert record.replacement_type == "archaic"
    assert record.entry.lexicon == BUNDLED
    assert record.entry.row == bundled_row("archaic", "ཁ་མྱེད")
    assert record.status == APPLIED
    assert record.builds_on is None


def test_ambiguous_archaic_word_is_only_suggested():
    # ཐོ་འཚམ་པ is also a modern word, so མཐོ་འཚམ་པ is only suggested.
    text = "ཐོ་འཚམ་པ།"

    result = normalize_bundled(text, "archaic")

    assert result.text == text
    [record] = result.change_log
    assert (record.source, record.target) == ("ཐོ་འཚམ་པ", "མཐོ་འཚམ་པ")
    assert record.status == SUGGESTED


def test_archaic_form_is_not_matched_inside_its_modern_form():
    # Archaic ལྐུག becomes ལྐུགས; the modern ལྐུགས is left alone.
    # Archaic ཁུམས becomes འཁུམས; ཁུམས inside the modern འཁུམས is left alone.
    text = "ལྐུག་དང་ལྐུགས། འཁུམས་ཁུམས།"

    result = normalize_bundled(text, "archaic")

    assert result.text == "ལྐུགས་དང་ལྐུགས། འཁུམས་འཁུམས།"
    assert [(r.start, r.end, r.source) for r in result.change_log] == [
        (0, 4, "ལྐུག"),
        (21, 25, "ཁུམས"),
    ]


def test_longest_archaic_entry_wins():
    # The lexicon has both ཡན་ཅད and ཡན་ཅད་དུ.
    text = "ཡན་ཅད་དུ་ཡན་ཅད།"

    result = normalize_bundled(text, "archaic")

    assert result.text == "ཡན་ཆད་དུ་ཡན་ཆད།"
    assert [(r.source, r.entry.row) for r in result.change_log] == [
        ("ཡན་ཅད་དུ", bundled_row("archaic", "ཡན་ཅད་དུ")),
        ("ཡན་ཅད", bundled_row("archaic", "ཡན་ཅད")),
    ]


def test_every_archaic_source_is_matched_by_its_own_entry():
    # Every source in the lexicon, each as its own clause, in one text.
    entries = load_bundled_lexicon("archaic").entries
    text = "། ".join(e.source for e in entries) + "།"

    result = normalize_bundled(text, "archaic")

    assert [(r.entry.row, r.source, r.status) for r in result.change_log] == [
        (e.row, e.source, SUGGESTED if e.ambiguous else APPLIED) for e in entries
    ]
    assert (
        result.text
        == "། ".join(e.source if e.ambiguous else e.target for e in entries) + "།"
    )


def test_archaic_pass_alone_leaves_variant_spellings():
    # ཀ་ཆ is a variant spelling, not an archaic one.
    text = "ཀ་ཆ་ཁ་མྱེད།"

    result = normalize(text, types="archaic")

    assert result.text == "ཀ་ཆ་ཁ་མེད།"
    assert [r.replacement_type for r in result.change_log] == ["archaic"]
