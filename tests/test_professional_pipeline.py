import sys
import unittest
from unittest.mock import patch
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import professional_pipeline as p

class PipelineTest(unittest.TestCase):
    def test_compare(self):
        features=np.eye(4)
        with patch.object(p.alignment,"sample",return_value=([0,1,2,3],features)), patch.object(p.trim,"probe",return_value=4), patch.object(p.trim,"detect",return_value=[]), patch.object(p.audio,"analyze",return_value={"integrated_lufs":-16}), patch.object(p.motion,"frames",return_value=[]):
            report=p.compare(Path("raw"),Path("reference"))
        self.assertEqual(report["alignment"]["matched_fraction"],1)
        self.assertEqual(report["trim_plan"]["keep"],[[0,4]])
        self.assertEqual(report["reference_motion"],[])
