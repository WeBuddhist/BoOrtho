import pytest

from boortho import REPLACEMENT_TYPES, normalize
from tests.helpers import assert_round_trip, write_lexicon


def normalize_with(tmp_path, text, lexicon_rows, **kwargs):
    """Normalize with one small user lexicon per type, used alone."""
    lexicons = {
        replacement_type: write_lexicon(tmp_path / f"{replacement_type}.tsv", *rows)
        for replacement_type, rows in lexicon_rows.items()
    }
    result = normalize(text, lexicons=lexicons, replace=True, **kwargs)
    assert_round_trip(text, result)
    return result


@pytest.mark.parametrize("replacement_type", REPLACEMENT_TYPES)
def test_each_type_works_on_its_own(tmp_path, replacement_type):
    text = "ཀ་ཁ་ཀ།"

    result = normalize_with(
        tmp_path, text, {replacement_type: [("ཀ", "ག")]}, types=[replacement_type]
    )

    assert result.text == "ག་ཁ་ག།"
    assert [(r.start, r.end, r.replacement_type) for r in result.change_log] == [
        (0, 1, replacement_type),
        (4, 5, replacement_type),
    ]
    assert all(r.builds_on is None for r in result.change_log)


ONE_ENTRY_PER_TYPE = {
    "abbreviation": [("ཀ", "ཁ")],
    "archaic": [("ག", "ང")],
    "variant-spelling": [("ཅ", "ཆ")],
}


def test_all_three_types_are_enabled_by_default(tmp_path):
    text = "ཅ་ག་ཀ།"

    result = normalize_with(tmp_path, text, ONE_ENTRY_PER_TYPE)

    assert result.text == "ཆ་ང་ཁ།"
    # One record per replacement, in pass order, then text order.
    assert [(r.id, r.start, r.replacement_type) for r in result.change_log] == [
        (1, 4, "abbreviation"),
        (2, 2, "archaic"),
        (3, 0, "variant-spelling"),
    ]


@pytest.mark.parametrize(
    "types, expected",
    [
        (["abbreviation"], "ཅ་ག་ཁ།"),
        (["archaic"], "ཅ་ང་ཀ།"),
        (["variant-spelling"], "ཆ་ག་ཀ།"),
        (["abbreviation", "archaic"], "ཅ་ང་ཁ།"),
        (["abbreviation", "variant-spelling"], "ཆ་ག་ཁ།"),
        (["archaic", "variant-spelling"], "ཆ་ང་ཀ།"),
        ([], "ཅ་ག་ཀ།"),
    ],
)
def test_a_disabled_type_is_skipped(tmp_path, types, expected):
    text = "ཅ་ག་ཀ།"

    result = normalize_with(tmp_path, text, ONE_ENTRY_PER_TYPE, types=types)

    assert result.text == expected
    assert [r.replacement_type for r in result.change_log] == [
        t for t in REPLACEMENT_TYPES if t in types
    ]


def test_a_single_type_can_be_given_as_a_string(tmp_path):
    text = "ཅ་ག་ཀ།"

    result = normalize_with(tmp_path, text, ONE_ENTRY_PER_TYPE, types="archaic")

    assert result.text == "ཅ་ང་ཀ།"
    assert [r.replacement_type for r in result.change_log] == ["archaic"]


def test_passes_run_in_the_fixed_order_whatever_order_types_are_given(tmp_path):
    # Each pass rewrites what the pass before it wrote: ཀ → ག → ཅ → ཆ. Run in
    # any other order, the chain would stop early.
    text = "ཀ།"
    lexicon_rows = {
        "abbreviation": [("ཀ", "ག")],
        "archaic": [("ག", "ཅ")],
        "variant-spelling": [("ཅ", "ཆ")],
    }

    result = normalize_with(
        tmp_path,
        text,
        lexicon_rows,
        types=["variant-spelling", "archaic", "abbreviation"],
    )

    assert result.text == "ཆ།"
    assert [(r.replacement_type, r.source, r.target) for r in result.change_log] == [
        ("abbreviation", "ཀ", "ག"),
        ("archaic", "ག", "ཅ"),
        ("variant-spelling", "ཅ", "ཆ"),
    ]


