from importlib.resources import files

import pytest

from boortho import ERROR, WARNING, check_lexicons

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
