"""`boortho normalize`: normalization from the command line."""

import json

from boortho import APPLIED, SUGGESTED
from boortho.cli import main
from tests.helpers import write_lexicon

ONE_ENTRY_PER_TYPE = {
    "abbreviation": [("ཀ", "ཁ")],
    "archaic": [("ག", "ང")],
    "variant-spelling": [("ཅ", "ཆ")],
}


def lexicon_options(tmp_path, lexicon_rows):
    """Write one small lexicon per type and return the matching CLI options."""
    options = []
    for replacement_type, rows in lexicon_rows.items():
        path = write_lexicon(tmp_path / f"{replacement_type}.tsv", *rows)
        options += [f"--{replacement_type}-lexicon", str(path)]
    return options


def write_input(tmp_path, text):
    path = tmp_path / "in.txt"
    path.write_bytes(text.encode("utf-8"))
    return path


def read_changes(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def test_normalize_runs_all_types_and_writes_text_and_change_log(tmp_path):
    source = write_input(tmp_path, "ཅ་ག་ཀ།")
    out, changes = tmp_path / "out.txt", tmp_path / "changes.jsonl"

    status = main(
        [
            "normalize",
            str(source),
            "-o",
            str(out),
            "--changes",
            str(changes),
            *lexicon_options(tmp_path, ONE_ENTRY_PER_TYPE),
            "--replace",
        ]
    )

    assert status == 0
    assert out.read_bytes().decode("utf-8") == "ཆ་ང་ཁ།"
    abbreviation = str(tmp_path / "abbreviation.tsv")
    archaic = str(tmp_path / "archaic.tsv")
    variant = str(tmp_path / "variant-spelling.tsv")
    assert read_changes(changes) == [
        {
            "id": 1,
            "start": 4,
            "end": 5,
            "source": "ཀ",
            "target": "ཁ",
            "replacement_type": "abbreviation",
            "entry": {"lexicon": abbreviation, "row": 2, "id": f"{abbreviation}:2"},
            "status": APPLIED,
            "builds_on": None,
        },
        {
            "id": 2,
            "start": 2,
            "end": 3,
            "source": "ག",
            "target": "ང",
            "replacement_type": "archaic",
            "entry": {"lexicon": archaic, "row": 2, "id": f"{archaic}:2"},
            "status": APPLIED,
            "builds_on": None,
        },
        {
            "id": 3,
            "start": 0,
            "end": 1,
            "source": "ཅ",
            "target": "ཆ",
            "replacement_type": "variant-spelling",
            "entry": {"lexicon": variant, "row": 2, "id": f"{variant}:2"},
            "status": APPLIED,
            "builds_on": None,
        },
    ]


def test_types_limits_the_replacement_types(tmp_path):
    source = write_input(tmp_path, "ཅ་ག་ཀ།")
    out, changes = tmp_path / "out.txt", tmp_path / "changes.jsonl"

    status = main(
        [
            "normalize",
            str(source),
            "-o",
            str(out),
            "--changes",
            str(changes),
            "--types",
            "abbreviation, variant-spelling ",
            *lexicon_options(tmp_path, ONE_ENTRY_PER_TYPE),
            "--replace",
        ]
    )

    assert status == 0
    assert out.read_text(encoding="utf-8") == "ཆ་ག་ཁ།"
    assert [(r["id"], r["replacement_type"]) for r in read_changes(changes)] == [
        (1, "abbreviation"),
        (2, "variant-spelling"),
    ]


def test_user_lexicon_extends_the_bundled_one_and_suggestions_are_logged(tmp_path):
    source = write_input(tmp_path, "ཐཾད་ཀཀ་")
    user = write_lexicon(tmp_path / "mine.tsv", ("ཀཀ", "ཀ་ཀ", "true"))
    out, changes = tmp_path / "out.txt", tmp_path / "changes.jsonl"

    status = main(
        [
            "normalize",
            str(source),
            "-o",
            str(out),
            "--changes",
            str(changes),
            "--types",
            "abbreviation",
            "--abbreviation-lexicon",
            str(user),
        ]
    )

    assert status == 0
    # The bundled entry is applied; the user's ambiguous entry is only suggested.
    assert out.read_text(encoding="utf-8") == "ཐམས་ཅད་ཀཀ་"
    bundled = {
        "lexicon": "boortho/lexicons/abbreviation.tsv",
        "row": 91,
        "id": "ABB-0090",
    }
    assert [
        (r["source"], r["target"], r["entry"], r["status"])
        for r in read_changes(changes)
    ] == [
        ("ཐཾད", "ཐམས་ཅད", bundled, APPLIED),
        (
            "ཀཀ",
            "ཀ་ཀ",
            {"lexicon": str(user), "row": 2, "id": f"{user}:2"},
            SUGGESTED,
        ),
    ]


def test_an_unknown_type_is_an_error_and_nothing_is_written(tmp_path, capsys):
    source = write_input(tmp_path, "ཐཾད་")
    out, changes = tmp_path / "out.txt", tmp_path / "changes.jsonl"

    status = main(
        [
            "normalize",
            str(source),
            "-o",
            str(out),
            "--changes",
            str(changes),
            "--types",
            "abbreviation,abbreviations",
        ]
    )

    assert status != 0
    assert "unknown replacement type: 'abbreviations'" in capsys.readouterr().err
    assert not out.exists()
    assert not changes.exists()


def test_an_empty_type_is_an_error(tmp_path, capsys):
    source = write_input(tmp_path, "ཐཾད་")
    out = tmp_path / "out.txt"

    status = main(
        ["normalize", str(source), "-o", str(out), "--types", "abbreviation, ,archaic"]
    )

    assert status != 0
    assert "unknown replacement type: ''" in capsys.readouterr().err
    assert not out.exists()


def test_a_missing_input_file_is_an_error(tmp_path, capsys):
    out = tmp_path / "out.txt"

    status = main(["normalize", str(tmp_path / "missing.txt"), "-o", str(out)])

    assert status != 0
    assert "missing.txt" in capsys.readouterr().err
    assert not out.exists()


def test_without_an_output_file_the_text_goes_to_stdout_unchanged_around_replacements(
    tmp_path, capsysbinary
):
    source = write_input(tmp_path, "ཀ་ཁ།\r\nཁ་ཀ།\n")

    status = main(
        [
            "normalize",
            str(source),
            *lexicon_options(tmp_path, {"abbreviation": [("ཀ", "ག")]}),
            "--replace",
        ]
    )

    assert status == 0
    assert capsysbinary.readouterr().out == "ག་ཁ།\r\nཁ་ག།\n".encode("utf-8")


def test_line_endings_in_the_output_file_are_unchanged(tmp_path):
    source = write_input(tmp_path, "ཀ་ཁ།\r\nཁ་ཀ།\rཀ\n")
    out = tmp_path / "out.txt"

    status = main(
        [
            "normalize",
            str(source),
            "-o",
            str(out),
            *lexicon_options(tmp_path, {"abbreviation": [("ཀ", "ག")]}),
            "--replace",
        ]
    )

    assert status == 0
    assert out.read_bytes() == "ག་ཁ།\r\nཁ་ག།\rག\n".encode("utf-8")
