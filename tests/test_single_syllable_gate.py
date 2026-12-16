"""The single-syllable gate, the seam driven by a fake segmenter.

A single-syllable source form is applied only where its match is exactly one
whole segmented word; a match that falls inside a longer word is gated out. A
multi-syllable source is always applied, and never needs a segmenter. These
tests inject a `FakeSegmenter` with chosen word boundaries, so the gate's
decision is deterministic and no real backend is touched.
"""

import pytest

from boortho import SegmenterUnavailableError, find_matches, normalize
from boortho.canonical import TSHEG
from tests.helpers import FakeSegmenter, write_lexicon

# A two-syllable text: ཀ at (0, 1) and ཁ at (2, 3), tsheg between them.
TEXT = TSHEG.join(["ཀ", "ཁ"])
# ཀ and ཁ as one word, vs. each as its own word.
ONE_WORD = FakeSegmenter(word_spans=[(0, 3)])
TWO_WORDS = FakeSegmenter(word_spans=[(0, 1), (2, 3)])


class ExplodingSegmenter:
    """A segmenter that fails if used: proof the gate left it alone."""

    def word_spans(self, text):
        raise AssertionError("the segmenter must not be consulted")

    def sentence_spans(self, text):
        raise AssertionError("the segmenter must not be consulted")


def single_syllable_lexicon(tmp_path):
    """A user abbreviation lexicon with one single-syllable entry, ཀ -> ག."""
    return {"abbreviation": write_lexicon(tmp_path / "abbr.tsv", ("ཀ", "ག"))}


# (a) a single-syllable match inside a longer word is not applied / not applicable.


def test_normalize_skips_a_single_syllable_match_inside_a_longer_word(tmp_path):
    result = normalize(
        TEXT,
        types="abbreviation",
        lexicons=single_syllable_lexicon(tmp_path),
        replace=True,
        segmenter=ONE_WORD,
    )

    # ཀ sits inside the word ཀ་ཁ, so it is left alone: no rewrite, no record.
    assert result.text == TEXT
    assert result.change_log == []


def test_find_matches_marks_a_gated_out_match_not_applicable_but_keeps_it(tmp_path):
    matches = find_matches(
        TEXT,
        types="abbreviation",
        lexicons=single_syllable_lexicon(tmp_path),
        replace=True,
        segmenter=ONE_WORD,
    )

    # The match stays in the list, for full visibility, flagged not applicable.
    [match] = matches
    assert match.source == "ཀ"
    assert match.applicable is False


# (b) the same entry, where the syllable is a standalone word, is applied.


def test_normalize_applies_a_single_syllable_match_that_is_a_whole_word(tmp_path):
    result = normalize(
        TEXT,
        types="abbreviation",
        lexicons=single_syllable_lexicon(tmp_path),
        replace=True,
        segmenter=TWO_WORDS,
    )

    assert result.text == TSHEG.join(["ག", "ཁ"])
    assert [(r.source, r.target) for r in result.change_log] == [("ཀ", "ག")]


def test_find_matches_marks_a_whole_word_match_applicable(tmp_path):
    [match] = find_matches(
        TEXT,
        types="abbreviation",
        lexicons=single_syllable_lexicon(tmp_path),
        replace=True,
        segmenter=TWO_WORDS,
    )

    assert match.source == "ཀ"
    assert match.applicable is True


# (c) a multi-syllable entry is always applied, whatever the segmentation says.


def test_a_multi_syllable_entry_is_applied_regardless_of_segmentation(tmp_path):
    lexicons = {"abbreviation": write_lexicon(tmp_path / "abbr.tsv", ("ཀ་ཁ", "ག་ང"))}
    # A segmenter that, if consulted, would gate the whole span out -- but a
    # multi-syllable match never consults it.
    result = normalize(
        TEXT,
        types="abbreviation",
        lexicons=lexicons,
        replace=True,
        segmenter=ExplodingSegmenter(),
    )

    assert result.text == TSHEG.join(["ག", "ང"])
    assert [(r.source, r.target) for r in result.change_log] == [("ཀ་ཁ", "ག་ང")]


def test_find_matches_marks_a_multi_syllable_match_applicable_without_segmenting(
    tmp_path,
):
    lexicons = {"abbreviation": write_lexicon(tmp_path / "abbr.tsv", ("ཀ་ཁ", "ག་ང"))}

    [match] = find_matches(
        TEXT,
        types="abbreviation",
        lexicons=lexicons,
        replace=True,
        segmenter=ExplodingSegmenter(),
    )

    assert match.source == "ཀ་ཁ"
    assert match.applicable is True


# (d) when only multi-syllable entries are enabled, no segmenter is used.


def test_an_injected_segmenter_is_left_untouched_when_no_entry_is_single_syllable(
    tmp_path,
):
    lexicons = {"abbreviation": write_lexicon(tmp_path / "abbr.tsv", ("ཀ་ཁ", "ག་ང"))}

    # ExplodingSegmenter raises if its word_spans is called; reaching the end
    # proves the gate never segmented.
    normalize(
        TEXT,
        types="abbreviation",
        lexicons=lexicons,
        replace=True,
        segmenter=ExplodingSegmenter(),
    )
    find_matches(
        TEXT,
        types="abbreviation",
        lexicons=lexicons,
        replace=True,
        segmenter=ExplodingSegmenter(),
    )


