"""The rule catalogue: every rule has a persistent id that can be explained."""

import re
from pathlib import Path

import pytest

import boortho
from boortho import PASSES, RETIRED, SUGGESTION, explain, normalize, rules
from boortho.catalogue import all_ids
from boortho.cli import main

PUBLISHED = Path(__file__).parent / "data" / "rule_ids.txt"
ID = re.compile(r"[A-Z]{3}-(\d{4}|[A-Z]+(-[A-Z]+)*)")


def published_ids():
    return PUBLISHED.read_text(encoding="utf-8").split()


def test_no_published_id_ever_disappears():
    # A rule that is removed goes to lexicons/retired.tsv; its id stays.
    missing = set(published_ids()) - all_ids()

    assert not missing, f"retire these ids instead of deleting them: {sorted(missing)}"


def test_every_id_is_published():
    new = all_ids() - set(published_ids())

    assert not new, f"add these ids to {PUBLISHED.name}: {sorted(new)}"


def test_ids_have_the_prefix_of_their_pass():
    prefixes = {spec.name: spec.id_prefix for spec in PASSES}
    for rule in rules(retired=True):
        assert ID.fullmatch(rule.id), rule.id
        assert rule.id.startswith(prefixes[rule.replacement_type] + "-")


def test_every_rule_is_described():
    for rule in rules(retired=True):
        assert rule.description and rule.source and rule.target
        assert rule.status != RETIRED or rule.note, f"{rule.id}: no reason given"


def test_the_change_log_leads_to_the_rule():
    [record] = normalize("ཐཾད་", types="abbreviation").change_log

    rule = explain(record.rule_id)

    assert (rule.source, rule.target) == (record.source, record.target)
    assert rule.replacement_type == record.replacement_type


def test_an_ambiguous_entry_is_a_suggestion():
    entry = next(
        e for e in boortho.load_bundled_lexicon("archaic").entries if e.ambiguous
    )

    assert explain(entry.id).status == SUGGESTION


def test_rules_are_listed_in_pass_order():
    order = [spec.name for spec in PASSES]
    listed = [order.index(rule.replacement_type) for rule in rules()]

    assert listed == sorted(listed)
    assert {r.replacement_type for r in rules("particle")} == {"particle"}


def test_an_unknown_id_is_an_error():
    with pytest.raises(KeyError, match="NOPE"):
        explain("NOPE")


def test_the_rule_documentation_is_up_to_date():
    from scripts.build_rule_docs import PATH, render

    assert (
        PATH.read_text(encoding="utf-8") == render()
    ), "run python scripts/build_rule_docs.py"


def test_explain_on_the_command_line(capfdbinary):
    assert main(["explain", "PAR-GEN-KYI"]) == 0
    assert "ཀྱི" in capfdbinary.readouterr().out.decode("utf-8")

    assert main(["explain", "NOPE"]) == 2
    assert b"unknown rule id: NOPE" in capfdbinary.readouterr().err


def test_rules_on_the_command_line(capsysbinary):
    assert main(["rules", "--types", "particle"]) == 0

    lines = capsysbinary.readouterr().out.decode("utf-8").splitlines()
    assert lines[0].split("\t")[:3] == ["id", "type", "status"]
    assert len(lines) == len(rules("particle")) + 1
    assert main(["rules", "--types", "nope"]) == 2
