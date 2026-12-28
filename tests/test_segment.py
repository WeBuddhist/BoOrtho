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
from boortho.segment import (
    BotokRsSegmenter,
    BotokSegmenter,
    _build_botok_rs_segmenter,
    _build_botok_segmenter,
    resolve_segmenter,
)
from tests.helpers import FakeSegmenter

botok_installed = importlib.util.find_spec("botok") is not None
botok_rs_installed = importlib.util.find_spec("botok_rs") is not None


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


def test_botok_rs_is_the_first_candidate_ahead_of_python_botok():
    # The real selection order prefers botok-rs and falls back to python-botok.
    factories = segment_module.CANDIDATE_FACTORIES
    assert _build_botok_rs_segmenter in factories
    assert _build_botok_segmenter in factories
    assert factories.index(_build_botok_rs_segmenter) < factories.index(
        _build_botok_segmenter
    )


def test_selection_prefers_botok_rs_when_both_backends_build():
    # Fakes stand in for the two real backends; both "import", so the one listed
    # first (botok-rs) must win.
    botok_rs = FakeSegmenter(word_spans=[(0, 1)])
    python_botok = FakeSegmenter(word_spans=[(0, 2)])

    chosen = resolve_segmenter(candidates=(lambda: botok_rs, lambda: python_botok))

    assert chosen is botok_rs


def test_selection_falls_back_to_python_botok_when_botok_rs_is_missing():
    python_botok = FakeSegmenter(word_spans=[(0, 2)])

    def botok_rs_missing() -> Segmenter:
        raise ImportError("botok_rs is not installed")

    chosen = resolve_segmenter(candidates=(botok_rs_missing, lambda: python_botok))

    assert chosen is python_botok


def test_selection_raises_when_neither_backend_is_available():
    def botok_rs_missing() -> Segmenter:
        raise ImportError("botok_rs is not installed")

    def python_botok_missing() -> Segmenter:
        raise ImportError("botok is not installed")

    with pytest.raises(SegmenterUnavailableError):
        resolve_segmenter(candidates=(botok_rs_missing, python_botok_missing))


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


class _FakeRsToken:
    """A stand-in for a botok-rs Token: byte offset and byte length only."""

    def __init__(self, start: int, length: int) -> None:
        self.start = start
        self.len = length


class _FakeRsTokenizer:
    """A stand-in for a botok-rs WordTokenizer returning fixed byte-offset tokens."""

    def __init__(self, tokens: list) -> None:
        self._tokens = tokens

    def tokenize(self, text: str) -> list:
        return self._tokens


def test_botok_rs_word_spans_translate_byte_offsets_to_char_offsets():
    # Each Tibetan code point is 3 UTF-8 bytes. "བཀྲ་ཤིས།" is 8 code points /
    # 24 bytes. botok-rs reports byte offsets; the span contract is character
    # offsets, so "བཀྲ་" (bytes 0..12) must come back as chars (0, 4) and
    # "ཤིས།" (bytes 12..24) as chars (4, 8).
    text = "བཀྲ་ཤིས།"
    assert len(text.encode("utf-8")) == 24

    segmenter = BotokRsSegmenter()
    segmenter._tokenizer = _FakeRsTokenizer([_FakeRsToken(0, 12), _FakeRsToken(12, 12)])

    spans = segmenter.word_spans(text)

    assert spans == [(0, 4), (4, 8)]
    assert text[0:4] == "བཀྲ་"
    assert text[4:8] == "ཤིས།"


def test_botok_rs_word_spans_of_empty_text_is_empty():
    assert BotokRsSegmenter().word_spans("") == []


@pytest.mark.skipif(not botok_rs_installed, reason="botok-rs is not installed")
def test_botok_rs_backend_returns_valid_word_spans():
    # A short Tibetan string. As with the botok backend, we do not pin the exact
    # segmentation -- only that spans are valid, in-order CHARACTER offsets. (If
    # the byte->char translation were missing, an end offset would exceed
    # len(text) and this would fail.)
    text = "བཀྲ་ཤིས་བདེ་ལེགས།"

    segmenter = BotokRsSegmenter()
    spans = segmenter.word_spans(text)

    assert spans, "expected at least one word span"
    previous_end = 0
    for start, end in spans:
        assert 0 <= start <= end <= len(text)
        assert start >= previous_end  # in text order, non-overlapping
        previous_end = end
        assert text[start:end]  # the span names a non-empty slice of the text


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


def test_botok_tokens_cover_a_text_with_lone_emphasis_marks():
    # botok loses the syllable after them; its token then has the wrong length.
    pytest.importorskip("botok")
    text = " ༵ ༵ སྦྱར་བ་དང་"

    tokens = BotokSegmenter().tokens(text)

    assert "".join(token.text for token in tokens) == text
    assert BotokSegmenter().word_spans(text)[-1][1] == len(text)
