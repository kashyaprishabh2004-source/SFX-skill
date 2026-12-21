import sys
import unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import studio


class StudioTests(unittest.TestCase):
    def test_rhythm(self):
        audio = np.zeros(160000)
        for n in range(4000,len(audio),8000):
            audio[n:n+960] = np.sin(np.arange(960)*2*np.pi*95/16000)
        times = studio.beats(audio)
        self.assertGreater(len(times),15)
        self.assertAlmostEqual(np.median(np.diff(times)),.5,places=2)

    def test_abstain(self):
        self.assertEqual(studio.beats(np.zeros(160000)),[])
        self.assertEqual(studio.beats(np.random.default_rng(7).normal(size=160000)),[])

    def test_snap(self):
        self.assertEqual(studio.snap(1,'counter',[1.01],30),1)
        self.assertEqual(studio.snap(1,'accent',[1.05],30),1)
        self.assertEqual(studio.snap(1,'sweep',[1.02],30),1.02)
