"""Adversarial cases: text where a naive particle rule would make a false edit.

Ported from tibetan-particles tests/test_adversarial_ambiguities.py. Every case in
tests/data/adversarial_cases.tsv must come back 100% unchanged, with no edits reported.
"""
import csv
import unittest
from pathlib import Path

from tests.helpers import edits, fixed

HERE = Path(__file__).resolve().parent

CATEGORIES = {"neg_ma", "la_don", "connective", "compound", "quote", "sgra_bsdus", "mantra",
              "long_clauses", "honorific_nominal", "lexical_lookalike"}


def load_cases():
    with open(HERE / "data" / "adversarial_cases.tsv", encoding="utf-8", newline="") as f:
        rows = [r for r in csv.reader(f, delimiter="\t") if r and not r[0].startswith("#")]
    return [(c, t, n) for c, t, n in rows]


CASES = load_cases()


class TestAdversarialUnchanged(unittest.TestCase):
    def test_every_category_is_present(self):
        self.assertEqual({c for c, _, _ in CASES}, CATEGORIES)

    def test_unchanged_and_no_edits(self):
        for cat, text, why in CASES:
            with self.subTest(category=cat, text=text, why=why):
                self.assertEqual(edits(text), [])
                self.assertEqual(fixed(text), text)

    def test_sentences_stay_unchanged_when_joined(self):
        # the same text as one long line: context must not matter
        text = "".join(t for _, t, _ in CASES)
        self.assertEqual(fixed(text), text)


# Real corpus text the rule used to change although it is not an error: རྐྱེན་ཀྱིས (13% of the uses of རྐྱེན
# with an agentive in BoCorpus). Fixed by data/ambiguous.json.
KNOWN_FALSE_POSITIVES = [
    "ཇི་ལྟར་རྐྱེན་ཀྱིས་འབྱུང་བ་ཡིན།",
]


class TestKnownFalsePositives(unittest.TestCase):
    def test_repeated_phrase_after_na_is_unchanged(self):
        for text in KNOWN_FALSE_POSITIVES:
            self.assertEqual(fixed(text), text)
