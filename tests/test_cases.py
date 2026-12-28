"""What the rules do to real spellings, one line per case.

`tests/data/cases/*.tsv` hold a text, the passes to run on it, and what should
come out. A case whose status is `todo` is known to fail: it is expected to, and
the suite fails when it starts to pass, so that its status gets updated. A text
that should not change has itself as the expected result.

The segmenter replays what botok gave for each text; to record new texts, run
with BOORTHO_RECORD_TOKENS=1 and botok installed.
"""

import csv
from pathlib import Path

import pytest

from boortho import normalize
from tests.helpers import RecordedSegmenter, assert_round_trip

CASES = Path(__file__).parent / "data" / "cases"


def cases():
    for path in sorted(CASES.glob("*.tsv")):
        with path.open(encoding="utf-8", newline="") as file:
            for row in csv.DictReader(file, delimiter="\t", quoting=csv.QUOTE_NONE):
                assert row["status"] in ("works", "todo"), row
                todo = pytest.mark.xfail(strict=True, reason=row["note"])
                yield pytest.param(
                    row["types"].split(","),
                    row["text"],
                    row["expected"],
                    marks=[todo] if row["status"] == "todo" else [],
                    id=f"{path.stem}: {row['text']} ({row['note']})",
                )


@pytest.mark.parametrize("types, text, expected", list(cases()))
def test_case(types, text, expected):
    result = normalize(text, types=types, segmenter=RecordedSegmenter())

    assert result.text == expected
    assert_round_trip(text, result)
