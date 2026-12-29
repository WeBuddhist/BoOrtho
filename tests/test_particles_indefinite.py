"""The indefinite group: ported from tibetan-particles tests/test_indefinite.py."""
import unittest

from tests.helpers import fix, fixed

G = ["indefinite"]
SWAPS = [
    ("ཁྱེད་ཚོ་བསམ་ཅིག།", "ཁྱེད་ཚོ་བསམ་ཅིག།"),        # མ -> ཞིག is only suggested
    ("འདིར་ཐོན་ཞིག།", "འདིར་ཐོན་ཞིག།"),               # ན has no rule: both occur, left alone
]
UNCHANGED = [
    "རྫོགས་པར་འགྱུར་ཅིག།",           # ར has no rule
    "འདི་ཀློག་ཅིག་ཅེས་བཤད།",           # ག is below the 95% bar
    "ཁྱེད་གཟིགས་ཞིག་ཅེས་བཤད།",         # ས is below the 95% bar
    "འཕང་བར་འཛུམ་ཤིག་གེར་བཞུད་དོ།",    # ཤིག་གེར is an ideophone, not the particle
]


class Indefinite(unittest.TestCase):
    def test_swaps(self):
        for text, want in SWAPS:
            with self.subTest(text=text):
                self.assertEqual(fixed(text, G), want)

    def test_unchanged(self):
        for text in UNCHANGED:
            with self.subTest(text=text):
                self.assertEqual(fixed(text, G), text)

    def test_runs_by_default(self):
        skipped = fix("ཁྱེད་ཚོ་བསམ་ཅིག།").skipped
        self.assertEqual([(e.found, e.expected) for e in skipped], [("ཅིག", "ཞིག")])
