"""Tests for the pluggable segmenter: the interface, the selection scaffold,
and (when botok is installed) the python-botok backend.

The fake segmenter from `tests.helpers` is the main tool: it proves the
`Segmenter` interface is usable by injection, and it stands in for a backend
factory when driving selection.
"""

import importlib.util

import pytest

from boortho import Segmenter, SegmenterUnavailableError, default_segmenter
from boortho import segment as segment_module
from boortho.segment import BotokSegmenter, resolve_segmenter
from tests.helpers import FakeSegmenter

botok_installed = importlib.util.find_spec("botok") is not None


def test_fake_segmenter_satisfies_the_interface_by_injection():
    segmenter: Segmenter = FakeSegmenter(
        word_spans=[(0, 3), (3, 7)],
        sentence_spans=[(0, 7)],
    )

    assert isinstance(segmenter, Segmenter)
    assert segmenter.word_spans("anything") == [(0, 3), (3, 7)]
    assert segmenter.sentence_spans("anything") == [(0, 7)]


def test_resolve_picks_the_first_importable_backend():
    preferred = FakeSegmenter(word_spans=[(0, 1)])
    fallback = FakeSegmenter(word_spans=[(0, 2)])

    chosen = resolve_segmenter(
        candidates=(lambda: preferred, lambda: fallback),
    )

    assert chosen is preferred


def test_resolve_skips_a_backend_that_fails_to_import():
    fallback = FakeSegmenter(word_spans=[(0, 2)])

    def missing() -> Segmenter:
        raise ImportError("backend not installed")

    chosen = resolve_segmenter(candidates=(missing, lambda: fallback))

    assert chosen is fallback


def test_resolve_raises_a_clear_error_when_no_backend_is_available():
    def missing() -> Segmenter:
        raise ImportError("backend not installed")

    with pytest.raises(SegmenterUnavailableError) as excinfo:
        resolve_segmenter(candidates=(missing,))

    assert "No segmentation backend is available" in str(excinfo.value)


def test_default_segmenter_is_resolved_once_and_reused(monkeypatch):
    built = []

    def factory() -> Segmenter:
        instance = FakeSegmenter()
        built.append(instance)
        return instance

    monkeypatch.setattr(segment_module, "CANDIDATE_FACTORIES", (factory,))
    monkeypatch.setattr(segment_module, "_default", None)

    first = default_segmenter()
    second = default_segmenter()

    assert first is second
    assert len(built) == 1  # resolved once, then cached


@pytest.mark.skipif(not botok_installed, reason="botok is not installed")
def test_botok_backend_returns_valid_word_spans():
    # A short Tibetan string: "bkra shis bde legs" (a greeting). We do not pin
    # botok's exact segmentation -- only that it gives valid, in-order spans.
    text = "བཀྲ་ཤིས་བདེ་ལེགས།"

    segmenter = BotokSegmenter()
    spans = segmenter.word_spans(text)

    assert spans, "expected at least one word span"
    previous_end = 0
    for start, end in spans:
        assert 0 <= start <= end <= len(text)
        assert start >= previous_end  # in text order, non-overlapping
        previous_end = end
        assert text[start:end]  # the span names a non-empty slice of the text
