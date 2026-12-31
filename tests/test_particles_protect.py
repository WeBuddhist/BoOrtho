"""Protected spans and the applied/skipped report: ported from tibetan-particles tests/test_protect.py."""
import unittest

from boortho.protect import NOT_TIBETAN, protected_spans
from tests.helpers import fix, fixed

PROSE = "བོད་གྱི་སྐད་ཡིག།"                      # wrong particle: ད takes ཀྱི
PROSE_FIXED = "བོད་ཀྱི་སྐད་ཡིག།"
MANTRA = "ཨོཾ་ཨཱཿཧཱུྃ་བཛྲ་གུ་རུ་པདྨ་སིདྡྷི་ཧཱུྃ།"
MANTRA_WITH_BAD_PARTICLE = "ཨོཾ་ཧཱུྃ་བོད་གྱི་པདྨ་ཧཱུྃ།"   # a mantra clause that contains a wrong-looking particle


class TestProtectedSpans(unittest.TestCase):
    def test_plain_prose_has_no_protected_span(self):
        for text in (PROSE, "ཁང་པའི་སྒོ་ཁ་ཕྱེ།", "ཁྱིམ་ཀྱིས་ལས་ཀ་བྱས།", ""):
            with self.subTest(text=text):
                self.assertEqual(protected_spans(text), [])

    def test_mantra_clause_is_protected_whole(self):
        spans = protected_spans(MANTRA)
        self.assertEqual([(s.start, s.end, s.kind) for s in spans], [(0, len(MANTRA) - 1, "mantra")])

    def test_om_opening_protects_the_clause(self):
        spans = protected_spans("ཨོཾ་མ་ཎི་པདྨེ་ཧཱུྃ།")
        self.assertEqual([s.kind for s in spans], ["mantra"])

    def test_lha_is_tibetan_but_other_letters_over_ha_are_not(self):
        self.assertIsNone(NOT_TIBETAN.search("ལྷ་ཁང་"))
        for syllable in ("དྷ", "བྷ", "གྷ"):
            with self.subTest(syllable=syllable):
                self.assertIsNotNone(NOT_TIBETAN.search(syllable))

    def test_one_sanskrit_mark_in_prose_is_not_enough(self):
        text = "ཧཱུྃ་གི་སྐད་ཡིག།"
        self.assertEqual(protected_spans(text), [])

    def test_bracket_quotes(self):
        text = "ཁོང་གིས་“བོད་གྱི་སྐད”ཅེས་སྨྲས།"
        spans = protected_spans(text)
        self.assertEqual([s.kind for s in spans], ["quote"])
        s = spans[0]
        self.assertEqual(text[s.start:s.end], "“བོད་གྱི་སྐད”")

    def test_spans_sorted_and_merged(self):
        text = "“ཨོཾ་ཧཱུྃ་ཧཱུྃ་པདྨ།”"
        spans = protected_spans(text)
        self.assertEqual(len(spans), 1)
        self.assertEqual(spans[0].kind, "mantra+quote")


class TestApplyParticlesReport(unittest.TestCase):
    def test_unprotected_report_text_equals_edits_applied(self):
        for text in (PROSE, PROSE_FIXED, MANTRA, MANTRA_WITH_BAD_PARTICLE, "ཁྱིམ་ཀྱིས་ལས་ཀ་བྱས།"):
            with self.subTest(text=text):
                self.assertEqual(fix(text).text, fixed(text))

    def test_report_lists_the_applied_edit_with_offsets(self):
        r = fix(PROSE)
        self.assertEqual(r.text, PROSE_FIXED)
        self.assertEqual(len(r.applied), 1)
        e = r.applied[0]
        self.assertEqual((PROSE[e.start:e.end], e.expected), ("གྱི", "ཀྱི"))
        self.assertEqual(r.skipped, [])

    def test_protected_span_skips_the_edit_and_reports_it(self):
        unprotected = fix(MANTRA_WITH_BAD_PARTICLE, protect=False)
        protected = fix(MANTRA_WITH_BAD_PARTICLE, protect=True)
        if not unprotected.applied:
            self.skipTest("this tokenizer makes no edit here, nothing to protect")
        self.assertEqual(protected.text, MANTRA_WITH_BAD_PARTICLE)
        self.assertEqual(protected.applied, [])
        self.assertEqual(len(protected.skipped), len(unprotected.applied))

    def test_text_outside_the_protected_span_is_still_fixed(self):
        text = MANTRA_WITH_BAD_PARTICLE + PROSE
        out = fix(text, protect=True).text
        self.assertEqual(out, MANTRA_WITH_BAD_PARTICLE + PROSE_FIXED)

    def test_quote_keeps_its_wrong_particle_but_prose_outside_is_fixed(self):
        text = "“བོད་གྱི་སྐད” དང་བོད་གྱི་ཡུལ།"
        out = fix(text, protect=True).text
        self.assertEqual(out, "“བོད་གྱི་སྐད” དང་བོད་ཀྱི་ཡུལ།")

    def test_protection_never_adds_edits(self):
        for text in (PROSE, MANTRA, MANTRA_WITH_BAD_PARTICLE + PROSE):
            a = fix(text, protect=False)
            b = fix(text, protect=True)
            self.assertLessEqual(len(b.applied), len(a.applied))
