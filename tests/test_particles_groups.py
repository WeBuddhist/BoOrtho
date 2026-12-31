"""The particle rules (all nine groups), run through the engine with a recorded-token segmenter.

Ported from tibetan-particles tests/test_groups.py."""
import unittest
from dataclasses import replace
from pathlib import Path

import pytest

from boortho.particles import apply_particles, particle_edits
from boortho.protect import protected_spans
from boortho.rules import DEFAULT_GROUPS, GROUP_SPECS, GROUPS
from tests.helpers import RecordedTokenSegmenter, edits, fix, fixed

# (group, wrong, expected)
FIXES = [
    ("quote",
     "དགེ་རྒན་གྱིས་སློབ་མ་ལ་ཁྱོད་ཀྱི་མིང་ཅི་སྨྲས་ཅེས་དྲིས་པར་སློབ་མས་ཡ་ལན་བཏབ།",
     "དགེ་རྒན་གྱིས་སློབ་མ་ལ་ཁྱོད་ཀྱི་མིང་ཅི་སྨྲས་ཞེས་དྲིས་པར་སློབ་མས་ཡ་ལན་བཏབ།"),  # ས -> ཞེས
    ("quote",
     "མི་དེས་གྲོགས་པོའི་མདུན་དུ་ཁོང་གིས་ཡིག་ཞེས་སྨྲས་པས་ཚང་མ་ཧ་ལས་པར་གྱུར།",
     "མི་དེས་གྲོགས་པོའི་མདུན་དུ་ཁོང་གིས་ཡིག་ཅེས་སྨྲས་པས་ཚང་མ་ཧ་ལས་པར་གྱུར།"),  # ག -> ཅེས
    ("inclusive",
     "ཁོང་གིས་དཔེ་ཆ་བཀླགས་ནས་ཁོང་ཀྱང་སོང་སྟེ་ཚོགས་འདུའི་ནང་དུ་ཞུགས།",
     "ཁོང་གིས་དཔེ་ཆ་བཀླགས་ནས་ཁོང་ཡང་སོང་སྟེ་ཚོགས་འདུའི་ནང་དུ་ཞུགས།"),  # ང -> ཡང
]

# Already right, or a letter the table does not decide: must come back unchanged in every mode.
UNCHANGED = [
    ("quote", "ཁོང་གིས་ལས་ཀ་བྱས་ཞེས་སྨྲས།"),             # ས -> ཞེས, already right
    ("quote", "ཡིག་ཅེས་བྱ་བ་དེ་མཐོང་།"),                 # ཅེས་བྱ་བ་ is a word
    ("quote", "ཡིན། ཅེས་དྲིས།"),                          # a shad before the marker blocks the swap
    ("quote", "ཡུལ་ཅེས་སྨྲས།"),                            # ལ is not in the table
    ("inclusive", "བཀྲ་ཤིས་ཀྱང་སོང་།"),                    # ས is not in the table (86% only)
    ("inclusive", "ཐོག་ཡང་བཀླགས་སོ།"),                    # ག: ཀྱང is only suggested
    ("inclusive", "ཆོས་ཡང་བཤད།"),                          # ས: left alone
    ("inclusive", "ང་ཀྱང་སོང་།"),                          # one-letter syllable never decides
    ("inclusive", "ཁོང་ཡང་སོང་།"),                         # already right
]


