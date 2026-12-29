"""Variant-spelling normalization with the bundled lexicon.

These tests run on real entries in variant_spelling.tsv, not on made-up
lexicons, so they check the spellings the lexicon fixes as well as how the
pass works.
"""

from boortho import APPLIED, SUGGESTED, load_bundled_lexicon, normalize
from tests.helpers import bundled_row, normalize_bundled

BUNDLED = "boortho/lexicons/variant_spelling.tsv"


def test_variant_spelling_is_normalized_and_recorded():
    text = "ཀི་ཀུ་ཡིན།"

    result = normalize_bundled(text, "variant-spelling")

    assert result.text == "གི་གུ་ཡིན།"
    [record] = result.change_log
    assert (record.start, record.end) == (0, 5)
    assert (record.source, record.target) == ("ཀི་ཀུ", "གི་གུ")
    assert record.replacement_type == "variant-spelling"
    assert record.entry.lexicon == BUNDLED
    assert record.entry.row == bundled_row("variant-spelling", "ཀི་ཀུ")
    assert record.status == APPLIED
    assert record.builds_on is None


def test_ambiguous_variant_spelling_is_only_suggested():
    # ཀོང་ཅོ is also a modern word, so ཀོང་ཇོ is only suggested.
    text = "ཀོང་ཅོ།"

    result = normalize_bundled(text, "variant-spelling")

    assert result.text == text
    [record] = result.change_log
    assert (record.source, record.target) == ("ཀོང་ཅོ", "ཀོང་ཇོ")
    assert record.status == SUGGESTED


def test_longest_variant_spelling_entry_wins():
    # The lexicon has both ཨང་གསར and ཨང་གསར་སྦེ་ལེན.
    text = "ཨང་གསར་སྦེ་ལེན་ཨང་གསར།"

    result = normalize_bundled(text, "variant-spelling")

    assert result.text == "ཨང་བསར་པེ་ལེན་ཨང་བསར།"
    assert [(r.source, r.entry.row) for r in result.change_log] == [
        ("ཨང་གསར་སྦེ་ལེན", bundled_row("variant-spelling", "ཨང་གསར་སྦེ་ལེན")),
        ("ཨང་གསར", bundled_row("variant-spelling", "ཨང་གསར")),
    ]


def test_every_variant_spelling_source_is_matched_by_its_own_entry():
    # Every source in the lexicon, each as its own clause, in one text.
    entries = load_bundled_lexicon("variant-spelling").entries
    text = "། ".join(e.source for e in entries) + "།"

    # Not normalize_bundled: its round-trip check recurses once per record,
    # too deep for thousands of them. The exact text is checked below instead.
    result = normalize(text, types="variant-spelling")

    assert [(r.entry.row, r.source, r.status) for r in result.change_log] == [
        (e.row, e.source, SUGGESTED if e.ambiguous else APPLIED) for e in entries
    ]
    assert (
        result.text
        == "། ".join(e.source if e.ambiguous else e.target for e in entries) + "།"
    )


def test_variant_spelling_runs_after_archaic_and_positions_point_into_the_original():
    text = "ཀི་ཀུ་ཁ་མྱེད།"

    result = normalize_bundled(text, ["variant-spelling", "archaic"])

    assert result.text == "གི་གུ་ཁ་མེད།"
    # The archaic pass runs first, whatever the order of the text or of types.
    assert [(r.id, r.start, r.end, r.replacement_type) for r in result.change_log] == [
        (1, 6, 12, "archaic"),
        (2, 0, 5, "variant-spelling"),
    ]
