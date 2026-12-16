"""`particle_preview`: the non-mutating companion of `fix_particles`."""
import dataclasses

import pytest

import boortho
from boortho import (APPLIED, SUGGESTED, ParticleEdit, find_matches, fix_particles, lookup,
                     particle_preview)
from tests.helpers import PerSyllableSegmenter, RecordedTokenSegmenter
from tests.test_fix_particles import (INCLUSIVE, MANTRA_BAD, PROSE, PROSE_FIXED, QUOTE,
                                      QUOTE_FIXED)

SEG = RecordedTokenSegmenter()
TEXTS = [QUOTE, INCLUSIVE, PROSE, PROSE_FIXED, MANTRA_BAD, MANTRA_BAD + PROSE]


def as_edits(text, **kw):
    return [
        (r.start, r.end, r.source, r.target, r.entry.group, r.status)
        for r in fix_particles(text, SEG, **kw).change_log
    ]


def preview_tuples(text, **kw):
    return [(e.start, e.end, e.found, e.expected, e.group, e.status)
            for e in particle_preview(text, SEG, **kw)]


@pytest.mark.parametrize("protect", [False, True])
@pytest.mark.parametrize("text", TEXTS)
def test_parity_with_fix_particles(text, protect):
    assert preview_tuples(text, protect=protect) == as_edits(text, protect=protect)


def test_applied_items_are_what_fix_particles_applies():
    text = MANTRA_BAD + PROSE
    items = particle_preview(text, SEG, protect=True)
    applied = [e for e in items if e.status == APPLIED]
    result = fix_particles(text, SEG, protect=True)
    assert [(e.start, e.end, e.found, e.expected) for e in applied] == [
        (r.start, r.end, r.source, r.target) for r in result.change_log if r.status == APPLIED]
    # applying only the applied items by hand reproduces fix_particles' text
    out, at = [], 0
    for e in applied:
        out += [text[at:e.start], e.expected]
        at = e.end
    assert "".join(out) + text[at:] == result.text


def test_suggested_items_match_suggested_records():
    items = particle_preview(MANTRA_BAD, SEG, protect=True)
    records = [r for r in fix_particles(MANTRA_BAD, SEG, protect=True).change_log
               if r.status == SUGGESTED]
    if not records:
        pytest.skip("this tokenizer makes no edit here, nothing to protect")
    assert [(e.start, e.end, e.found, e.expected) for e in items if e.status == SUGGESTED] == [
        (r.start, r.end, r.source, r.target) for r in records]
    assert all(not e.applicable for e in items if e.status == SUGGESTED)


def test_protect_off_never_suggests():
    assert all(e.status == APPLIED for e in particle_preview(MANTRA_BAD, SEG))


def test_spans_in_original_text_and_fields():
    text = MANTRA_BAD + PROSE
    items = particle_preview(text, SEG, protect=True)
    assert items == sorted(items, key=lambda e: e.start)
    for e in items:
        assert text[e.start:e.end] == e.found
    [e] = particle_preview(QUOTE, SEG)
    assert isinstance(e, ParticleEdit) and e.applicable
    assert (e.found, e.expected, e.group, e.status) == ("ཅེས", "ཞེས", "quote", APPLIED)
    assert QUOTE[e.start:e.end] == "ཅེས"


def test_returns_edits_only_and_never_changes_text():
    items = particle_preview(QUOTE, SEG)
    assert isinstance(items, list) and all(isinstance(e, ParticleEdit) for e in items)
    assert not any(f.name in ("text", "result") for f in dataclasses.fields(ParticleEdit))
    assert QUOTE_FIXED not in repr(items)
    assert particle_preview(QUOTE, SEG) == items  # repeatable: no hidden state


def test_nothing_to_fix_gives_empty_list():
    assert particle_preview(PROSE_FIXED, SEG) == []


def test_group_selection():
    assert [e.group for e in particle_preview(QUOTE, SEG, groups=["quote"])] == ["quote"]
    assert particle_preview(QUOTE, SEG, groups=["inclusive"]) == []
    assert particle_preview(QUOTE, SEG, groups=[]) == []
    assert preview_tuples(QUOTE, groups=None) == preview_tuples(QUOTE)
    for text in (QUOTE, INCLUSIVE):
        for groups in (["quote"], ["inclusive"], ["quote", "inclusive"]):
            assert preview_tuples(text, groups=groups) == as_edits(text, groups=groups)


def test_unknown_group_is_value_error():
    with pytest.raises(ValueError):
        particle_preview(QUOTE, SEG, groups=["nope"])


def test_segmenter_without_tokens_is_type_error():
    with pytest.raises(TypeError):
        particle_preview(QUOTE, PerSyllableSegmenter())


def test_lookup_and_find_matches_stay_lexicon_only():
    seg = PerSyllableSegmenter()
    assert all(m.replacement_type != "particle" for m in find_matches(PROSE, segmenter=seg))
    assert all(m.replacement_type != "particle" for m in find_matches(QUOTE, segmenter=seg))
    assert all(m.replacement_type != "particle" for m in lookup("ཅེས").matches)


def test_exported():
    assert "particle_preview" in boortho.__all__ and "ParticleEdit" in boortho.__all__
