"""Thin integration test: the engine on a real segmenter. Skipped when botok is not installed."""

import importlib.util

import pytest

from boortho import TaggedSegmenter
from boortho.particles import apply_particles
from boortho.segment import BotokSegmenter

botok_installed = importlib.util.find_spec("botok") is not None


def test_the_recorded_fake_is_a_tagged_segmenter():
    from tests.helpers import RecordedTokenSegmenter

    assert isinstance(RecordedTokenSegmenter(), TaggedSegmenter)


@pytest.mark.skipif(not botok_installed, reason="botok is not installed")
def test_python_botok_fixes_a_wrong_genitive():
    segmenter = BotokSegmenter()
    assert isinstance(segmenter, TaggedSegmenter)

    report = apply_particles("བོད་གྱི་སྐད་ཡིག།", segmenter)

    assert report.text == "བོད་ཀྱི་སྐད་ཡིག།"


botok_rs_installed = importlib.util.find_spec("botok_rs") is not None


@pytest.mark.skipif(not botok_rs_installed, reason="botok-rs is not installed")
def test_botok_rs_fixes_a_wrong_genitive():
    from boortho.segment import BotokRsSegmenter

    segmenter = BotokRsSegmenter()
    assert isinstance(segmenter, TaggedSegmenter)

    report = apply_particles("བོད་གྱི་སྐད་ཡིག།", segmenter)

    assert report.text == "བོད་ཀྱི་སྐད་ཡིག།"


@pytest.mark.skipif(
    not (botok_installed and botok_rs_installed),
    reason="needs both botok and botok-rs to compare them",
)
@pytest.mark.parametrize("protect", [False, True])
def test_botok_rs_and_python_botok_give_the_same_particle_fixes(protect):
    """Tags differ cosmetically between backends; the engine's output must not."""
    import json
    from pathlib import Path

    from boortho.segment import BotokRsSegmenter

    def outcome(report):
        edits = lambda es: [(e.start, e.end, e.found, e.expected) for e in es]
        return report.text, edits(report.applied), edits(report.skipped)

    recorded = Path(__file__).parent / "data" / "particle_tokens.json"
    texts = list(json.loads(recorded.read_text(encoding="utf-8")))
    python_botok, botok_rs = BotokSegmenter(), BotokRsSegmenter()

    for text in texts:
        assert outcome(apply_particles(text, botok_rs, protect=protect)) == outcome(
            apply_particles(text, python_botok, protect=protect)
        ), text


@pytest.mark.skipif(not botok_installed, reason="botok is not installed")
def test_a_real_segmenter_lets_a_standalone_single_syllable_entry_apply(tmp_path):
    """Real segmenters return དགུང་ with its tsheg; the gate must still accept it."""
    from boortho import find_matches, normalize
    from tests.helpers import write_lexicon

    lexicons = {"archaic": write_lexicon(tmp_path / "a.tsv", ("དགུང", "དགོང"))}
    segmenter = BotokSegmenter()

    standalone = normalize("དགུང་འདས་སོ།", types="archaic", lexicons=lexicons, segmenter=segmenter)
    inside = find_matches("ཞེས་དགུང་ལོ།", types="archaic", lexicons=lexicons, segmenter=segmenter)

    assert standalone.text == "དགོང་འདས་སོ།"
    assert [m.applicable for m in inside] == [False]
