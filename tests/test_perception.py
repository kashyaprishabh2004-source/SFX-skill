import sys
from pathlib import Path
import unittest
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import perception as p


class PerceptionTests(unittest.TestCase):
    def test_counter_only_on_numeric_changes(self):
        rows = [(i*3,44,14,x,.99) for i,x in enumerate(
            ['POPULATION','0.0','0.0','0.4 CR0RE','0.8 CRORE','1.3','1.3'])]
        e = p.refine([dict(kind='counter',frame=0,ticks=[0,1])],rows,30)
        self.assertEqual(e[0]['ticks'],[9,15])

    def test_static_and_misread(self):
        rows = [(i*3,40,55,x,.95) for i,x in enumerate(['25','25','26','25','25'])]
        self.assertEqual(p.counters(rows,30),[])

    def test_spatial_isolation(self):
        self.assertEqual(p.counters([(3,1,2,'15',1),(6,1,99,'16',1),(9,1,2,'17',1)],30),[])

    def test_probability(self):
        env = p.envelope(np.r_[np.zeros(10),np.ones(10),np.zeros(10)])
        self.assertEqual(env[0],0)
        self.assertAlmostEqual(env[16],1)
        self.assertEqual(env[-1],0)
