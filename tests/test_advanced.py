import sys,tempfile,unittest
from pathlib import Path
import cv2,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from advanced import scan,select
class VisualTest(unittest.TestCase):
    def test_cut_and_static(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'test.avi'; w=cv2.VideoWriter(str(p),cv2.VideoWriter_fourcc(*'MJPG'),30,(160,120))
            for i in range(90): w.write(np.full((120,160,3),(20,20,20) if i<45 else (30,220,220),np.uint8))
            w.release(); r=scan(p); cuts=[e for e in r['events'] if e['type']=='hard_cut']; self.assertEqual(len(cuts),1); self.assertAlmostEqual(cuts[0]['time'],1.5,delta=.08); self.assertTrue(select(r,Path(__file__).resolve().parents[1]/'assets/sfx_library'))
if __name__=='__main__': unittest.main()
