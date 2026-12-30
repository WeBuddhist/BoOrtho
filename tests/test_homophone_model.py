"""How the two models are asked and their answers put together.

The models themselves are replaced by small fakes; `scripts/evaluate_homophones.py`
runs the real ones.
"""

import pytest

np = pytest.importorskip("numpy")

from boortho.homophone_model import EVERY, HomophoneModel  # noqa: E402

CONFIG = {
    "window": 256,
    "hidden": 3,
    "unknown": 1,
    "exact_not_told": 9,
    "candidates": 4,
}
# spelling, count, close sound, exact sound
TABLE = [
    ("<pad>", 0, 0, 0),
    ("<unk>", 0, 0, 0),
    ("<eos>", 0, 0, 0),
    ("<hid>", 0, 0, 0),
    ("བསྟན", 9, 1, 1),
    ("བརྟན", 5, 1, 1),
    ("དན", 4, 1, 2),
    ("པ", 9, 2, 3),
    ("།", 9, 0, 0),
]
ID = {row[0]: i for i, row in enumerate(TABLE)}


class FakeSession:
    """Gives every spelling the natural-log score it is told."""

    def __init__(self, **scores):
        self.scores = np.zeros(len(TABLE))
        for spelling, score in scores.items():
            self.scores[ID[spelling]] = score
        self.fed = []

    def run(self, outputs, feed):
        self.fed.append(feed)
        return [self.scores[feed["candidates"]]]


class FakeLanguageModel:
    def __init__(self, **scores):
        self.scores = scores
        self.read = []

    def score(self, sentence, bos, eos):
        self.read.append(sentence)
        return sum(self.scores.get(word, 0.0) for word in sentence.split())


def model(session, language_model=None):
    lines = ["spelling\tcount\tclose_sound\texact_sound"]
    lines += ["\t".join(map(str, row)) for row in TABLE]
    return HomophoneModel(
        session, language_model or FakeLanguageModel(), "\n".join(lines) + "\n", CONFIG
    )


def test_the_margin_is_in_log10_and_kenlm_counts_half():
    asked = model(FakeSession(བསྟན=2 * np.log(10)), FakeLanguageModel(བརྟན=-3.0))

    [judgement, _] = asked.judge(["བརྟན", "པ"], close=False)

    assert judgement.same.spelling == "བསྟན"
    assert judgement.same.margin == pytest.approx(2 + 0.5 * 3)
    assert judgement.close is None


def test_only_spellings_of_the_same_sound_are_compared():
    asked = model(FakeSession(དན=20.0))

    [judgement] = asked.judge(["བརྟན"], close=True)

    assert judgement.same is None or judgement.same.spelling == "བསྟན"
    assert judgement.close.spelling == "དན"


def test_the_spelling_in_the_text_is_kept_when_it_is_the_best_one():
    [judgement] = model(FakeSession(བསྟན=5.0)).judge(["བསྟན"], close=True)

    assert judgement.same is None and judgement.close is None


def test_a_syllable_the_model_does_not_know_is_not_judged_but_kenlm_reads_it():
    language_model = FakeLanguageModel()
    asked = model(FakeSession(བསྟན=5.0), language_model)

    [unknown, _] = asked.judge(["ཀྵཀྵ", "བརྟན"], close=False)

    assert unknown.same is None
    assert "ཀྵཀྵ བསྟན" in language_model.read


def test_each_syllable_is_hidden_once_while_its_neighbours_are_read():
    session = FakeSession()
    model(session).judge(["བསྟན"] * 20, close=False)

    [feed] = session.fed
    hidden = feed["spelling"] == CONFIG["hidden"]
    assert hidden.shape == (EVERY, 20)
    assert (hidden.sum(axis=0) == 1).all()
    assert (feed["exact"] == 1).all()  # the exact sound is told


def test_the_exact_sound_is_not_told_when_close_ones_are_compared():
    session = FakeSession()
    model(session).judge(["བསྟན"] * 3, close=True)

    [_, feed] = session.fed
    hidden = feed["spelling"] == CONFIG["hidden"]
    assert (feed["exact"][hidden] == CONFIG["exact_not_told"]).all()
    assert (feed["exact"][~hidden] == 1).all()


@pytest.mark.parametrize("length", [1, 255, 256, 257, 480, 481, 1000])
def test_a_long_text_is_read_in_windows_and_every_syllable_judged_once(length):
    session = FakeSession(བསྟན=5.0)

    judgements = model(session).judge(["བརྟན"] * length, close=False)

    assert len(judgements) == length
    assert all(j.same.spelling == "བསྟན" for j in judgements)
    assert sum(len(feed["position"]) for feed in session.fed) == length
    assert all(feed["spelling"].shape[1] <= 256 for feed in session.fed)
