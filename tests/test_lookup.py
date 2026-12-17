"""Tests for the public single-form recognizer, `boortho.lookup`."""

import unicodedata

import pytest

from boortho import LexiconError, load_bundled_lexicon, lookup
from boortho.canonical import TSHEG, canonicalize
from tests.helpers import write_lexicon


def test_a_form_found_in_one_lexicon_returns_its_type_target_ref_and_strings():
    # A real bundled abbreviation entry; its row is not hard-coded.
    entry = load_bundled_lexicon("abbreviation").entries[0]

    result = lookup(entry.source, types="abbreviation")

    assert result.in_set is True
    [match] = result.matches
    assert match.replacement_type == "abbreviation"
    assert match.target == entry.target
    assert match.ambiguous == entry.ambiguous
    assert match.entry == entry.ref
    assert (match.entry.lexicon, match.entry.row) == (
        "boortho/lexicons/abbreviation.tsv",
        entry.row,
    )
    assert match.reference == entry.reference
    assert match.note == entry.note


def test_a_single_syllable_bundled_form_is_recognized():
    entry = next(
        e for e in load_bundled_lexicon("archaic").entries if TSHEG not in e.source
    )

    result = lookup(entry.source, types="archaic")

    assert result.in_set is True
    [match] = result.matches
    assert match.target == entry.target
    assert match.entry == entry.ref


def test_a_form_in_no_lexicon_is_not_in_the_set():
    result = lookup("ཀཀཀཀ")

    assert result.in_set is False
    assert result.matches == []


def test_a_form_in_two_lexicons_returns_both_in_replacement_type_order(tmp_path):
    # The same source in a variant-spelling and an abbreviation lexicon;
    # abbreviation comes first in REPLACEMENT_TYPES.
    abbr = write_lexicon(tmp_path / "abbr.tsv", ("ཀཀ", "ཀ་ཀ"))
    variant = write_lexicon(tmp_path / "variant.tsv", ("ཀཀ", "ཁཁ"))

    result = lookup(
        "ཀཀ",
        types=["abbreviation", "variant-spelling"],
        lexicons={"abbreviation": abbr, "variant-spelling": variant},
        replace=True,
    )

    assert result.in_set is True
    assert [m.replacement_type for m in result.matches] == [
        "abbreviation",
        "variant-spelling",
    ]
    assert [m.target for m in result.matches] == ["ཀ་ཀ", "ཁཁ"]


def test_a_trailing_tsheg_does_not_cause_a_miss():
    entry = load_bundled_lexicon("abbreviation").entries[0]
    assert TSHEG not in entry.source[-1:]  # stored without a trailing tsheg

    result = lookup(entry.source + TSHEG, types="abbreviation")

    assert result.in_set is True
    assert result.matches[0].entry == entry.ref


def test_a_differently_normalized_but_equivalent_form_matches():
    # A bundled entry whose composed (NFC) form differs byte-for-byte from the
    # stored source but canonicalizes to the same thing must still match.
    for replacement_type in ("abbreviation", "archaic", "variant-spelling"):
        for entry in load_bundled_lexicon(replacement_type).entries:
            composed = unicodedata.normalize("NFC", entry.source)
            if composed != entry.source and canonicalize(composed) == canonicalize(
                entry.source
            ):
                result = lookup(composed, types=replacement_type)
                assert result.in_set is True
                assert result.matches[0].entry == entry.ref
                return
    pytest.skip("no bundled entry differs under NFC")


def test_types_narrows_which_lexicons_are_consulted(tmp_path):
    abbr = write_lexicon(tmp_path / "abbr.tsv", ("ཀཀ", "ཀ་ཀ"))
    archaic = write_lexicon(tmp_path / "archaic.tsv", ("ཀཀ", "ཁཁ"))
    lexicons = {"abbreviation": abbr, "archaic": archaic}

    both = lookup(
        "ཀཀ", types=["abbreviation", "archaic"], lexicons=lexicons, replace=True
    )
    narrowed = lookup("ཀཀ", types="abbreviation", lexicons=lexicons, replace=True)

    assert [m.replacement_type for m in both.matches] == ["abbreviation", "archaic"]
    assert [m.replacement_type for m in narrowed.matches] == ["abbreviation"]


def test_a_user_lexicon_extends_the_bundled_one(tmp_path):
    user = write_lexicon(tmp_path / "mine.tsv", ("ཀཀ", "ཀ་ཀ"))
    bundled = load_bundled_lexicon("abbreviation").entries[0]

    user_result = lookup("ཀཀ", types="abbreviation", lexicons={"abbreviation": user})
    bundled_result = lookup(
        bundled.source, types="abbreviation", lexicons={"abbreviation": user}
    )

    assert user_result.in_set is True
    assert user_result.matches[0].target == "ཀ་ཀ"
    assert user_result.matches[0].entry.lexicon == str(user)
    # The bundled entry is still found when the user lexicon only extends it.
    assert bundled_result.matches[0].entry == bundled.ref


def test_replace_uses_the_user_lexicon_alone(tmp_path):
    user = write_lexicon(tmp_path / "mine.tsv", ("ཀཀ", "ཀ་ཀ"))
    bundled = load_bundled_lexicon("abbreviation").entries[0]

    assert (
        lookup(
            bundled.source,
            types="abbreviation",
            lexicons={"abbreviation": user},
            replace=True,
        ).in_set
        is False
    )
    assert (
        lookup(
            "ཀཀ", types="abbreviation", lexicons={"abbreviation": user}, replace=True
        ).in_set
        is True
    )


def test_an_ambiguous_entry_is_reported_as_ambiguous(tmp_path):
    user = write_lexicon(tmp_path / "mine.tsv", ("ཀཀ", "ཀ་ཀ", "true"))

    result = lookup(
        "ཀཀ", types="abbreviation", lexicons={"abbreviation": user}, replace=True
    )

    assert result.matches[0].ambiguous is True


def test_an_unknown_type_is_rejected():
    with pytest.raises(ValueError, match="unknown replacement type"):
        lookup("ཀཀ", types="made-up")


def test_a_broken_user_lexicon_errors_even_for_a_disabled_type(tmp_path):
    broken = tmp_path / "broken.tsv"
    broken.write_text("not\ta\tvalid\theader\n", encoding="utf-8")

    with pytest.raises(LexiconError):
        lookup("ཀཀ", types="abbreviation", lexicons={"archaic": broken})
