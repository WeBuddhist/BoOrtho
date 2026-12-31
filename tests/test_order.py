"""The pass order: one table, and what depends on it."""

import pytest

from boortho import (
    DEFAULT_TYPES,
    PASS_ORDER,
    PASSES,
    REPLACEMENT_TYPES,
    find_matches,
    normalize,
)
from tests.helpers import RecordedTokenSegmenter, normalize_with


def test_the_order_of_the_passes():
    assert PASS_ORDER == (
        "visarga",
        "abbreviation",
        "tsheg",
        "parallel",
        "old-tibetan",
        "archaic",
        "variant-spelling",
        "look-alike",
        "homophone",
        "grammar",
        "particle",
    )
    assert REPLACEMENT_TYPES == (PASS_ORDER[1], *PASS_ORDER[4:-4])
    assert DEFAULT_TYPES == ("abbreviation", "archaic", "variant-spelling")


def test_every_pass_says_what_it_does_and_why_it_runs_there():
    assert all(spec.summary and spec.why_here for spec in PASSES)
    assert len({spec.id_prefix for spec in PASSES}) == len(PASSES)


def test_abbreviations_are_written_out_before_old_tibetan_is_read(tmp_path):
    result = normalize_with(
        tmp_path,
        "ཀ།",
        {"old-tibetan": [("ག", "ང")], "abbreviation": [("ཀ", "ག")]},
        types=["old-tibetan", "abbreviation"],
    )

    assert result.text == "ང།"
    assert [r.replacement_type for r in result.change_log] == [
        "abbreviation",
        "old-tibetan",
    ]


def test_old_tibetan_is_settled_before_the_word_lists(tmp_path):
    result = normalize_with(
        tmp_path,
        "ཀ།",
        {
            "variant-spelling": [("ང", "ཅ")],
            "archaic": [("ག", "ང")],
            "old-tibetan": [("ཀ", "ག")],
        },
        types=["variant-spelling", "archaic", "old-tibetan"],
    )

    assert result.text == "ཅ།"


def test_particles_run_last_and_link_to_what_they_build_on(tmp_path):
    # The abbreviation pass writes བོད, whose final letter then decides the
    # particle.
    from tests.helpers import write_lexicon

    lexicon = write_lexicon(tmp_path / "a.tsv", ("བདཾ", "བོད"))
    result = normalize(
        "བདཾ་གྱི་སྐད་ཡིག།",
        types=["particle", "abbreviation"],
        lexicons={"abbreviation": lexicon},
        replace=True,
        segmenter=RecordedTokenSegmenter(),
    )

    assert result.text == "བོད་ཀྱི་སྐད་ཡིག།"
    assert [(r.start, r.end, r.source, r.target) for r in result.change_log] == [
        (0, 3, "བདཾ", "བོད"),
        (4, 7, "གྱི", "ཀྱི"),
    ]


def test_old_tibetan_only_runs_when_asked_for():
    assert "old-tibetan" not in DEFAULT_TYPES
    assert all(m.replacement_type != "old-tibetan" for m in find_matches("མྱི་མྱེད་"))


def test_an_unknown_type_is_rejected():
    with pytest.raises(ValueError, match="unknown replacement type: 'archaics'"):
        normalize("ཀ", types=["archaics"])
