from boortho import normalize
from tests.helpers import assert_round_trip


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