class TestGroups(unittest.TestCase):
    def test_default_runs_every_rule(self):
        self.assertEqual(DEFAULT_GROUPS, GROUPS)
        for _, wrong, expected in FIXES:
            self.assertEqual(fixed(wrong), expected)

    def test_wrong_forms_are_swapped_by_group(self):
        for group, wrong, expected in FIXES:
            with self.subTest(group=group, text=wrong):
                self.assertEqual(fixed(wrong, [group]), expected)
                self.assertEqual(edits(expected, [group]), [])

    def test_text_that_is_right_or_undecided_is_unchanged(self):
        for group, text in UNCHANGED:
            with self.subTest(group=group, text=text):
                self.assertEqual(fixed(text, [group]), text)

    def test_all_groups_together_match_each_group_alone(self):
        text = "བཀྲ་ཤིས་ཀྱིས་གྲོགས་པོ་ལ་ཁོང་ཀྱང་ཁྱོད་གྱི་མིང་ཅི་སྨྲས་ཅེས་དྲིས་ཏེ་སྐད་ཆ་བཤད།"
        both = fixed(text, ["genitive", "quote", "inclusive"])
        self.assertEqual(both, "བཀྲ་ཤིས་ཀྱིས་གྲོགས་པོ་ལ་ཁོང་ཡང་ཁྱོད་ཀྱི་མིང་ཅི་སྨྲས་ཞེས་དྲིས་ཏེ་སྐད་ཆ་བཤད།")

    def test_unknown_group_is_an_error(self):
        with self.assertRaises(ValueError):
            edits("ཁོང་ཀྱང་སོང་།", groups=["la-don"])

    def test_protected_spans_apply_to_every_group(self):
        text = "ཨོཾ་ཁོང་ཀྱང་པདྨ་ཧཱུྃ། ཁོང་ཀྱང་སོང་།"
        r = fix(text, ["inclusive"], protect=True)
        self.assertEqual(len(r.skipped), 1)
        self.assertEqual(len(r.applied), 1)
        self.assertEqual(r.text, "ཨོཾ་ཁོང་ཀྱང་པདྨ་ཧཱུྃ། ཁོང་ཡང་སོང་།")

    def test_never_inserts_or_deletes(self):
        for group, wrong, _ in FIXES:
            out = fixed(wrong, [group])
            self.assertEqual(wrong.count("་"), out.count("་"))
            self.assertEqual(wrong.count("།"), out.count("།"))


