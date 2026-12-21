import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from retake_detection import detect,tokens

def row(t,s):
    return {"start":t,"end":t+1,"text":s}

class RetakeTest(unittest.TestCase):
    def test_repeat(self):
        self.assertEqual(detect([row(0,"Book your consultation today"),row(3,"Book your consultation today!")])[0]["type"],"possible_repeat")
    def test_restart(self):
        self.assertEqual(detect([row(0,"Book your consultation today"),row(3,"Book your consultation today with us")])[0]["type"],"possible_restart")
    def test_unrelated_and_distant(self):
        self.assertEqual(detect([row(0,"Book your consultation today"),row(3,"We offer property management"),row(90,"Book your consultation today")]),[])
    def test_unicode(self):
        self.assertEqual(tokens("आपका अपना देसी सामान"),["आपका","अपना","देसी","सामान"])
