from boortho import APPLIED
from tests.helpers import normalize_with


def test_abbreviation_is_expanded_and_recorded(tmp_path):
    text = "ཐཾད་ཀྱིས།"

    result = normalize_with(
        tmp_path, text, {"abbreviation": [("ཐཾད་", "ཐམས་ཅད་")]}, types="abbreviation"
    )

    assert result.text == "ཐམས་ཅད་ཀྱིས།"
    [record] = result.change_log
    assert record.id == 1
    assert (record.start, record.end) == (0, 3)
    assert record.source == "ཐཾད"
    assert record.target == "ཐམས་ཅད"
    assert record.replacement_type == "abbreviation"
    assert record.entry.lexicon == str(tmp_path / "abbreviation.tsv")
    assert record.entry.row == 2
    assert record.status == APPLIED
    assert record.builds_on is None


def test_entry_never_matches_part_of_a_syllable(tmp_path):
    text = "བཅོམ་ལྡན་འདས་"

    # ལྡ is the start of ལྡན, and ཅོམ the end of བཅོམ: neither is a whole syllable.
    result = normalize_with(
        tmp_path,
        text,
        {"abbreviation": [("ལྡ", "ཀ"), ("ཅོམ", "ཀ")]},
        types="abbreviation",
    )

    assert result.text == text
    assert result.change_log == []


def test_multi_syllable_entry_is_matched_and_longest_entry_wins(tmp_path):
    text = "དཀོན་མཆོག་གསུམ་ལ་དཀོན་པོ་"

    result = normalize_with(
        tmp_path,
        text,
        {
            "abbreviation": [
                ("དཀོན་", "ཀ་"),
                ("དཀོན་མཆོག་གསུམ་", "དཀོན་མཆོག་རྣམ་གསུམ་"),
                ("དཀོན་མཆོག་", "ཁ་"),
            ]
        },
        types="abbreviation",
    )

    assert result.text == "དཀོན་མཆོག་རྣམ་གསུམ་ལ་ཀ་པོ་"
    assert [(r.start, r.end, r.source) for r in result.change_log] == [
        (0, 14, "དཀོན་མཆོག་གསུམ"),
        (17, 21, "དཀོན"),
    ]
    assert [r.id for r in result.change_log] == [1, 2]


def test_multi_syllable_entry_does_not_match_across_a_shad(tmp_path):
    text = "དཀོན། མཆོག་"

    result = normalize_with(
        tmp_path, text, {"abbreviation": [("དཀོན་མཆོག་", "ཀ་")]}, types="abbreviation"
    )

    assert result.text == text


def test_text_outside_replacements_is_left_byte_for_byte_unchanged(tmp_path):
    text = "  ཐཾད༌།\r\nfoo ཐཾད་ ༄༅། །ཐཾད\tཐཾད་ཐཾད"

    result = normalize_with(
        tmp_path, text, {"abbreviation": [("ཐཾད་", "ཐམས་ཅད་")]}, types="abbreviation"
    )

    assert result.text == ("  ཐམས་ཅད༌།\r\nfoo ཐམས་ཅད་ ༄༅། །ཐམས་ཅད\tཐམས་ཅད་ཐམས་ཅད")
    assert len(result.change_log) == 5


def test_target_is_inserted_as_written_and_no_tsheg_is_added_or_removed(tmp_path):
    text = "ཕྱ༹ལོ་ཀ ཕྱ༹ལོ"

    # The target ends in a shad: it is inserted as written. The text's own
    # tsheg after the first match stays; no tsheg is added after the second.
    result = normalize_with(
        tmp_path,
        text,
        {"abbreviation": [("ཕྱ༹ལོ་", "ཕྱག་འཚལ་ལོ་།")]},
        types="abbreviation",
    )

    assert result.text == "ཕྱག་འཚལ་ལོ་།་ཀ ཕྱག་འཚལ་ལོ་།"


# Real entries from the bundled abbreviation lexicon (rows 8, 14 and 29), with
# their sources spelled out code point by code point. All three change under
# canonical decomposition: the lexicon types u (U+0F74) before the other vowel.
KUN_GZIGS = ("\u0f40\u0f74\u0f72\u0f42\u0f66\u0f0b", "ཀུན་གཟིགས་")
KLU_THEBS = ("\u0f40\u0fb3\u0f74\u0f7a\u0f56\u0f66\u0f0b", "ཀླུ་ཐེབས་")
GDUNG_DZIN = ("\u0f42\u0f51\u0f39\u0f74\u0f72\u0f53\u0f0b", "གདུང་འཛིན་")


def test_matching_ignores_encoding_and_positions_point_into_the_original(tmp_path):
    # The same three forms, typed differently:
    # - vowels in the other order (i before u);
    # - the vowel e typed before the subjoined la, which decomposition alone
    #   does not reorder;
    # - the tsa-phru typed after the vowels instead of before them.
    kun_gzigs = "\u0f40\u0f72\u0f74\u0f42\u0f66"
    klu_thebs = "\u0f40\u0f7a\u0fb3\u0f74\u0f56\u0f66"
    gdung_dzin = "\u0f42\u0f51\u0f72\u0f74\u0f39\u0f53"
    text = f"ཀ་{kun_gzigs}་{klu_thebs}་{gdung_dzin}།"

    result = normalize_with(
        tmp_path,
        text,
        {"abbreviation": [KUN_GZIGS, KLU_THEBS, GDUNG_DZIN]},
        types="abbreviation",
    )

    assert result.text == "ཀ་ཀུན་གཟིགས་ཀླུ་ཐེབས་གདུང་འཛིན།"
    assert [(r.start, r.end, r.source) for r in result.change_log] == [
        (2, 7, kun_gzigs),
        (8, 14, klu_thebs),
        (15, 21, gdung_dzin),
    ]


def test_precomposed_vowel_matches_its_decomposed_form(tmp_path):
    # U+0F73 is U+0F71 U+0F72 (long i).
    text = "\u0f68\u0f73\u0f0b\u0f40\u0f71\u0f72\u0f0b"

    result = normalize_with(
        tmp_path,
        text,
        {"abbreviation": [("\u0f68\u0f71\u0f72", "ཨི"), ("\u0f40\u0f73", "ཀི")]},
        types="abbreviation",
    )

    assert result.text == "ཨི་ཀི་"
    assert [(r.start, r.end) for r in result.change_log] == [(0, 2), (3, 6)]


def test_a_non_breaking_tsheg_separates_syllables_like_a_tsheg(tmp_path):
    # U+0F0C between the syllables of the text, U+0F0B in the entry.
    text = "ཀ༌ཁ།"

    result = normalize_with(
        tmp_path, text, {"abbreviation": [("ཀ་ཁ", "ག")]}, types="abbreviation"
    )

    assert result.text == "ག།"
    assert [(r.start, r.end, r.source) for r in result.change_log] == [(0, 3, text[:3])]


def test_a_trailing_non_breaking_tsheg_on_a_lexicon_form_is_stripped(tmp_path):
    text = "ཐཾད་ཀྱིས།"

    result = normalize_with(
        tmp_path, text, {"abbreviation": [("ཐཾད༌", "ཐམས་ཅད༌")]}, types="abbreviation"
    )

    assert result.text == "ཐམས་ཅད་ཀྱིས།"
    assert result.change_log[0].target == "ཐམས་ཅད"
