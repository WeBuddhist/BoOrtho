"""The parallel pass: when it follows other texts, and the index it reads them from."""

import json

import pytest

from boortho import (
    DEFAULT_TYPES,
    SUGGESTED,
    Normalizer,
    explain,
    fix_parallels,
    normalize,
)
from boortho.cli import main

# Line 1 of a praise, and the same with a mistake in the fourth syllable.
RIGHT = "བླ་མའི་སྐུ་མདུན་དུ་གསོལ་བ་འདེབས།"
WRONG = "བླ་མའི་སྐུ་མངུན་དུ་གསོལ་བ་འདེབས།"


class FakePassages:
    """Other texts that have `readings` in the place of one syllable."""

    def __init__(self, syllable, **readings):
        self.syllable = syllable
        self.readings = readings

    def found(self, syllables):
        return [self.readings if s == self.syllable else {} for s in syllables]


def changes(text, passages, **options):
    result = fix_parallels(text, passages, **options)
    assert result.text == text  # it only suggests
    return [(c.source, c.target, c.rule_id, c.status) for c in result.change_log]


def test_what_other_texts_have_is_suggested():
    assert changes(WRONG, FakePassages("མངུན", མདུན=2)) == [
        ("མངུན", "མདུན", "PLL-PASSAGE", SUGGESTED)
    ]


@pytest.mark.parametrize(
    "readings, suggested",
    [
        ({"མདུན": 1}, False),  # one text is not enough
        ({"མདུན": 5, "མངུན": 2}, False),  # nor less than three times more
        ({"མདུན": 6, "མངུན": 2}, True),
        ({"ཞབས": 50}, False),  # another word
        ({"མངུན": 50}, False),
    ],
)
def test_how_many_texts_it_takes(readings, suggested):
    assert bool(changes(WRONG, FakePassages("མངུན", **readings))) == suggested


def test_the_most_frequent_reading_is_suggested():
    passages = FakePassages("མངུན", མདུན=4, མངོན=9)
    assert changes(WRONG, passages)[0][1] == "མངོན"


@pytest.mark.parametrize(
    "written, other, close",
    [
        ("ནི", "ན", True),
        ("ནི", "དང", False),
        ("བརྟན", "བསྟན", True),
        ("བཤགས", "གཤེགས", True),
        ("བསྐྱེད", "གནས", False),
    ],
)
def test_the_other_reading_must_look_like_the_same_word(written, other, close):
    passages = FakePassages(written, **{other: 9})
    assert bool(changes(f"ཀ་{written}་ཁ།", passages)) == close


def test_a_sign_of_emphasis_is_not_a_difference():
    assert changes("སྐུ་མདུན༵་དུ།", FakePassages("མདུན", མདུན=9)) == []


def test_the_rule_can_be_switched_off_and_is_explained():
    passages = FakePassages("མངུན", མདུན=9)
    assert changes(WRONG, passages, disable=["PLL-PASSAGE"]) == []
    assert explain("PLL-PASSAGE").status == "suggestion"


def test_there_are_no_texts_by_default():
    assert "parallel" not in DEFAULT_TYPES
    with pytest.raises(ValueError, match="boortho index"):
        normalize(WRONG, types=["parallel"])


# The index. Everything below needs numpy.


@pytest.fixture
def build(tmp_path):
    pytest.importorskip("numpy")
    from boortho.passage_index import PassageIndex, build_index

    def make(*texts, **options):
        build_index(texts, tmp_path / "index", **options)
        return PassageIndex(tmp_path / "index")

    return make


def test_a_corpus_is_indexed_and_read(build):
    index = build(RIGHT, RIGHT, RIGHT, WRONG)

    assert index.found(WRONG.rstrip("།").split("་"))[3] == {"མདུན": 3, "མངུན": 1}
    assert changes(WRONG, index)[0][:2] == ("མངུན", "མདུན")
    assert changes(RIGHT, index) == []
    assert index.about["texts"] == 4 and index.about["syllables"] == 32


def test_a_text_counts_once(build):
    index = build(RIGHT * 5, RIGHT)
    assert index.found(RIGHT.rstrip("།").split("་"))[3] == {"མདུན": 2}


