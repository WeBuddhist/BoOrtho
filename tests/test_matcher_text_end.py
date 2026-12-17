"""A text ending right after a user entry must not crash when a longer
bundled entry starts with the same syllable."""

from boortho import normalize
from boortho.canonical import TSHEG
from tests.helpers import FakeSegmenter, write_lexicon


def test_text_ending_after_two_syllable_user_entry(tmp_path):
    text = TSHEG.join(["ཀ", "ཁ"])
    lexicon = write_lexicon(tmp_path / "v.tsv", (text, "ཀ"))
    result = normalize(
        text,
        types=["variant-spelling"],
        lexicons={"variant-spelling": lexicon},
        segmenter=FakeSegmenter(word_spans=[(0, len(text))]),
    )
    assert result.text == "ཀ"
