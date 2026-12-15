"""Word and sentence segmentation: a pluggable front-end.

Normalization needs to know where word boundaries fall (a later gate rewrites a
lone syllable only when it stands as its own whole word). Tibetan is written
without spaces between words, so finding those boundaries takes a segmenter.

This module defines a small `Segmenter` interface and selects a backend for it.
The interface is a `typing.Protocol`, so any object with the two methods can be
injected -- the tests use an in-memory fake. There are two real backends:
`BotokRsSegmenter`, built on the faster Rust tokenizer botok-rs, and
`BotokSegmenter`, built on python-botok. botok-rs is tried first in
`CANDIDATE_FACTORIES`; python-botok is the fallback when botok-rs is not
installed. Neither is a hard dependency of callers, who go through
`default_segmenter`.

A span is a half-open `(start, end)` pair of character offsets into the text as
it was passed in, in text order.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from botok import WordTokenizer
    from botok_rs import WordTokenizer as BotokRsWordTokenizer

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


def _byte_to_char_index(text: str) -> dict[int, int]:
    """Map each UTF-8 byte offset that starts a character to its character index.

    botok-rs reports token offsets as byte offsets into the UTF-8 encoding of the
    text, while this module's spans are character offsets into the original
    `text` (the contract the python-botok backend produces). A token boundary
    always falls on a character boundary, so every boundary byte offset is a key
    here. The final entry maps the total byte length to `len(text)`, so a span
    that ends at the end of the text resolves too.
    """
    mapping: dict[int, int] = {}
    byte_pos = 0
    for char_index, char in enumerate(text):
        mapping[byte_pos] = char_index
        byte_pos += len(char.encode("utf-8"))
    mapping[byte_pos] = len(text)
    return mapping


class BotokRsSegmenter:
    """A `Segmenter` backed by botok-rs, the Rust Tibetan tokenizer.

    botok-rs is a faster reimplementation of botok. Its word tokenizer gives word
    boundaries and `sentence_tokenize` groups those tokens into sentences. Each
    token carries its offset and length as BYTE offsets into the UTF-8 text,
    whereas this module's spans are CHARACTER offsets into the original text (the
    same contract the python-botok backend produces). Every token's byte offsets
    are translated back to character offsets here, so the two backends are
    interchangeable: the single-syllable gate relies on a standalone-word span
    meaning the same thing whichever backend ran.

    The tokenizer is built lazily on first use. Like python-botok, botok-rs may
    download its dialect data the first time a tokenizer is built; that is
    botok-rs's own behavior, not a network call this library makes.
    """

    def __init__(self) -> None:
        self._tokenizer: BotokRsWordTokenizer | None = None

    def _get_tokenizer(self) -> BotokRsWordTokenizer:
        if self._tokenizer is None:
            from botok_rs import WordTokenizer

            self._tokenizer = WordTokenizer()
        return self._tokenizer

    def _tokenize(self, text: str) -> list:
        if not text:
            return []
        return self._get_tokenizer().tokenize(text)

    def word_spans(self, text: str) -> list[Span]:
        tokens = self._tokenize(text)
        if not tokens:
            return []
        to_char = _byte_to_char_index(text)
        return [
            (to_char[token.start], to_char[token.start + token.len]) for token in tokens
        ]

    def sentence_spans(self, text: str) -> list[Span]:
        from botok_rs import sentence_tokenize

        tokens = self._tokenize(text)
        if not tokens:
            return []
        to_char = _byte_to_char_index(text)
        spans: list[Span] = []
        for sentence in sentence_tokenize(tokens):
            sentence_tokens = sentence.tokens
            if not sentence_tokens:
                continue
            start = sentence_tokens[0].start
            last = sentence_tokens[-1]
            spans.append((to_char[start], to_char[last.start + last.len]))
        return spans


def _build_botok_rs_segmenter() -> Segmenter:
    """Build the botok-rs backend, or raise `ImportError` if botok-rs is absent.

    The `import botok_rs` here is what makes this candidate "importable":
    selection moves on to the next candidate (python-botok) when it raises
    `ImportError`.
    """
    import botok_rs  # noqa: F401

    return BotokRsSegmenter()


def _build_botok_segmenter() -> Segmenter:
    """Build the python-botok backend, or raise `ImportError` if botok is absent.

    The `import botok` here is what makes this candidate "importable": selection
    moves on to the next candidate when it raises `ImportError`.
    """
    import botok  # noqa: F401

    return BotokSegmenter()


# Candidate backends in priority order; the first that imports wins. botok-rs
# (faster) is preferred, with python-botok as the fallback when botok-rs is not
# installed. Callers that use `default_segmenter` pick up whichever is present
# without any change.
CANDIDATE_FACTORIES: tuple[Callable[[], Segmenter], ...] = (
    _build_botok_rs_segmenter,
    _build_botok_segmenter,
)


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
