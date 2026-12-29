"""The public single-form recognizer.

Where `normalize` rewrites a whole text, `lookup` answers a narrower
question about one form: is this something BoOrtho would normalize, and into
what? A downstream pipeline can ask this per form without running a whole-text
pass. Matching reuses the same canonicalization and syllable tokenization as
`normalize`, so tsheg, Unicode normalization form and stack order never cause
a miss.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping

from boortho.normalizer import Normalizer, Paths
from boortho.order import DEFAULT_TYPES
from boortho.results import LookupMatch, LookupResult

__all__ = ["LookupMatch", "LookupResult", "lookup"]


def lookup(
    form: str,
    types: str | Iterable[str] = DEFAULT_TYPES,
    lexicons: Mapping[str, Paths] | None = None,
    replace: bool = False,
    *,
    disable: Iterable[str] = (),
) -> LookupResult:
    """Recognize a single form.

    The arguments mean exactly what they mean in `boortho.normalize`. The form
    is matched as a whole by each enabled type. A form may be recognized by
    more than one; every match is returned, in pass order. The particle pass
    has nothing to say about a form on its own, so it never matches.
    """
    return Normalizer(types, lexicons, replace, disable=disable).lookup(form)