# Groups that need Botok: wrong form -> expected, then text that must stay.
BOTOK_FIXES = [
    ("ending", "ཁོང་བསྡད་སོ།", "ཁོང་བསྡད་དོ།"),            # ད -> དོ
    ("ending", "ཁོང་ཕྱིན་དོ།", "ཁོང་ཕྱིན་ནོ།"),             # ན -> ནོ
    ("ending", "ཁོང་བཤག་སོ།", "ཁོང་བཤག་གོ།"),             # ག -> གོ
    ("ending", "ཁོང་བསྒྲུབ་སོ།", "ཁོང་བསྒྲུབ་བོ།"),         # བ -> བོ
    ("ending", "ཁོང་བསམ་སོ།", "ཁོང་བསམ་མོ།"),             # མ -> མོ
    ("ending", "ཁོང་འགྱུར་སོ།", "ཁོང་འགྱུར་རོ།"),           # ར -> རོ
    ("ending", "ཁོང་གསལ་སོ།", "ཁོང་གསལ་ལོ།"),             # ལ -> ལོ
    ("ending",
     "སློབ་དཔོན་གྱིས་སློབ་མ་རྣམས་ལ་ཆོས་ཀྱི་གནད་དོན་གསལ་པོར་གསུང་དོ།",
     "སློབ་དཔོན་གྱིས་སློབ་མ་རྣམས་ལ་ཆོས་ཀྱི་གནད་དོན་གསལ་པོར་གསུང་ངོ།"),  # ང -> ངོ
    ("ladon", "ཁོང་ཚིག་དུ་འགྲོ།", "ཁོང་ཚིག་ཏུ་འགྲོ།"),       # ག -> ཏུ
    ("ladon", "ཁོང་སྨན་ཏུ་འགྲོ།", "ཁོང་སྨན་དུ་འགྲོ།"),         # ན -> དུ
    ("ladon", "ཁོང་ཡུལ་ཏུ་འགྲོ།", "ཁོང་ཡུལ་དུ་འགྲོ།"),         # ལ -> དུ
    ("ladon", "ཁོང་ཕྱོགས་དུ་བལྟས།", "ཁོང་ཕྱོགས་སུ་བལྟས།"),    # ས -> སུ
    ("ladon",
     "དཀའ་ངལ་མང་པོ་བརྒྱུད་རྗེས་དོན་དངོས་མངོན་ཏུ་བལྟས་ནས་ཐག་གཅོད་བྱས།",
     "དཀའ་ངལ་མང་པོ་བརྒྱུད་རྗེས་དོན་དངོས་མངོན་དུ་བལྟས་ནས་ཐག་གཅོད་བྱས།"),  # ན -> དུ
    ("ladon", "ཁོང་ཕྱོགས་ཏུ་བལྟས།", "ཁོང་ཕྱོགས་སུ་བལྟས།"),    # ས -> སུ
    ("connective", "བྱས་སྟེ་སོང་།", "བྱས་ཏེ་སོང་།"),          # ས -> ཏེ
    ("connective", "ཁོང་ཚིག་ཏེ་སོང་།", "ཁོང་ཚིག་སྟེ་སོང་།"),    # ག -> སྟེ
    ("converb", "ཁོང་ཀློག་ཤིང་བསྡད།", "ཁོང་ཀློག་ཅིང་བསྡད།"),  # ག -> ཅིང
    ("converb",
     "མཁས་པ་རྣམས་ཀྱིས་གཞུང་ཆེན་པོ་རྣམས་ལ་གསུངས་ཅིང་བཞུགས་པ་ནི་དགེ་མཚན་ཆེ།",
     "མཁས་པ་རྣམས་ཀྱིས་གཞུང་ཆེན་པོ་རྣམས་ལ་གསུངས་ཤིང་བཞུགས་པ་ནི་དགེ་མཚན་ཆེ།"),  # ས -> ཤིང
    ("question", "ཡོད་འམ།", "ཡོད་དམ།"),                    # ད -> དམ
    ("question",
     "ཁྱོད་ཀྱིས་དེ་རིང་དཔེ་དེབ་གསར་པ་དེ་གཟིགས་འམ་ཞེས་དྲིས་པ་ཡིན།",
     "ཁྱོད་ཀྱིས་དེ་རིང་དཔེ་དེབ་གསར་པ་དེ་གཟིགས་སམ་ཞེས་དྲིས་པ་ཡིན།"),  # ས -> སམ
    ("question", "ཡིན་འམ།", "ཡིན་ནམ།"),                    # ན -> ནམ
]
BOTOK_UNCHANGED = [
    ("ending", "ཁོང་ཕྱིན་ནོ།"),                 # already right
    ("ending", "ཁོང་བསྡད་དོ་སོང་།"),              # not the last syllable before a shad
    ("ending", "རྒྱལ་མོ་དེ་སོང་།"),               # རྒྱལ་མོ་ is a word, not an ending particle
    ("ending", "ཁོང་བསྡད།"),                     # no ending particle
    ("question", "ཡིན་ནམ།"),                    # already right
    ("question", "ཡོད་དམ།"),                    # already right
    ("question", "གཟིགས་སམ།"),                  # already right
    ("ending", "ཁོང་གསུང་ངོ།"),                  # already right
    ("ladon", "ཁོང་དོན་དུ་འགྲོ།"),                 # already right
    ("ladon", "ཁོང་ཀུན་ཏུ་འགྲོ།"),                 # protected word
    ("ladon", "ཕ་རོལ་ཏུ་ཕྱིན་པ།"),                  # protected word
    ("ladon", "སློབ་ཕྲུག་རྣམས་སློབ་གྲྭ་གྲོལ་བ་དང་ཕྱི་རོལ་ཏུ་འགྲོ་བཞིན་པའི་སྣང་ཚུལ་མཐོང་།"),  # da-drag
    ("ladon", "སློབ་ཕྲུག་རྣམས་སློབ་གྲྭ་གྲོལ་བ་དང་ཕྱི་རོལ་དུ་འགྲོ་བཞིན་པའི་སྣང་ཚུལ་མཐོང་།"),
    ("converb", "ཁོང་ཕྱིན་ཅིང་བསྡད།"),              # ན has no rule: ཅིང and ཞིང both occur
    ("ladon", "ཁོང་ཚིག་ཏུ་འགྲོ།"),                # already right
    ("ladon", "ཡུལ་ལ་འགྲོ།"),                     # ལ is a free la-don, never swapped
    ("ladon", "ཁོང་ཕྱོགས་སུ་བལྟས།"),               # already right
    ("ladon", "ཡོངས་སུ་རྫོགས།"),                   # protected word
    ("ladon", "སུ་ཡིན་ཞེས་དྲིས།"),                  # སུ here is "who"
    ("ladon", "ཁོང་ཚིག་སུ་འགྲོ།"),                  # an existing སུ is never rewritten
    ("ladon", "གང་ཟག་སུ་ལའང་འགྲོ།"),                # སུ as "who" after a noun
    ("connective", "བྱས་ཏེ་སོང་།"),                # already right
    ("connective", "ཆོས་དེ་མཐོང་།"),               # དེ here is "that", not a particle
    ("converb", "ཁོང་ཀློག་ཅིང་བསྡད།"),             # already right
    ("converb", "ཞིང་ཁ་ནང་དུ།"),                  # ཞིང is "field"
    ("question", "ནམ་མཁའ་ཆེ།"),                 # ནམ་མཁའ་ is a word
    ("question", "ཟ་གམ།"),                       # ག is not in the table
]


