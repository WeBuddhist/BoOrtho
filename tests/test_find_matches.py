"""Tests for the public whole-text recognizer, `boortho.find_matches`."""

import pytest

from boortho import LexiconError, find_matches, load_bundled_lexicon
from boortho.canonical import TSHEG, canonicalize
from tests.helpers import write_lexicon


def test_every_match_span_indexes_the_original_text(tmp_path):
    lexicon = write_lexicon(tmp_path / "abbr.tsv", ("ཀཀ", "ཀ་ཀ"), ("ཁཁ", "ཁ་ཁ"))
    # Two in-set syllables, with an out-of-set syllable between them.
    text = TSHEG.join(["ཀཀ", "ཞཞ", "ཁཁ"])

    matches = find_matches(
        text, types="abbreviation", lexicons={"abbreviation": lexicon}, replace=True
    )

    assert [m.source for m in matches] == ["ཀཀ", "ཁཁ"]
    for match in matches:
        assert match.source == text[match.start : match.end]


def test_matches_are_returned_in_original_text_order_across_types(tmp_path):
    # The variant-spelling match sits earlier in the text than the abbreviation
    # one, so text order must win over REPLACEMENT_TYPES order.
    abbr = write_lexicon(tmp_path / "abbr.tsv", ("ཀཀ", "ཀ་ཀ"))
    variant = write_lexicon(tmp_path / "variant.tsv", ("ཁཁ", "ཁ་ཁ"))
    text = TSHEG.join(["ཁཁ", "ཞཞ", "ཀཀ"])

    matches = find_matches(
        text,
        types=["abbreviation", "variant-spelling"],
        lexicons={"abbreviation": abbr, "variant-spelling": variant},
        replace=True,
    )

    assert [m.replacement_type for m in matches] == [
        "variant-spelling",
        "abbreviation",
    ]
    assert [m.start for m in matches] == sorted(m.start for m in matches)


def test_one_span_recognized_by_two_types_is_reported_once_per_type(tmp_path):
    # The same source in two lexicons; both must be reported at the same span,
    # tie broken by REPLACEMENT_TYPES order (abbreviation before variant).
    abbr = write_lexicon(tmp_path / "abbr.tsv", ("ཀཀ", "ཀ་ཀ"))
    variant = write_lexicon(tmp_path / "variant.tsv", ("ཀཀ", "ཁཁ"))

    matches = find_matches(
        "ཀཀ",
        types=["abbreviation", "variant-spelling"],
        lexicons={"abbreviation": abbr, "variant-spelling": variant},
        replace=True,
    )

    assert [m.replacement_type for m in matches] == [
        "abbreviation",
        "variant-spelling",
    ]
    assert {(m.start, m.end) for m in matches} == {(0, 2)}
    assert [m.target for m in matches] == ["ཀ་ཀ", "ཁཁ"]


def test_a_text_with_no_matches_returns_an_empty_list(tmp_path):
    lexicon = write_lexicon(tmp_path / "abbr.tsv", ("ཀཀ", "ཀ་ཀ"))

    matches = find_matches(
        "ཞཞ་ཞཞ",
        types="abbreviation",
        lexicons={"abbreviation": lexicon},
        replace=True,
    )

    assert matches == []


def test_every_match_is_applicable(tmp_path):
    lexicon = write_lexicon(tmp_path / "abbr.tsv", ("ཀཀ", "ཀ་ཀ"), ("ཁཁ", "ཁ་ཁ"))
    text = TSHEG.join(["ཀཀ", "ཁཁ"])

    matches = find_matches(
        text, types="abbreviation", lexicons={"abbreviation": lexicon}, replace=True
    )

    assert len(matches) == 2
    assert all(m.applicable is True for m in matches)


def test_the_ambiguous_flag_is_surfaced(tmp_path):
    lexicon = write_lexicon(
        tmp_path / "abbr.tsv", ("ཀཀ", "ཀ་ཀ", "true"), ("ཁཁ", "ཁ་ཁ", "false")
    )
    text = TSHEG.join(["ཀཀ", "ཁཁ"])

    matches = find_matches(
        text, types="abbreviation", lexicons={"abbreviation": lexicon}, replace=True
    )

    assert {m.source: m.ambiguous for m in matches} == {"ཀཀ": True, "ཁཁ": False}


def test_types_narrows_which_lexicons_are_scanned(tmp_path):
    abbr = write_lexicon(tmp_path / "abbr.tsv", ("ཀཀ", "ཀ་ཀ"))
    archaic = write_lexicon(tmp_path / "archaic.tsv", ("ཁཁ", "ཁ་ཁ"))
    lexicons = {"abbreviation": abbr, "archaic": archaic}
    text = TSHEG.join(["ཀཀ", "ཁཁ"])

    both = find_matches(
        text, types=["abbreviation", "archaic"], lexicons=lexicons, replace=True
    )
    narrowed = find_matches(text, types="abbreviation", lexicons=lexicons, replace=True)

    assert sorted(m.replacement_type for m in both) == ["abbreviation", "archaic"]
    assert [m.replacement_type for m in narrowed] == ["abbreviation"]


def test_a_user_lexicon_extends_the_bundled_one(tmp_path):
    user = write_lexicon(tmp_path / "mine.tsv", ("ཀཀ", "ཀ་ཀ"))
    bundled = load_bundled_lexicon("abbreviation").entries[0]
    text = TSHEG.join([bundled.source, "ཀཀ"])

    matches = find_matches(text, types="abbreviation", lexicons={"abbreviation": user})

    by_source = {m.source: m for m in matches}
    # The user entry and the still-present bundled entry are both found.
    assert by_source["ཀཀ"].entry.lexicon == str(user)
    assert by_source[bundled.source].entry == bundled.ref


def test_replace_uses_the_user_lexicon_alone(tmp_path):
    user = write_lexicon(tmp_path / "mine.tsv", ("ཀཀ", "ཀ་ཀ"))
    bundled = load_bundled_lexicon("abbreviation").entries[0]
    text = TSHEG.join([bundled.source, "ཀཀ"])

    matches = find_matches(
        text, types="abbreviation", lexicons={"abbreviation": user}, replace=True
    )

    # Only the user entry is scanned, so the bundled source is not recognized.
    assert [m.source for m in matches] == ["ཀཀ"]


def test_a_broken_user_lexicon_errors_even_for_a_disabled_type(tmp_path):
    broken = tmp_path / "broken.tsv"
    broken.write_text("not\ta\tvalid\theader\n", encoding="utf-8")

    with pytest.raises(LexiconError):
        find_matches("ཀཀ", types="abbreviation", lexicons={"archaic": broken})


def test_an_unknown_type_is_rejected():
    with pytest.raises(ValueError, match="unknown replacement type"):
        find_matches("ཀཀ", types="made-up")


def test_a_bundled_entry_is_found_in_running_text():
    # A real bundled abbreviation entry, surrounded by out-of-set syllables, is
    # recognized with its span indexing the original text.
    entry = load_bundled_lexicon("abbreviation").entries[0]
    text = TSHEG.join(["ཞཞ", entry.source, "ཞཞ"])

    [match] = find_matches(text, types="abbreviation")

    assert match.replacement_type == "abbreviation"
    assert match.target == entry.target
    assert match.entry == entry.ref
    assert match.source == text[match.start : match.end]
    assert canonicalize(match.source) == canonicalize(entry.source)
    assert match.applicable is True
