"""`boortho check`: the lexicon check from the command line."""

from boortho.cli import main
from tests.helpers import write_lexicon


def test_check_exits_zero_on_a_clean_lexicon(tmp_path, capsys):
    lexicon = write_lexicon(tmp_path / "clean.tsv", ("ཐཾད་", "ཐམས་ཅད་"))

    status = main(["check", str(lexicon)])

    assert status == 0
    assert capsys.readouterr().out == "0 error(s), 0 warning(s)\n"


def test_check_prints_each_error_and_exits_non_zero(tmp_path, capsys):
    lexicon = write_lexicon(
        tmp_path / "broken.tsv",
        ("ཐཾད", "ཐམས་ཅད"),
        ("ཐཾད་", "ཐམད", "yes"),
    )

    status = main(["check", str(lexicon)])

    out = capsys.readouterr().out
    assert status != 0
    assert f"{lexicon}:3: error: duplicate source" in out
    assert f"{lexicon}:3: error: ambiguous must be" in out
    assert out.endswith("2 error(s), 0 warning(s)\n")


def test_check_prints_warnings_but_exits_zero(tmp_path, capsys):
    first = write_lexicon(tmp_path / "one.tsv", ("ཐཾད", "ཐམས་ཅད"))
    second = write_lexicon(tmp_path / "two.tsv", ("ཐཾད", "ཐམད"))

    status = main(["check", str(first), str(second)])

    out = capsys.readouterr().out
    assert status == 0
    assert f"{second}:2: warning: " in out
    assert out.endswith("0 error(s), 1 warning(s)\n")


def test_check_with_no_files_checks_the_bundled_lexicons(capsys):
    status = main(["check"])

    out = capsys.readouterr().out
    assert status == 0
    assert "variant_spelling.tsv:" in out
    assert out.endswith("0 error(s), 1 warning(s)\n")
