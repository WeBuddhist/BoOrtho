"""Hand-written safety sentences: ported from tibetan-particles tests/test_traps.py."""
import unittest

from tests.helpers import fixed

# (label, input, expected output). expected == input means "must pass untouched".
TRAPS = [
    ("1  whitelist ཤིན་ཏུ, agentive ཀྱིས after ས (correct)",
     "སློབ་མ་རྣམས་ཀྱིས་དཔེ་དེབ་དེ་ཤིན་ཏུ་ལེགས་པར་བཀླགས་ནས་གནད་དོན་རྣམས་ངེས་པར་བྱས།", None),
    ("2  agentive གིས after ང (correct), compound དམིགས་བསྟན",
     "ཁོང་གིས་དམིགས་བསྟན་ལས་ཀ་བྱས།", None),
    ("3  auxiliary བྱེད་ཀྱི་ཡོད, ཀྱི after ད (correct)",
     "ཁོ་རང་ཚོས་དེ་རིང་ལས་ཀ་བྱེད་ཀྱི་ཡོད།", None),
    ("4  negation མ་ and ཡི་གེ, agentive གིས (correct)",
     "ཁོང་གིས་ཡི་གེ་དེ་མ་བྲིས་པར་སྔ་དྲོ་སློབ་གྲྭར་སོང་སྟེ་དགེ་རྒན་ལ་ཐུག་འཕྲད་བྱས།", None),
    ("5  genitive ཀྱི after ད (correct)",
     "བོད་ཀྱི་རིག་གཞུང་དང་སྤྱི་ཚོགས་ཀྱི་གནས་ཚུལ་ནི་ཧ་ཅང་ཕྱུག་པོ་དང་སྣ་མང་ཡོད།", None),
    ("6  agentive ཀྱིས after ས (correct)",
     "བཀྲ་ཤིས་ཀྱིས་དེབ་དེ་ཀློག་བཞིན་འདུག", None),
    ("7  agentive གྱིས after ར (correct)",
     "དཔའ་བོའི་དཔའ་ངར་གྱིས་དགྲ་བོ་ཕམ་པར་བྱས་ཏེ་ཡུལ་མི་རྣམས་ལ་ཞི་བདེ་བསྐྲུན།", None),
    ("8  words that merely contain particle-like pieces",
     "ཆོས་རྒྱུད་འཛིན་མཁན་ཚོས་གཙུག་ལག་ཁང་དུ་མཆོད་འབུལ་བྱས།", None),
    ("9  MISMATCH: བོད་གྱི -> བོད་ཀྱི (ད takes ཀྱི)",
     "བོད་གྱི་སྐད་ཡིག་འདི་ཉམས་གསོ་བྱེད་དགོས།", "བོད་ཀྱི་སྐད་ཡིག་འདི་ཉམས་གསོ་བྱེད་དགོས།"),
    ("10 MISMATCH: ཁོང་གྱིས -> ཁོང་གིས (ང takes གིས)",
     "ཁོང་གྱིས་ཡི་གེ་དེ་བྲིས་སོང་།", "ཁོང་གིས་ཡི་གེ་དེ་བྲིས་སོང་།"),
    ("10b MISMATCH: ཁོང་ཀྱིས -> ཁོང་གིས",
     "ཁོང་ཀྱིས་ཡི་གེ་དེ་བྲིས་སོང་།", "ཁོང་གིས་ཡི་གེ་དེ་བྲིས་སོང་།"),
    ("10c as pasted: correct, stray space before the tsheg (pre_process_text removes it upstream)",
     "ཁོང་གིས ་ཡི་གེ་དེ་བྲིས་སོང་།", None),
]


class TestTraps(unittest.TestCase):
    def test_traps(self):
        for label, text, expected in TRAPS:
            with self.subTest(case=label):
                self.assertEqual(fixed(text), text if expected is None else expected)
