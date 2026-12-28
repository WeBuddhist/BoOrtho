from importlib.resources import files

import pytest

from boortho import (
    bundled_lexicon_file,
    check_lexicons,
    load_bundled_lexicon,
)

HEADER = ["id", "source", "target", "ambiguous", "reference", "note"]


@pytest.mark.parametrize(
    "name, entries",
    [
        ("abbreviation.tsv", 337),
        ("old_tibetan.tsv", 37),
        ("archaic.tsv", 155),
        ("variant_spelling.tsv", 1055),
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
    assert len(lexicon.entries) == 337
    entry = lexicon.entries[91 - 2]
    assert (entry.source, entry.target, entry.row) == ("ཐཾད", "ཐམས་ཅད", 91)
    assert bundled_lexicon_file("variant-spelling").name == "variant_spelling.tsv"


def test_bundled_lexicons_pass_the_check_without_findings():
    lexicons = files("boortho") / "lexicons"

    findings = check_lexicons(
        [
            lexicons / "abbreviation.tsv",
            lexicons / "archaic.tsv",
            lexicons / "variant_spelling.tsv",
        ]
    )

    assert findings == []
