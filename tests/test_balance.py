import sys
from pathlib import Path
import unittest
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import pro


def choose(events,bed=(),voice=1):
    layers = [(n,k,p,None) for n,k,p in pro.sequence(events,30)]
    return pro.balance(layers,events,30,np.array([voice]),bed)


class BalanceTests(unittest.TestCase):
    def test_tick_budget(self):
        events = [dict(kind='counter',frame=n,ticks=[n,n+6,n+12]) for n in (30,60,120)]
        kept,_,audit = choose(events)
        self.assertEqual([x[0] for x in kept],[30,120])
        self.assertEqual(len(audit),9)

    def test_hush(self):
        events = [dict(kind='counter',frame=30,ticks=[30,36,42])]
        kept,_,audit = choose(events,np.zeros(32000))
        self.assertFalse(kept)
        self.assertEqual(audit[0]['decision'],'quiet passage')

    def test_accent_priority(self):
        events = [dict(kind='sweep',frame=n,change=v) for n,v in [(30,12),(45,21),(90,13)]]
        kept,_,_ = choose(events)
        self.assertEqual(sorted(x[0] for x in kept),[45,48,90])

    def test_speech(self):
        events = [dict(kind='sweep',frame=30,change=8)]
        self.assertFalse(choose(events)[0])
        self.assertTrue(choose(events,voice=0)[0])