# ཞིང is "field, realm" as often as it is the converb: it is never swapped for ཅིང or ཤིང, whatever letter
# comes before it, and whether or not the tagger calls it a particle (botok 1.1.7 does).
ZHING = ["ཁོང་གསུངས་ཞིང་བསྡད།", "ཁོང་བསྡད་ཞིང་བསྡད།", "ཁོང་ཕྱིན་ཞིང་བསྡད།", "ཁོང་ཀློག་ཞིང་བསྡད།",
         "ཁོང་བསྒྲུབ་ཞིང་བསྡད།", "ཞིང་ཁའི་ལོ་ཏོག་བསྡུས།", "ཞིང་པ་ཁོང་ནི་ཡོད།",
         "སངས་རྒྱས་ཞིང་དུ་སྐྱེ།", "འགྲོ་ཀུན་རྣམ་དག་ཞིང་ལ་སྤྱོད།"]


class TestZhingIsNeverSwapped(unittest.TestCase):
    def test_zhing_stays(self):
        for text in ZHING:
            with self.subTest(text=text):
                self.assertEqual(fixed(text), text)
                self.assertEqual(edits(text, ["converb"]), [])

    def test_zhing_stays_when_it_is_tagged_as_a_particle(self):
        class ZhingIsAParticle(RecordedTokenSegmenter):
            def tokens(self, text):
                return [replace(t, pos="PART") if t.text == "ཞིང་" else t for t in super().tokens(text)]

        for text in ZHING:
            with self.subTest(text=text):
                self.assertEqual(apply_particles(text, ZhingIsAParticle(), ["converb"]).text, text)


class TestBotokOnlyGroups(unittest.TestCase):
    def test_group_names(self):
        self.assertEqual(set(GROUPS), {"genitive", "quote", "inclusive", "ending", "question", "ladon",
                                       "connective", "converb", "indefinite", "metre"})

    def test_wrong_forms_are_swapped(self):
        for group, wrong, expected in BOTOK_FIXES:
            with self.subTest(group=group, text=wrong):
                self.assertEqual(fixed(wrong, [group]), expected)
                self.assertEqual(edits(expected, [group]), [])

    def test_text_that_is_right_or_not_a_particle_is_unchanged(self):
        for group, text in BOTOK_UNCHANGED:
            with self.subTest(group=group, text=text):
                self.assertEqual(fixed(text, [group]), text)

    def test_default_runs_them_with_botok(self):
        for _, wrong, expected in BOTOK_FIXES:
            self.assertEqual(fixed(wrong), expected)

    def test_a_disabled_group_does_nothing(self):
        for group, wrong, _ in BOTOK_FIXES:
            others = [g for g in GROUPS if g != group]
            with self.subTest(group=group, text=wrong):
                self.assertEqual(fixed(wrong, others), wrong)


# Particles with one spelling, and groups that depend on meaning: no rule touches them.
UNTOUCHED = [
    "བདག་དང་ཁྱོད།", "ཆོས་དང་དོན།", "འདི་ལས་ལྷག་པ།", "བོད་ལས་སླེབས།", "བདག་ནི་འདིར་ཡོད།", "ལམ་ནི་རིང་པོ།",
    "ལྷ་ས་ར་ཕྱིན།", "ཕྱོགས་སུ་བལྟས།",                      # la-don ར སུ
    "ཁྱིམ་ལ་སོང་།", "ཡུལ་དུ་ཕྱིན།", "ལམ་ཏུ་འགྲོ།",            # la-don ལ དུ ཏུ
    "དེ་ནས་འགྲོ།", "བཤད་དེ་སོང་།",                          # connective དེ
    "བཤད་ཏེ་སོང་།",                                         # connective ཏེ after a letter with no rule
    "ཁོང་འགྲོ་ཞིང་བསྡད།", "ཁོང་ཀློག་ཅིང་བསྡད།", "ཁོང་བསམ་ཤིང་བསྡད།",   # converbs ཞིང ཅིང ཤིང
    "ཤིང་གི་ཡལ་ག་ལ་བྱ་བབས།", "ཞིང་ཁ་ནང་དུ།",                # ཤིང tree, ཞིང field
    "ཁོང་ཕྱིན་ཡང་མ་གོ།", "ཁོང་ཕྱིན་ཀྱང་མ་གོ།",                # inclusive after ན: both forms are used
    "སློབ་མ་ཡི་དེབ།", "སློབ་མའི་དེབ།",                      # ཡི and འི after a vowel
]


class TestUntouched(unittest.TestCase):
    def test_fixed_spelling_and_meaning_dependent_particles_are_never_changed(self):
        for text in UNTOUCHED:
            with self.subTest(text=text):
                self.assertEqual(fixed(text), text)