def test_shads_lines_and_the_way_a_stack_is_typed_do_not_matter(build):
    index = build("བླ་མའི། །སྐུ་མདུན་\nདུ་གསོལ་བ་འདེབས", RIGHT.replace("བླ", "བླ༷"))
    assert changes(WRONG, index)


def test_one_mistake_does_not_hide_the_next(build):
    index = build(*["ཀ་ཁ་ག་ང་ཅ་ཆ་ཇ་ཉ་ཏ་ཐ"] * 3)
    assert [c[:2] for c in changes("ཀ་ཁ་ག་ང་ཅ་ཚ་ཇ་ཉ་ཏ་ཐ", index)] == [("ཚ", "ཆ")]
    found = changes("ཉ་ཀ་ཁ་ག་ང་ཙ་ཆ་ཇ་ཉ་ཏ་ཕ", index)
    assert [c[:2] for c in found] == [("ཙ", "ཅ")]


def test_a_passage_does_not_run_from_one_text_into_the_next(build):
    halves = ["ཀ་ཁ་ག་ང་", "ཅ་ཆ་ཇ་ཉ་"]
    index = build(*halves, *halves, *halves, RIGHT, RIGHT)
    assert not any(index.found("".join(halves).rstrip("་").split("་")))


def test_a_batch_may_end_anywhere(build, monkeypatch):
    from boortho import passage_index

    monkeypatch.setattr(passage_index, "_BATCH", 10)
    index = build("ཀ་ཁ", RIGHT, "", RIGHT, "ག", WRONG)
    found = index.found(RIGHT.rstrip("།").split("་"))
    assert found[3] == {"མདུན": 2, "མངུན": 1}
    assert index.about["texts"] == 6


def test_a_short_text_has_no_passage(build):
    index = build(RIGHT, RIGHT)
    assert changes("བླ་མ།", index) == []
    assert changes("", index) == []


def test_a_corpus_where_nothing_comes_twice_is_refused(build):
    with pytest.raises(ValueError, match="nothing to compare"):
        build(RIGHT)


def test_an_index_is_not_overwritten(build):
    build(RIGHT, RIGHT)
    with pytest.raises(FileExistsError):
        build(RIGHT, RIGHT)


def test_an_index_of_another_version_is_refused(build, tmp_path):
    build(RIGHT, RIGHT)
    (tmp_path / "index" / "index.json").write_text(json.dumps({"format": 0}))
    with pytest.raises(ValueError, match="another version"):
        Normalizer(types="parallel", passages=tmp_path / "index")


def test_nothing_is_left_of_the_sorting(build, tmp_path):
    build(RIGHT, RIGHT)
    assert sorted(p.name for p in (tmp_path / "index").iterdir()) == [
        "index.json",
        "keys.bin",
        "readings.bin",
        "syllables.txt",
        "texts.bin",
    ]


def test_the_commands(tmp_path, capsys):
    pytest.importorskip("numpy")
    corpus = tmp_path / "corpus"
    (corpus / "more").mkdir(parents=True)
    (corpus / "a.txt").write_text(RIGHT, "utf-8")
    (corpus / "more" / "b.txt").write_text(RIGHT, "utf-8")
    (corpus / "notes.md").write_text(WRONG, "utf-8")
    page = tmp_path / "page.txt"
    page.write_text(WRONG, "utf-8")
    index, log = str(tmp_path / "index"), tmp_path / "log.jsonl"

    assert main(["index", str(corpus), "-o", index]) == 0
    assert "2 texts, 16 syllables" in capsys.readouterr().err
    options = ["--types", "parallel", "--changes", str(log)]
    assert main(["normalize", str(page), "--passages", index, *options]) == 0
    assert json.loads(log.read_text("utf-8"))["target"] == "མདུན"
    capsys.readouterr()

    assert main(["normalize", str(page), *options]) == 2
    assert main(["normalize", str(page), "--passages", str(corpus), *options]) == 2
    assert main(["index", str(tmp_path / "missing.txt"), "-o", str(tmp_path / "x")]) == 2
    assert capsys.readouterr().err.count("boortho index") == 3