def test_later_pass_positions_point_into_the_original_text(tmp_path):
    # The abbreviation pass lengthens the text on both sides of ག, so ག sits
    # at a different offset in the archaic pass's input than in the original.
    text = "ཀ་ག་ཀ།"

    result = normalize_with(
        tmp_path,
        text,
        {"abbreviation": [("ཀ", "ཀ་ཀ་ཀ")], "archaic": [("ག", "ང")]},
        types=["abbreviation", "archaic"],
    )

    assert result.text == "ཀ་ཀ་ཀ་ང་ཀ་ཀ་ཀ།"
    assert [(r.start, r.end, r.source) for r in result.change_log] == [
        (0, 1, "ཀ"),
        (4, 5, "ཀ"),
        (2, 3, "ག"),
    ]
    assert all(r.builds_on is None for r in result.change_log)


def records(result):
    return [
        (r.id, r.start, r.end, r.source, r.target, r.builds_on)
        for r in result.change_log
    ]


def test_record_inside_an_earlier_replacement_links_to_it_and_takes_its_span(
    tmp_path,
):
    text = "ཀ་ཐཾད་ཀྱིས།"
    lexicon_rows = {
        "abbreviation": [("ཐཾད", "ཐམས་ཅད")],
        "variant-spelling": [("ཅད", "ཅེད")],
    }

    result = normalize_with(tmp_path, text, lexicon_rows)

    assert result.text == "ཀ་ཐམས་ཅེད་ཀྱིས།"
    assert records(result) == [
        (1, 2, 5, "ཐཾད", "ཐམས་ཅད", None),
        (2, 2, 5, "ཅད", "ཅེད", 1),
    ]


def test_chain_across_three_passes_links_each_record_to_what_it_rewrote(tmp_path):
    text = "ཐཾད།"
    lexicon_rows = {
        "abbreviation": [("ཐཾད", "ཐམས་ཅད")],
        "archaic": [("ཅད", "ཅེད")],
        "variant-spelling": [("ཐམས", "ཐམ"), ("ཅེད", "ཅིད")],
    }

    result = normalize_with(tmp_path, text, lexicon_rows)

    assert result.text == "ཐམ་ཅིད།"
    # ཐམས was written by the abbreviation, ཅེད by the archaic replacement.
    assert records(result) == [
        (1, 0, 3, "ཐཾད", "ཐམས་ཅད", None),
        (2, 0, 3, "ཅད", "ཅེད", 1),
        (3, 0, 3, "ཐམས", "ཐམ", 1),
        (4, 0, 3, "ཅེད", "ཅིད", 2),
    ]


def test_match_straddling_an_earlier_replacement_spans_it_and_the_untouched_text(
    tmp_path,
):
    # ཐཾད is at 2-5 and ཀྱིས at 6-10. The variant-spelling match ཅད་ཀྱིས starts
    # inside the abbreviation's text and ends in untouched text.
    text = "ཀ་ཐཾད་ཀྱིས།"
    lexicon_rows = {
        "abbreviation": [("ཐཾད", "ཐམས་ཅད")],
        "variant-spelling": [("ཅད་ཀྱིས", "ཅད་ཀྱི")],
    }

    result = normalize_with(tmp_path, text, lexicon_rows)

    assert result.text == "ཀ་ཐམས་ཅད་ཀྱི།"
    assert records(result) == [
        (1, 2, 5, "ཐཾད", "ཐམས་ཅད", None),
        (2, 2, 10, "ཅད་ཀྱིས", "ཅད་ཀྱི", 1),
    ]


def test_match_covering_several_earlier_replacements_spans_them_all(tmp_path):
    # ཀཾ is at 0-2 and ཐཾད at 3-6. The match ཀུན་ཐམས covers all of the first
    # replacement's text and part of the second's; it links to the first.
    text = "ཀཾ་ཐཾད།"
    lexicon_rows = {
        "abbreviation": [("ཀཾ", "ཀུན"), ("ཐཾད", "ཐམས་ཅད")],
        "variant-spelling": [("ཀུན་ཐམས", "ཀུན་ཐམ")],
    }

    result = normalize_with(tmp_path, text, lexicon_rows)

    assert result.text == "ཀུན་ཐམ་ཅད།"
    assert records(result) == [
        (1, 0, 2, "ཀཾ", "ཀུན", None),
        (2, 3, 6, "ཐཾད", "ཐམས་ཅད", None),
        (3, 0, 6, "ཀུན་ཐམས", "ཀུན་ཐམ", 1),
    ]


