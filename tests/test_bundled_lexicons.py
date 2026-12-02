from importlib.resources import files

import pytest

HEADER = ["source", "target", "ambiguous", "reference", "note"]


@pytest.mark.parametrize(
    "name, entries",
    [
        ("abbreviation.tsv", 350),
        ("archaic.tsv", 163),
        ("variant_spelling.tsv", 2393),
    ],
)
def test_bundled_lexicon_can_be_read_from_the_package(name, entries):
    resource = files("boortho") / "lexicons" / name

    lines = resource.read_text(encoding="utf-8").splitlines()

    assert lines[0].split("\t") == HEADER
    assert len(lines) - 1 == entries
