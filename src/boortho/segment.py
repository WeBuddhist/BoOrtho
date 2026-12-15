"""Word and sentence segmentation: a pluggable front-end.

Normalization needs to know where word boundaries fall (a later gate rewrites a
lone syllable only when it stands as its own whole word). Tibetan is written
without spaces between words, so finding those boundaries takes a segmenter.

This module defines a small `Segmenter` interface and selects a backend for it.
The interface is a `typing.Protocol`, so any object with the two methods can be
injected -- the tests use an in-memory fake. The only real backend here is
`BotokSegmenter`, built on python-botok; a faster botok-rs backend is expected
later and can be slotted ahead of it in `CANDIDATE_FACTORIES` without changing
callers.

A span is a half-open `(start, end)` pair of character offsets into the text as
it was passed in, in text order.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from botok import WordTokenizer

Span = tuple[int, int]


@runtime_checkable
class Segmenter(Protocol):
    """Finds the word and sentence boundaries of a text.

    Both methods return the spans in text order. Each span is a half-open
    `(start, end)` pair of character offsets into the original `text`, so
    `text[start:end]` is the word or sentence it names.
    """

    def word_spans(self, text: str) -> list[Span]:
        """The span of every word found in `text`, in text order."""
        ...

    def sentence_spans(self, text: str) -> list[Span]:
        """The span of every sentence found in `text`, in text order."""
        ...


class SegmenterUnavailableError(RuntimeError):
    """No segmentation backend could be built.

    Raised by `default_segmenter` when every candidate backend fails to import.
    It is never silent: a caller that needs a segmenter and has no backend gets
    this error rather than a no-op.
    """


class BotokSegmenter:
    """A `Segmenter` backed by python-botok.

    botok's word tokenizer gives word boundaries and its sentence tokenizer
    groups those tokens into sentences; each token carries its offset and length
    in the original text, which map straight back to character spans.

    The tokenizer is built lazily on first use. botok downloads its dictionary
    data the first time a tokenizer is built; that is botok's own behavior, not
    a network call this library makes.
    """

    def __init__(self) -> None:
        self._tokenizer: WordTokenizer | None = None

    def _get_tokenizer(self) -> WordTokenizer:
        if self._tokenizer is None:
            from botok import WordTokenizer

            self._tokenizer = WordTokenizer()
        return self._tokenizer

    def _tokenize(self, text: str) -> list:
        if not text:
            return []
        return self._get_tokenizer().tokenize(text)

    def word_spans(self, text: str) -> list[Span]:
        return [
            (token.start, token.start + token.len) for token in self._tokenize(text)
        ]

    def sentence_spans(self, text: str) -> list[Span]:
        from botok import sentence_tokenizer

        tokens = self._tokenize(text)
        if not tokens:
            return []
        spans: list[Span] = []
        for sentence in sentence_tokenizer(tokens):
            sentence_tokens = sentence["tokens"]
            if not sentence_tokens:
                continue
            start = sentence_tokens[0].start
            last = sentence_tokens[-1]
            spans.append((start, last.start + last.len))
        return spans


def _build_botok_segmenter() -> Segmenter:
    """Build the python-botok backend, or raise `ImportError` if botok is absent.

    The `import botok` here is what makes this candidate "importable": selection
    moves on to the next candidate when it raises `ImportError`.
    """
    import botok  # noqa: F401

    return BotokSegmenter()


# Candidate backends in priority order; the first that imports wins. A future
# botok-rs backend goes ahead of the python-botok one here, and callers that use
# `default_segmenter` pick it up without any change.
CANDIDATE_FACTORIES: tuple[Callable[[], Segmenter], ...] = (_build_botok_segmenter,)


def resolve_segmenter(
    candidates: tuple[Callable[[], Segmenter], ...] | None = None,
) -> Segmenter:
    """Return the first backend that builds, trying `candidates` in order.

    A candidate that raises `ImportError` is treated as unavailable and the next
    is tried. If every candidate is unavailable, raise `SegmenterUnavailableError`.
    This is the pure, un-cached core that the tests drive with fake factories.
    """
    factories = CANDIDATE_FACTORIES if candidates is None else candidates
    tried: list[str] = []
    for factory in factories:
        try:
            return factory()
        except ImportError:
            tried.append(getattr(factory, "__name__", repr(factory)))
    raise SegmenterUnavailableError(
        "No segmentation backend is available. Tried: "
        + (", ".join(tried) if tried else "(none)")
        + ". Install an optional backend such as `botok`."
    )


_default: Segmenter | None = None


def default_segmenter() -> Segmenter:
    """Return the default segmenter, resolved once and reused.

    Resolves `CANDIDATE_FACTORIES` on the first call and caches the instance for
    later calls. Raises `SegmenterUnavailableError` if no backend is available.
    """
    global _default
    if _default is None:
        _default = resolve_segmenter()
    return _default