def test_the_default_segmenter_is_not_built_when_no_entry_is_single_syllable(
    tmp_path, monkeypatch
):
    def must_not_build():
        raise AssertionError("default_segmenter must not be constructed")

    monkeypatch.setattr("boortho.matching.default_segmenter", must_not_build)
    lexicons = {"abbreviation": write_lexicon(tmp_path / "abbr.tsv", ("ཀ་ཁ", "ག་ང"))}

    # No segmenter injected: the gate would reach default_segmenter only if a
    # single-syllable entry made one necessary. None does, so it is never built.
    result = normalize(TEXT, types="abbreviation", lexicons=lexicons, replace=True)
    assert result.text == TSHEG.join(["ག", "ང"])

    matches = find_matches(TEXT, types="abbreviation", lexicons=lexicons, replace=True)
    assert all(m.applicable for m in matches)


# (e) a single-syllable entry with no available segmenter fails loudly.


def test_normalize_raises_when_a_single_syllable_gate_has_no_segmenter(
    tmp_path, monkeypatch
):
    def unavailable():
        raise SegmenterUnavailableError("no backend installed")

    monkeypatch.setattr("boortho.matching.default_segmenter", unavailable)

    with pytest.raises(SegmenterUnavailableError):
        normalize(
            TEXT,
            types="abbreviation",
            lexicons=single_syllable_lexicon(tmp_path),
            replace=True,
        )


def test_find_matches_raises_when_a_single_syllable_gate_has_no_segmenter(
    tmp_path, monkeypatch
):
    def unavailable():
        raise SegmenterUnavailableError("no backend installed")

    monkeypatch.setattr("boortho.matching.default_segmenter", unavailable)

    with pytest.raises(SegmenterUnavailableError):
        find_matches(
            TEXT,
            types="abbreviation",
            lexicons=single_syllable_lexicon(tmp_path),
            replace=True,
        )


# (f) multi-syllable chains still round-trip: the gate leaves them untouched.


def test_a_gated_out_syllable_does_not_block_a_multi_syllable_match_in_the_text(
    tmp_path,
):
    # ཀ (single syllable) and ཁ་ཀ (multi syllable) both match. With ཀ sitting
    # inside the first word, only the multi-syllable match is applied.
    text = TSHEG.join(["ཀ", "ཁ", "ཀ"])  # offsets: ཀ 0, ཁ 2, ཀ 4
    lexicons = {
        "abbreviation": write_lexicon(tmp_path / "abbr.tsv", ("ཀ", "ག"), ("ཁ་ཀ", "ང་ག"))
    }
    # ཀ་ཁ is one word (0-3); the trailing ཀ (4-5) is its own word.
    segmenter = FakeSegmenter(word_spans=[(0, 3), (4, 5)])

    matches = find_matches(
        text, types="abbreviation", lexicons=lexicons, replace=True, segmenter=segmenter
    )
    by_source = {(m.source, m.start): m.applicable for m in matches}
    # The leading ཀ (0-1) is gated out; the ཁ་ཀ match (2-5) is multi-syllable.
    assert by_source[("ཀ", 0)] is False
    assert by_source[("ཁ་ཀ", 2)] is True

    result = normalize(
        text, types="abbreviation", lexicons=lexicons, replace=True, segmenter=segmenter
    )
    assert result.text == TSHEG.join(["ཀ", "ང", "ག"])
    assert [r.source for r in result.change_log] == ["ཁ་ཀ"]


# (e) real segmenters return a word with its trailing tsheg; the match is the bare syllable.

TSHEG_TEXT = "དགུང་འདས་སོ།"  # the word དགུང་ (0, 5) stands alone
LONGER_TEXT = "དགུང་ལོ།"  # དགུང་ལོ (0, 8) is one longer word


def dgung_lexicon(tmp_path):
    return {"archaic": write_lexicon(tmp_path / "a.tsv", ("དགུང", "དགོང"))}


def test_a_standalone_word_with_its_trailing_tsheg_is_applied(tmp_path):
    result = normalize(
        TSHEG_TEXT,
        types="archaic",
        lexicons=dgung_lexicon(tmp_path),
        segmenter=FakeSegmenter(word_spans=[(0, 5), (5, 9)]),
    )

    assert result.text == "དགོང་འདས་སོ།"
    assert [r.target for r in result.change_log] == ["དགོང"]


def test_find_matches_marks_it_applicable_when_the_word_has_a_trailing_tsheg(tmp_path):
    (match,) = find_matches(
        TSHEG_TEXT,
        types="archaic",
        lexicons=dgung_lexicon(tmp_path),
        segmenter=FakeSegmenter(word_spans=[(0, 5), (5, 9)]),
    )

    assert match.applicable is True


def test_a_syllable_inside_a_longer_word_is_still_gated_out(tmp_path):
    result = normalize(
        LONGER_TEXT,
        types="archaic",
        lexicons=dgung_lexicon(tmp_path),
        segmenter=FakeSegmenter(word_spans=[(0, 8), (8, 9)]),
    )

    assert result.text == LONGER_TEXT
    assert result.change_log == []
