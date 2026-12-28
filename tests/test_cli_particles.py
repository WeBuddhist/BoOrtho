"""`boortho particles`: particle fixing from the command line."""

import json

import pytest

import boortho.cli
from boortho import SegmenterUnavailableError
from boortho.cli import main
from tests.helpers import RecordedTokenSegmenter
from tests.test_fix_particles import MANTRA_BAD, PROSE, PROSE_FIXED


@pytest.fixture(autouse=True)
def recorded_segmenter(monkeypatch):
    monkeypatch.setattr(boortho.cli, "default_segmenter", RecordedTokenSegmenter)


def write_input(tmp_path, text):
    path = tmp_path / "in.txt"
    path.write_bytes(text.encode("utf-8"))
    return path


def test_fixes_to_stdout(tmp_path, capfd):
    status = main(["particles", str(write_input(tmp_path, PROSE))])
    assert status == 0
    assert capfd.readouterr().out == PROSE_FIXED


def test_writes_output_file_and_change_log(tmp_path):
    out, changes = tmp_path / "out.txt", tmp_path / "changes.jsonl"
    status = main(
        ["particles", str(write_input(tmp_path, PROSE)), "-o", str(out), "--changes", str(changes)]
    )
    assert status == 0
    assert out.read_bytes().decode("utf-8") == PROSE_FIXED
    records = [json.loads(l) for l in changes.read_text(encoding="utf-8").splitlines()]
    assert len(records) == 1
    [record] = records
    assert record["source"] == "གྱི" and record["target"] == "ཀྱི"
    assert record["replacement_type"] == "particle"
    assert record["entry"] == {"group": "genitive", "id": "PAR-GEN-KYI"}
    assert record["status"] == "applied"


def test_protect_logs_suggested_and_leaves_text(tmp_path):
    out, changes = tmp_path / "out.txt", tmp_path / "changes.jsonl"
    status = main(
        ["particles", str(write_input(tmp_path, MANTRA_BAD)), "-o", str(out),
         "--changes", str(changes), "--protect"]
    )
    assert status == 0
    assert out.read_bytes().decode("utf-8") == MANTRA_BAD
    [record] = [json.loads(l) for l in changes.read_text(encoding="utf-8").splitlines()]
    assert record["status"] == "suggested"
    assert record["entry"] == {"group": "genitive", "id": "PAR-GEN-KYI"}


def test_without_protect_the_mantra_is_fixed(tmp_path, capfd):
    main(["particles", str(write_input(tmp_path, MANTRA_BAD))])
    assert capfd.readouterr().out == MANTRA_BAD.replace("གྱི", "ཀྱི")


def test_preview_shows_swaps_and_writes_no_text(tmp_path, capfd):
    source = write_input(tmp_path, PROSE)
    status = main(["particles", str(source), "--preview"])
    assert status == 0
    start = PROSE.index("གྱི")
    assert capfd.readouterr().out == (
        f"{start}\t{start + 3}\tགྱི\tཀྱི\tgenitive\tapplied\tPAR-GEN-KYI\n"
    )
    assert source.read_bytes().decode("utf-8") == PROSE


def test_preview_with_protect_reports_suggested(tmp_path, capfd):
    main(["particles", str(write_input(tmp_path, MANTRA_BAD)), "--preview", "--protect"])
    assert capfd.readouterr().out.endswith("\tgenitive\tsuggested\tPAR-GEN-KYI\n")


def test_preview_rejects_changes(tmp_path, capsys):
    status = main(
        ["particles", str(write_input(tmp_path, PROSE)), "--preview",
         "--changes", str(tmp_path / "c.jsonl")]
    )
    assert status == 2
    assert "--preview" in capsys.readouterr().err


def test_groups_select_which_rules_run(tmp_path, capfd):
    source = write_input(tmp_path, PROSE)
    main(["particles", str(source), "--groups", "quote,ending"])
    assert capfd.readouterr().out == PROSE
    main(["particles", str(source), "--groups", "genitive"])
    assert capfd.readouterr().out == PROSE_FIXED


def test_unknown_group_is_a_clear_error(tmp_path, capfd):
    status = main(["particles", str(write_input(tmp_path, PROSE)), "--groups", "nope"])
    captured = capfd.readouterr()
    assert status == 2
    assert captured.out == ""
    assert "unknown particle group 'nope'" in captured.err
    assert "genitive" in captured.err


def test_missing_segmenter_is_an_error_not_a_pass_through(tmp_path, monkeypatch, capfd):
    def unavailable():
        raise SegmenterUnavailableError("No segmentation backend is available.")

    monkeypatch.setattr(boortho.cli, "default_segmenter", unavailable)
    out = tmp_path / "out.txt"
    status = main(["particles", str(write_input(tmp_path, PROSE)), "-o", str(out)])
    captured = capfd.readouterr()
    assert status == 2
    assert captured.out == ""
    assert "No segmentation backend" in captured.err
    assert not out.exists()


def test_unreadable_input_is_an_error(tmp_path, capsys):
    assert main(["particles", str(tmp_path / "missing.txt")]) == 2
    assert "boortho particles: error" in capsys.readouterr().err
