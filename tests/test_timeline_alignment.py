import sys
import unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from timeline_alignment import align

class AlignmentTest(unittest.TestCase):
    def test_trim_and_insert(self):
        raw=np.eye(12)
        edited=np.vstack([raw[2],raw[5],np.zeros(12),raw[9]])
        self.assertEqual([(j,i) for j,i,_ in align(raw,edited)],[(0,2),(1,5),(3,9)])
    def test_repeated_shot(self):
        raw=np.eye(12)
        raw[9]=raw[2]
        self.assertEqual(align(raw,raw[2:3]),[])
    def test_reordered_shots(self):
        raw=np.eye(12)
        matches=align(raw,raw[[8,2,5]])
        self.assertEqual([(j,i) for j,i,_ in matches],[(1,2),(2,5)])
