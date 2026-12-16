"""Exceptions learned from BoCorpus: ported from tibetan-particles tests/test_corpus_exceptions.py."""
import unittest

from tests.helpers import fixed


def fix_text(text):
    return fixed(text, ["genitive", "quote", "inclusive"])


class CorpusExceptions(unittest.TestCase):
    def test_unchanged(self):
        for text in (
            "སྲེག་གྱིས་ཤིག",                     # imperative of བྱེད, not the agentive
            "ཁྲུས་གྱིས་ཤིག",
            "དག་ཡང་དག་པར་བསྐྱེད།",               # ཡང་དག is "genuine", ཡང is not a particle there
            "རྐྱེན་ཀྱིས་ཚོར་བ།",                 # varies in the corpus (13% ཀྱིས)
            "ཏིང་ངེ་འཛིན་ཅེས་བྱ་བ།",
        ):
            with self.subTest(text=text):
                self.assertEqual(fix_text(text), text)

    def test_ordinary_syllables_still_fixed(self):
        # upstream also checked ཅན་ཀྱི, but its string-rule path (dropped here) was the only one that
        # fixed it: botok tags ཅན་ itself as PART, so the engine sees a particle after a particle.
        self.assertEqual(fix_text("ཅན་ཀྱི་དོན།"), "ཅན་ཀྱི་དོན།")
        self.assertEqual(fix_text("བོད་གྱི་སྐད།"), "བོད་ཀྱི་སྐད།")
