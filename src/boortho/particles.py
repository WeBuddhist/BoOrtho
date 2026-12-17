"""Particle fixing: the apply engine. Replacement only.

A particle is swapped for the form the final letter of the syllable before it calls for. The rules
are in `rules.py`; this module applies them.

    genitive   ཀྱི གྱི གི and ཀྱིས གྱིས གིས    ག ང -> གི;  ད བ ས -> ཀྱི;  ན མ ར ལ -> གྱི
    quote      ཅེས ཞེས                         ག ད -> ཅེས;  ང ན མ ར ས -> ཞེས
    inclusive  ཀྱང ཡང                          ག -> ཀྱང;  ང མ -> ཡང
    ending     གོ ངོ དོ ནོ བོ མོ རོ ལོ སོ       the form that repeats the letter, last syllable before a shad
    question   ནམ དམ སམ (also looks for འམ གམ ཏམ)   ན -> ནམ;  ད -> དམ;  ས -> སམ
    ladon      དུ ཏུ (and སུ after ས)           ག བ -> ཏུ;  ང ད ན ར ལ མ -> དུ;  ས -> སུ
    connective ཏེ སྟེ (དེ)                      ས ན ར ལ -> ཏེ;  ང ག བ -> སྟེ
    converb    ཅིང ཤིང                          ས -> ཤིང;  ད ག བ -> ཅིང
    indefinite ཅིག ཞིག ཤིག                       ད -> ཅིག;  མ -> ཞིག

Guarantees:
  * Replacement only: an existing particle is swapped, a particle is never inserted or deleted,
    and nothing else in the text changes.
  * Ambiguous particles (ལ དུ ཏུ ར, single letters) are left to the model.
  * A syllable of one letter ("ང་", "ག་", "མ་") has no suffix, so it never decides the form.
  * Anything overlapping SAFE_WHITELIST is left alone.

A particle is only touched when the segmenter tags it as a standalone particle (pos PART) that
directly follows a word token in the same chunk, so a syllable that belongs to a longer word (a
name, དུ་མ་, ཤིན་ཏུ་) is never mistaken for the particle. The segmenter is BoOrtho's own
(`boortho.segment`): inject any `TaggedSegmenter`, or leave it out for the default backend
(botok-rs, else python-botok). With no backend importable `SegmenterUnavailableError` is raised;
there is no silent fallback.

Provenance: absorbed from the `tibetan-particles` package of buda-base/BoSpell
(packages/tibetan-particles), commit 76eb6ef7e68d4f523a806a7357c837a4b5991c22
("Add corpus-learned particle exceptions and the optimized byT5 tooling"). The rules (rules.py),
protection layer (protect.py) and data/ambiguous.json are ported unchanged; this module is the
apply engine with its own segmenter (segment.py), its string-rule path and its CLI removed.
Upstream is MIT licensed, as is BoOrtho (see the LICENSE file).
"""
from __future__ import annotations

import json
import re
from collections import namedtuple
from importlib import resources
from typing import Iterable

from boortho.protect import protected_spans
from boortho.rules import (AGENTIVE, DEFAULT_GROUPS, GROUP_SPECS, GROUPS, SAFE_WHITELIST)  # noqa: F401
from boortho.segment import Segmenter, TaggedSegmenter, Token, default_segmenter

TSHEG = "་"

Edit = namedtuple("Edit", "start end found expected")
Report = namedtuple("Report", "text applied skipped")


def _load_ambiguous():
    """Syllables after which a particle form varies in real text, learned from BoCorpus.
    The second-suffix-ད syllables are handled in rules.py (DA_DRAG). Missing file = empty."""
    try:
        raw = (resources.files("boortho") / "data" / "ambiguous.json").read_text(encoding="utf-8")
    except OSError:
        return {}
    return {k: frozenset(v) for k, v in json.loads(raw).items() if k != "second_suffix_da"}


AMBIGUOUS = _load_ambiguous()
IMPERATIVE_NEXT = frozenset({"ཤིག", "ཞིག", "ཅིག"})      # X་གྱིས་ཤིག: གྱིས is the imperative of བྱེད, not the agentive
# An agentive follows a noun (the agent). Right after a verb, or a word the tagger does not know,
# གྱིས is the imperative of བྱེད (བླང་གྱིས་ཏེ, འཇུག་གྱིས་དང་), so it is left alone.
NOT_AN_AGENT = frozenset({"VERB", "NO_POS"})


def _family(group, found):
    return "agentive" if found in AGENTIVE else group


