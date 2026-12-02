from boortho import normalize
from tests.helpers import assert_round_trip, write_lexicon

BUNDLED = "boortho/lexicons/abbreviation.tsv"


def test_bundled_abbreviation_lexicon_is_used_by_default():
    text = "ཐཾད་ལ།"

    result = normalize(text, types=["abbreviation"])

    assert_round_trip(text, result)
    assert result.text == "ཐམས་ཅད་ལ།"
    [record] = result.change_log
    assert (record.entry.lexicon, record.entry.row) == (BUNDLED, 93)


def test_user_lexicon_extends_the_bundled_one_and_wins_on_a_clash(tmp_path):
    # ཐཾད is bundled only, ཀུནའ is in both, ཀཀ is the user's only.
    text = "ཐཾད་ཀུནའ་ཀཀ་"
    user = write_lexicon(tmp_path / "mine.tsv", ("ཀཀ་", "ཀ་ཀ་"), ("ཀུནའ", "ཀུན་དགའ་བོ"))

    result = normalize(text, types=["abbreviation"], lexicons={"abbreviation": user})

    assert_round_trip(text, result)
    assert result.text == "ཐམས་ཅད་ཀུན་དགའ་བོ་ཀ་ཀ་"
    assert [(r.entry.lexicon, r.entry.row) for r in result.change_log] == [
        (BUNDLED, 93),
        (str(user), 3),
        (str(user), 2),
    ]


def test_with_the_replace_flag_the_user_lexicon_is_used_alone(tmp_path):
    text = "ཐཾད་ཀཀ་"
    user = write_lexicon(tmp_path / "mine.tsv", ("ཀཀ་", "ཀ་ཀ་"))

    result = normalize(
        text, types=["abbreviation"], lexicons={"abbreviation": user}, replace=True
    )

    assert_round_trip(text, result)
    assert result.text == "ཐཾད་ཀ་ཀ་"
