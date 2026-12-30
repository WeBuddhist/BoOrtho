"""How the two models of the tsheg pass are asked and put together.

The models themselves are replaced by small fakes; `scripts/evaluate_tshegs.py`
runs the real ones.
"""

import math

import pytest

np = pytest.importorskip("numpy")

from boortho.tsheg_model import (
    DOUBT,
    KENLM_WEIGHT,
    OVERLAP,
    WINDOW,
    LetterTshegModel,
)

LETTERS = "ཀཁགང"


class FakeSession:
    """Answers with `odds` for a letter, and remembers what it was given."""

    def __init__(self, **odds):
        self.odds = np.zeros(len(LETTERS) + 2, np.float32)
        for letter, value in odds.items():
            self.odds[LETTERS.index(letter) + 2] = value * math.log(10)
        self.fed = []

    def run(self, outputs, feed):
        self.fed.append(feed)
        return [self.odds[feed["letter"]]]


class FakeLanguageModel:
    def __init__(self, **scores):
        self.scores = scores
        self.read = []

    def score(self, sentence, bos, eos):
        self.read.append(sentence)
        return self.scores.get(sentence.replace(" ", "_"), 0.0)


def test_kenlm_adds_what_the_change_gains():
    lm = FakeLanguageModel(ཀ_ཁ_ག=-1.0, ཀཁ_ག=-4.0)
    model = LetterTshegModel(FakeSession(ཁ=0.5, ག=9), lm, LETTERS)

    scores = model.judge("ཀཁག", [2, 0, 1])

    assert scores[1] == pytest.approx(0.5 + KENLM_WEIGHT * 3)
    assert scores[2] == pytest.approx(9)  # there is no doubt: KenLM is not asked
    assert sorted(lm.read) == ["ཀ ཁ ག", "ཀཁ ག"]


def test_removing_a_tsheg_is_scored_the_other_way():
    lm = FakeLanguageModel(ཀ_ཁ=-4.0, ཀཁ=-1.0)
    model = LetterTshegModel(FakeSession(ཁ=0.5), lm, LETTERS)

    assert model.judge("ཀཁ", [2, 1])[1] == pytest.approx(0.5 - KENLM_WEIGHT * 3)


def test_kenlm_reads_four_syllables_on_each_side_and_shads():
    lm = FakeLanguageModel()
    model = LetterTshegModel(FakeSession(ཀ=DOUBT - 1, ང=1), lm, LETTERS)

    model.judge("ཀཀཀཀཀཀང" + "ཀཀཀཀཀ", [2, 1, 1, 1, 1, 2, 0] + [1, 1, 1, 1, 1])

    assert "ཀ ཀ ཀ ། ཀང ཀ ཀ ཀ" in lm.read
    assert "ཀ ཀ ཀ ། ཀ ང ཀ ཀ ཀ" in lm.read


def test_a_letter_that_is_not_known_has_its_own_number():
    session = FakeSession()
    LetterTshegModel(session, FakeLanguageModel(), LETTERS).judge("ཀྵ", [2, 0])

    assert session.fed[0]["letter"].tolist() == [[2, 1]]


def test_a_long_text_is_read_in_windows_that_overlap():
    class Counting:
        """Answers with the place of each letter in its window."""

        def run(self, outputs, feed):
            shape = feed["letter"].shape
            return [np.broadcast_to(np.arange(shape[1], dtype=np.float32), shape)]

    length = 3 * WINDOW + 7
    model = LetterTshegModel(Counting(), FakeLanguageModel(), LETTERS)
    places = model._odds("ཀ" * length, [2] * length)

    assert places[: WINDOW - OVERLAP].tolist() == list(range(WINDOW - OVERLAP))
    assert min(places[WINDOW:]) >= OVERLAP  # no letter is judged without context
