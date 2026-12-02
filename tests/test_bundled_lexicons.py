from importlib.resources import files

import pytest

from boortho import (
    ERROR,
    WARNING,
    bundled_lexicon_file,
    check_lexicons,
    load_bundled_lexicon,
)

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


def test_bundled_lexicons_can_be_loaded_by_replacement_type():
    # As Pydurma loads them from the installed package.
    lexicon = load_bundled_lexicon("abbreviation")

    assert lexicon.name == "boortho/lexicons/abbreviation.tsv"
    assert len(lexicon.entries) == 350
    entry = lexicon.entries[93 - 2]
    assert (entry.source, entry.target, entry.row) == ("ཐཾད", "ཐམས་ཅད", 93)
    assert bundled_lexicon_file("variant-spelling").name == "variant_spelling.tsv"


def test_bundled_lexicons_pass_the_check_with_one_known_warning():
    lexicons = files("boortho") / "lexicons"

    findings = check_lexicons(
        [
            lexicons / "abbreviation.tsv",
            lexicons / "archaic.tsv",
            lexicons / "variant_spelling.tsv",
        ]
    )

    assert [f for f in findings if f.severity == ERROR] == []
    [warning] = [f for f in findings if f.severity == WARNING]
    assert warning.lexicon.endswith("variant_spelling.tsv")
    assert "'གསུབ'" in warning.message
    assert "abbreviation.tsv" in warning.message