def _unsafe(text, group, found, prev_syllable, end):
    """True when a swap here would change something that is not a mistake: a syllable whose particle
    varies in the corpus, the imperative གྱིས ཤིག, and ཡང་དག ("genuine"), where ཡང is not a particle."""
    if prev_syllable in AMBIGUOUS.get(_family(group, found), ()):
        return True
    nxt = re.match("་([^་།\\s]+)", text[end:])
    nxt = nxt.group(1) if nxt else ""
    if found in AGENTIVE and (nxt in IMPERATIVE_NEXT or nxt == ""):    # an agentive never ends a clause: ཤེས་གྱིས། is imperative
        return True
    return found in ("ཡང", "ཀྱང") and nxt == "དག"


def _protected_spans(text):
    return [m.span() for w in SAFE_WHITELIST for m in re.finditer(re.escape(w), text)]


def _overlaps(start, end, spans):
    return any(start < e and s < end for s, e in spans)


def _resolve_groups(groups: Iterable[str] | None) -> tuple[str, ...]:
    """The groups to run. No `groups` means every rule."""
    if groups is None:
        return DEFAULT_GROUPS
    names = tuple(groups)
    unknown = [g for g in names if g not in GROUP_SPECS]
    if unknown:
        raise ValueError(f"unknown particle group(s) {unknown}; choose from {list(GROUPS)}")
    return names


def _tokens(text: str, segmenter: Segmenter | None) -> list[Token]:
    seg = default_segmenter() if segmenter is None else segmenter     # raises SegmenterUnavailableError
    if not isinstance(seg, TaggedSegmenter):
        raise TypeError(f"{type(seg).__name__} cannot fix particles: it needs a tokens() method "
                        "returning tagged tokens (see boortho.segment.TaggedSegmenter)")
    return seg.tokens(text)


def _token_edits(text, toks, group):
    protected = _protected_spans(text)
    out = []
    for i in range(1, len(toks)):
        tok, prev = toks[i], toks[i - 1]
        base = tok.text.rstrip(TSHEG)
        if tok.chunk != "TEXT" or tok.pos != "PART":
            continue
        variant = next((v for v in group.variants if base in v.forms), None)
        if variant is None:
            continue
        if group.clause_final and i + 1 < len(toks) and toks[i + 1].chunk == "TEXT":
            continue
        # directly after a word token: no shad or space in between, previous is not itself a particle
        if prev.chunk != "TEXT" or prev.pos == "PART" or prev.end != tok.start or not prev.text.endswith(TSHEG):
            continue
        last = prev.text.rstrip(TSHEG).split(TSHEG)[-1]
        if len(last) < 2 or last[-1] not in variant.table:
            continue
        if _overlaps(prev.start, tok.end, protected):
            continue
        expected = variant.table[last[-1]]
        # ཤིང is also the noun "tree, wood" (བྱང་ཆུབ་ཤིང་, ཕྱག་ཤིང་), and the tagger marks both as PART.
        # Rewriting an existing ཤིང is only safe right after a verb; otherwise leave it.
        if base == "ཤིང" and expected != base and prev.pos != "VERB":
            continue
        if base in AGENTIVE and prev.pos in NOT_AN_AGENT:
            continue
        if base not in variant.accepted(last, last[-1]) \
                and not _unsafe(text, group.name, base, last, tok.start + len(base)):
            out.append(Edit(tok.start, tok.start + len(base), base, expected))
    return out


def _grouped_edits(text, segmenter, groups):
    """Like `particle_edits`, but each edit comes with the name of the group whose rule made it."""
    names = _resolve_groups(groups)
    toks = _tokens(text, segmenter)
    out = [(name, e) for name in names for e in _token_edits(text, toks, GROUP_SPECS[name])]
    return sorted(out, key=lambda ge: ge[1].start)


def particle_edits(text: str, segmenter: Segmenter | None = None, groups: Iterable[str] | None = None) -> list[Edit]:
    """The swaps the engine would make, as Edit(start, end, found, expected), in text order.

    segmenter: a TaggedSegmenter; None = BoOrtho's default backend (raises SegmenterUnavailableError
    when none is importable). groups: names from GROUPS to run; default is every rule."""
    return [e for _, e in _grouped_edits(text, segmenter, groups)]


def apply_particles(text: str, segmenter: Segmenter | None = None, groups: Iterable[str] | None = None,
                    protect: bool = False) -> Report:
    """Fix particles in `text` and say what was done: Report(text, applied, skipped).

    applied: the Edit swaps made. Offsets are into the input `text`.
    skipped: swaps the rule wanted but did not make because they fall inside a protected
             span (mantra clause or bracket quote, see protect.py). Empty unless protect=True.
    With protect=False the returned text holds every edit `particle_edits` reports."""
    edits = particle_edits(text, segmenter, groups)
    spans = [(s.start, s.end) for s in protected_spans(text)] if protect and edits else []
    applied = [e for e in edits if not _overlaps(e.start, e.end, spans)]
    skipped = [e for e in edits if e not in applied]
    for e in sorted(applied, key=lambda e: -e.start):
        text = text[:e.start] + e.expected + text[e.end:]
    return Report(text, applied, skipped)
