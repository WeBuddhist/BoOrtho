from boortho import normalize
from tests.helpers import assert_round_trip, write_lexicon


def normalize_with(tmp_path, text, *rows):
    lexicon = write_lexicon(tmp_path / "abbreviation.tsv", *rows)
    result = normalize(
        text,
        types=["abbreviation"],
        lexicons={"abbreviation": lexicon},
        replace=True,
    )
    assert_round_trip(text, result)
    return result


def test_ambiguous_entry_is_suggested_and_text_is_left_unchanged(tmp_path):
    text = "ཐཾད་ཀྱིས།"

    result = normalize_with(tmp_path, text, ("ཐཾད་", "ཐམས་ཅད་", "true"))

    assert result.text == text
    [record] = result.change_log
    assert record.status == "suggested"
    assert (record.start, record.end) == (0, 3)
    assert record.source == "ཐཾད"
    assert record.target == "ཐམས་ཅད"
    assert record.replacement_type == "abbreviation"
    assert record.entry.row == 2


def test_no_shorter_entry_is_tried_inside_an_ambiguous_match(tmp_path):
    text = "དཀོན་མཆོག་ལ་"

    # The ambiguous two-syllable entry is the longest match at 0. Neither the
    # shorter entry at the same position nor the one on its second syllable
    # is tried inside its span.
    result = normalize_with(
        tmp_path,
        text,
        ("དཀོན་", "ཀ་"),
        ("དཀོན་མཆོག་", "ཁ་", "true"),
        ("མཆོག་", "ག་"),
    )

    assert result.text == text
    assert [(r.start, r.end, r.source, r.status) for r in result.change_log] == [
        (0, 9, "དཀོན་མཆོག", "suggested"),
    ]


def test_applied_and_suggested_records_mix_and_positions_point_into_the_original(
    tmp_path,
):
    text = "ཐཾད་དཀོན་ཐཾད་དཀོན།"

    result = normalize_with(
        tmp_path,
        text,
        ("ཐཾད་", "ཐམས་ཅད་"),
        ("དཀོན་", "ཀ་", "true"),
    )

    assert result.text == "ཐམས་ཅད་དཀོན་ཐམས་ཅད་དཀོན།"
    assert [(r.id, r.start, r.end, r.source, r.status) for r in result.change_log] == [
        (1, 0, 3, "ཐཾད", "applied"),
        (2, 4, 8, "དཀོན", "suggested"),
        (3, 9, 12, "ཐཾད", "applied"),
        (4, 13, 17, "དཀོན", "suggested"),
    ]
