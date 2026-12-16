"""Per-type functions: each equals normalize(types=[that type])."""

import pytest

import boortho
from boortho import (
    fix_abbreviations,
    fix_archaic,
    fix_particles,
    fix_variants,
    normalize,
)
from boortho.canonical import TSHEG
from tests.helpers import FakeSegmenter, write_lexicon

FUNCTIONS = {
    "abbreviation": fix_abbreviations,
    "variant-spelling": fix_variants,
    "archaic": fix_archaic,
}
TEXT = TSHEG.join(["ཀ", "ཁ"])
ONE_WORD = FakeSegmenter(word_spans=[(0, 3)])
TWO_WORDS = FakeSegmenter(word_spans=[(0, 1), (2, 3)])
# Padded: a text ending right after a 2-syllable user entry trips a pre-existing
# Matcher.find IndexError (a longer bundled entry's truncated slice), unrelated here.
PADDED = TSHEG.join(["ཀ", "ཁ", "ཅ"])
ARCHAIC_TEXT = "ཁ་མྱེད་པ། ཐོ་འཚམ་པ།"


def test_all_four_are_exported():
    for name in ("fix_abbreviations", "fix_variants", "fix_archaic", "fix_particles"):
        assert name in boortho.__all__
        assert callable(getattr(boortho, name))
    assert fix_particles is boortho.fix_particles


@pytest.mark.parametrize("replacement_type", FUNCTIONS)
def test_bundled_lexicon_equals_normalize(replacement_type):
    fn = FUNCTIONS[replacement_type]
    for text in (ARCHAIC_TEXT, "", "abc"):
        assert fn(text) == normalize(text, types=[replacement_type])


def test_bundled_archaic_actually_changes_text():
    result = fix_archaic(ARCHAIC_TEXT)
    assert result.text != ARCHAIC_TEXT
    assert result.change_log
    assert {r.replacement_type for r in result.change_log} == {"archaic"}


@pytest.mark.parametrize("replacement_type", FUNCTIONS)
@pytest.mark.parametrize("replace", [False, True])
def test_user_lexicon_equals_normalize(tmp_path, replacement_type, replace):
    path = write_lexicon(tmp_path / "u.tsv", ("ཀ་ཁ", "ག་ང"))
    expected = normalize(
        PADDED, types=[replacement_type], lexicons={replacement_type: path}, replace=replace
    )
    actual = FUNCTIONS[replacement_type](PADDED, lexicon=path, replace=replace)
    assert actual == expected
    assert actual.text == "ག་ང" + TSHEG + "ཅ"
    assert actual.change_log[0].replacement_type == replacement_type


@pytest.mark.parametrize("replacement_type", FUNCTIONS)
@pytest.mark.parametrize("segmenter", [ONE_WORD, TWO_WORDS])
def test_single_syllable_gate_equals_normalize(tmp_path, replacement_type, segmenter):
    path = write_lexicon(tmp_path / "u.tsv", ("ཀ", "ག"))
    expected = normalize(
        TEXT,
        types=[replacement_type],
        lexicons={replacement_type: path},
        replace=True,
        segmenter=segmenter,
    )
    actual = FUNCTIONS[replacement_type](TEXT, lexicon=path, replace=True, segmenter=segmenter)
    assert actual == expected
    if segmenter is ONE_WORD:
        assert actual.text == TEXT and actual.change_log == []
    else:
        assert actual.text.startswith("ག") and len(actual.change_log) == 1


def test_user_lexicon_for_other_type_is_not_used(tmp_path):
    path = write_lexicon(tmp_path / "u.tsv", ("ཀ་ཁ", "ག་ང"))
    assert fix_abbreviations(PADDED).text == PADDED
    assert fix_archaic(PADDED, lexicon=path, replace=True).text == "ག་ང" + TSHEG + "ཅ"
    assert fix_variants(PADDED).text == PADDED


def test_missing_user_lexicon_is_an_error(tmp_path):
    with pytest.raises(Exception) as via_fix:
        fix_archaic(TEXT, lexicon=tmp_path / "nope.tsv")
    with pytest.raises(Exception) as via_normalize:
        normalize(TEXT, types=["archaic"], lexicons={"archaic": tmp_path / "nope.tsv"})
    assert type(via_fix.value) is type(via_normalize.value)


def test_normalize_still_runs_all_types_in_fixed_order():
    assert normalize(ARCHAIC_TEXT) == normalize(
        ARCHAIC_TEXT, types=list(boortho.REPLACEMENT_TYPES)
    )
