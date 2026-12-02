import pytest

from boortho import LexiconError, normalize
from tests.helpers import assert_round_trip, write_lexicon


def test_lexicon_needs_only_the_required_columns_in_any_order(tmp_path):
    # No reference or note column, columns reordered, CRLF line endings,
    # a trailing tsheg on the source only.
    lexicon = tmp_path / "abbreviation.tsv"
    lexicon.write_bytes("ambiguous\ttarget\tsource\r\nfalse\tཐམས་ཅད\tཐཾད་\r\n".encode())
    text = "ཐཾད་ལ"

    result = normalize(
        text, types=["abbreviation"], lexicons={"abbreviation": lexicon}, replace=True
    )

    assert_round_trip(text, result)
    assert result.text == "ཐམས་ཅད་ལ"
    assert result.change_log[0].entry.row == 2


@pytest.mark.parametrize(
    "rows, row, problem",
    [
        ([("", "ཁ")], 2, "source is empty"),
        ([("ཀ", "་")], 2, "target is empty"),
        ([("ཀx", "ཁ")], 2, "source 'ཀx' is not valid Tibetan"),
        ([("ཀ", "ྱ")], 2, "target 'ྱ' is not valid Tibetan"),
        ([("ཀ", "ཁ", "yes")], 2, "ambiguous must be"),
        ([("ཀ", "ཀ་")], 2, "source 'ཀ' equals its target"),
        ([("ཀ", "ཁ"), ("ཀ་", "ག")], 3, "duplicate source"),
        ([("ཀ", "ཁ"), ("ཁ", "ག")], 2, "target 'ཁ' is also a source"),
    ],
)
def test_a_user_lexicon_with_an_error_is_not_loaded(tmp_path, rows, row, problem):
    lexicon = write_lexicon(tmp_path / "broken.tsv", *rows)

    with pytest.raises(LexiconError) as error:
        normalize(
            "ཀ་ཁ།",
            types=["abbreviation"],
            lexicons={"abbreviation": lexicon},
            replace=True,
        )

    assert f"{lexicon}:{row}: error: {problem}" in str(error.value)


def test_a_user_lexicon_missing_a_column_is_not_loaded(tmp_path):
    lexicon = tmp_path / "columns.tsv"
    lexicon.write_text("source\ttarget\nཀ\tཁ\n", encoding="utf-8")

    with pytest.raises(LexiconError, match="missing column.*ambiguous"):
        normalize("ཀ།", types=["archaic"], lexicons={"archaic": lexicon})


def test_a_broken_user_lexicon_is_an_error_even_if_its_type_is_disabled(tmp_path):
    lexicon = write_lexicon(tmp_path / "broken.tsv", ("ཀ", "ཀ"))

    with pytest.raises(LexiconError, match="equals its target"):
        normalize("ཀ།", types=["abbreviation"], lexicons={"archaic": lexicon})


def test_a_missing_user_lexicon_is_an_error_even_if_its_type_is_disabled(tmp_path):
    with pytest.raises(OSError):
        normalize(
            "ཀ།", types=[], lexicons={"variant-spelling": tmp_path / "missing.tsv"}
        )
