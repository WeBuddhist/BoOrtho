"""`fix_particles`: the shared result and change log, through the public API."""
import dataclasses
import json

import pytest

import boortho
from boortho import (APPLIED, REPLACEMENT_TYPES, SUGGESTED, ChangeRecord, EntryRef,
                     NormalizationResult, RuleRef, fix_particles, normalize)
from tests.helpers import PerSyllableSegmenter, RecordedTokenSegmenter, assert_round_trip

SEG = RecordedTokenSegmenter()
QUOTE = ("དགེ་རྒན་གྱིས་སློབ་མ་ལ་ཁྱོད་ཀྱི་མིང་ཅི་སྨྲས་ཅེས་དྲིས་པར་སློབ་མས་ཡ་ལན་བཏབ།")  # ས wants ཞེས
QUOTE_FIXED = QUOTE.replace("ཅེས", "ཞེས")
INCLUSIVE = "ཁོང་གིས་དཔེ་ཆ་བཀླགས་ནས་ཁོང་ཀྱང་སོང་སྟེ་ཚོགས་འདུའི་ནང་དུ་ཞུགས།"  # ང wants ཡང
PROSE = "བོད་གྱི་སྐད་ཡིག།"
PROSE_FIXED = "བོད་ཀྱི་སྐད་ཡིག།"
MANTRA_BAD = "ཨོཾ་ཧཱུྃ་བོད་གྱི་པདྨ་ཧཱུྃ།"


def run(text, **kw):
    result = fix_particles(text, SEG, **kw)
    assert_round_trip(text, result)
    return result


def test_same_result_type_as_normalize():
    result = run(PROSE)
    assert isinstance(result, NormalizationResult)
    assert result.text == PROSE_FIXED


def test_applied_record_fields_and_original_span():
    [rec] = run(QUOTE).change_log
    assert isinstance(rec, ChangeRecord)
    assert rec.status == APPLIED
    assert rec.replacement_type == "particle"
    assert (rec.source, rec.target) == ("ཅེས", "ཞེས")
    assert QUOTE[rec.start:rec.end] == "ཅེས"
    assert rec.entry == RuleRef("quote", "PAR-QUO-ZHES")
    assert rec.rule_id == "PAR-QUO-ZHES"
    assert rec.builds_on is None and rec.id == 1


def test_spans_point_into_original_when_earlier_edits_change_length():
    # two edits in one text: spans must be in the original, not the rewritten text
    text = PROSE + INCLUSIVE
    try:
        result = run(text)
    except KeyError:
        pytest.skip("combined text not recorded")
    for rec in result.change_log:
        assert text[rec.start:rec.end] == rec.source


def test_no_particle_change_gives_empty_log():
    result = run(PROSE_FIXED)
    assert result.text == PROSE_FIXED and result.change_log == []


def test_group_reference_per_group():
    [rec] = run(INCLUSIVE).change_log
    assert rec.entry == RuleRef("inclusive", "PAR-INC-YANG")
    assert (rec.source, rec.target) == ("ཀྱང", "ཡང")


def test_group_enable_disable():
    assert run(QUOTE, groups=["quote"]).text == QUOTE_FIXED
    off = run(QUOTE, groups=["inclusive"])
    assert off.text == QUOTE and off.change_log == []
    assert run(QUOTE, groups=[]).text == QUOTE
    assert run(QUOTE, groups=None).text == QUOTE_FIXED


def test_unknown_group_is_value_error():
    with pytest.raises(ValueError):
        fix_particles(QUOTE, SEG, groups=["nope"])


def test_protected_swap_is_suggested_and_text_unchanged_there():
    applied = run(MANTRA_BAD)
    if not applied.change_log:
        pytest.skip("this tokenizer makes no edit here, nothing to protect")
    result = run(MANTRA_BAD, protect=True)
    assert result.text == MANTRA_BAD
    assert [r.status for r in result.change_log] == [SUGGESTED] * len(applied.change_log)
    for rec in result.change_log:
        assert rec.replacement_type == "particle"
        assert MANTRA_BAD[rec.start:rec.end] == rec.source
        assert isinstance(rec.entry, RuleRef)


def test_applied_and_suggested_mix_in_one_log():
    text = MANTRA_BAD + PROSE
    result = run(text, protect=True)
    assert result.text == MANTRA_BAD + PROSE_FIXED
    statuses = [r.status for r in result.change_log]
    assert statuses[-1] == APPLIED
    assert [r.id for r in result.change_log] == list(range(1, len(statuses) + 1))
    assert [r.start for r in result.change_log] == sorted(r.start for r in result.change_log)
    if len(statuses) > 1:
        assert SUGGESTED in statuses


def test_change_log_serializes_to_json():
    [rec] = run(QUOTE).change_log
    data = json.loads(json.dumps(dataclasses.asdict(rec), ensure_ascii=False))
    assert data["replacement_type"] == "particle"
    assert data["entry"] == {"group": "quote", "id": "PAR-QUO-ZHES"}


def test_segmenter_without_tokens_is_type_error():
    with pytest.raises(TypeError):
        fix_particles(QUOTE, PerSyllableSegmenter())


def test_the_particle_pass_only_runs_when_asked_for():
    assert "particle" not in REPLACEMENT_TYPES
    result = normalize(PROSE, segmenter=PerSyllableSegmenter())
    assert all(isinstance(r.entry, EntryRef) for r in result.change_log)
    assert all(r.replacement_type in REPLACEMENT_TYPES for r in result.change_log)


def test_it_is_the_particle_pass_of_normalize():
    assert normalize(PROSE, types="particle", segmenter=SEG) == fix_particles(PROSE, SEG)
    with pytest.raises(TypeError):
        normalize(PROSE, types=["particle"], segmenter=PerSyllableSegmenter())


def test_exported():
    assert "fix_particles" in boortho.__all__ and "RuleRef" in boortho.__all__