def test_two_matches_straddling_one_earlier_replacement_share_one_span(tmp_path):
    # ཐཾད is at 2-5. One match takes the first half of its text with the
    # syllable before it (0-5), the other the second half with the syllable
    # after it (2-7). Their spans overlap, so both get the union.
    text = "ཀ་ཐཾད་ཁ།"
    lexicon_rows = {
        "abbreviation": [("ཐཾད", "ཐམས་ཅད")],
        "variant-spelling": [("ཀ་ཐམས", "ཀ་ཐམ"), ("ཅད་ཁ", "ཅེད་ཁ")],
    }

    result = normalize_with(tmp_path, text, lexicon_rows)

    assert result.text == "ཀ་ཐམ་ཅེད་ཁ།"
    assert records(result) == [
        (1, 2, 5, "ཐཾད", "ཐམས་ཅད", None),
        (2, 0, 7, "ཀ་ཐམས", "ཀ་ཐམ", 1),
        (3, 0, 7, "ཅད་ཁ", "ཅེད་ཁ", 1),
    ]


def test_later_match_inside_a_widened_span_takes_the_whole_span(tmp_path):
    # The archaic match ཅད་ཀྱིས widens to 2-10. The variant-spelling match ཐམས
    # sits in what is left of the abbreviation's text, which now stands for
    # 2-10 as a whole; it still links to the abbreviation that wrote it.
    text = "ཀ་ཐཾད་ཀྱིས།"
    lexicon_rows = {
        "abbreviation": [("ཐཾད", "ཐམས་ཅད")],
        "archaic": [("ཅད་ཀྱིས", "ཅད་ཀྱི")],
        "variant-spelling": [("ཐམས", "ཐམ")],
    }

    result = normalize_with(tmp_path, text, lexicon_rows)

    assert result.text == "ཀ་ཐམ་ཅད་ཀྱི།"
    assert records(result) == [
        (1, 2, 5, "ཐཾད", "ཐམས་ཅད", None),
        (2, 2, 10, "ཅད་ཀྱིས", "ཅད་ཀྱི", 1),
        (3, 2, 10, "ཐམས", "ཐམ", 1),
    ]


def test_suggestion_inside_an_earlier_replacement_links_to_it(tmp_path):
    text = "ཀ་ཐཾད་ཀྱིས།"
    lexicon_rows = {
        "abbreviation": [("ཐཾད", "ཐམས་ཅད")],
        "variant-spelling": [("ཅད", "ཅེད", "true")],
    }

    result = normalize_with(tmp_path, text, lexicon_rows)

    assert result.text == "ཀ་ཐམས་ཅད་ཀྱིས།"
    assert records(result) == [
        (1, 2, 5, "ཐཾད", "ཐམས་ཅད", None),
        (2, 2, 5, "ཅད", "ཅེད", 1),
    ]
    assert [r.status for r in result.change_log] == ["applied", "suggested"]


# Real entries copied from the bundled lexicons, so the chains below happen
# with real data without depending on where the rows sit in those files.
# Abbreviation row 331 (its source types u before e):
SKYE_RGU = ("\u0f66\u0f90\u0fb1\u0f74\u0f7a\u0f0b", "སྐྱེ་རྒུ་")
# Variant-spelling row 2112:
SKYE_DGU = ("སྐྱེ་རྒུ", "སྐྱེ་དགུ")
# Archaic row 142:
SBUN_PA = ("སྦུན་མ", "སྦུན་པ")
# Variant-spelling row 2252:
SPUN_PA = ("སྦུན་པ", "སྤུན་པ")


@pytest.mark.parametrize(
    "text, normalized, lexicon_rows",
    [
        # The abbreviation expands སྐྱེུ to སྐྱེ་རྒུ, which the variant
        # spelling rewrites to སྐྱེ་དགུ.
        (
            "སྐྱེུ།",
            "སྐྱེ་དགུ།",
            {"abbreviation": [SKYE_RGU], "variant-spelling": [SKYE_DGU]},
        ),
        # The archaic entry rewrites སྦུན་མ to སྦུན་པ, which the variant
        # spelling rewrites to སྤུན་པ.
        (
            "སྦུན་མ།",
            "སྤུན་པ།",
            {"archaic": [SBUN_PA], "variant-spelling": [SPUN_PA]},
        ),
    ],
)
def test_real_entries_chain_passes(tmp_path, text, normalized, lexicon_rows):
    result = normalize_with(tmp_path, text, lexicon_rows, types=list(lexicon_rows))

    assert result.text == normalized
    assert [r.replacement_type for r in result.change_log] == list(lexicon_rows)
    first, second = result.change_log
    assert (first.start, first.end) == (second.start, second.end) == (0, len(text) - 1)
    assert second.builds_on == first.id
