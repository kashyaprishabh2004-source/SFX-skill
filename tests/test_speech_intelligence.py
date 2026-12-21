import sys
import unittest
from types import SimpleNamespace as NS
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from speech_intelligence import normalize

class SpeechTest(unittest.TestCase):
    def test_grouping(self):
        words=[NS(start=0,end=.4,word="Hello",probability=.9),NS(start=.5,end=.8,word=" world",probability=.8),NS(start=2,end=2.5,word=" Again",probability=.7)]
        w,d=normalize([NS(words=words)])
        self.assertEqual(len(w),3)
        self.assertEqual(len(d),2)
        self.assertEqual(d[0]["text"],"Hello world")
        self.assertEqual(d[0]["end"],.8)
    def test_empty_and_invalid(self):
        self.assertEqual(normalize([NS(words=None),NS(words=[NS(start=2,end=1)])]),([],[]))
