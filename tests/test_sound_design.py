import sys
from pathlib import Path
import unittest
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
import semantic
import pro
import sound_design as design


class SoundTests(unittest.TestCase):
    def test_loop_and_distance(self):
        root = ROOT/'assets/sfx_library'
        obs = [dict(time=.2,end=5.5,action='fire_burning',confidence=.94,
                    object='fire',evidence='test',screen_x=.85)]
        base = semantic.plan(dict(duration=6,events=[]),root,obs)
        def build(meters):
            return pro.build([],30,6,root,np.zeros(201),base,bed=[],studio_mode=True,
                             distance_m=meters,scenes=[dict(time=0,object='room',confidence=.91)])
        near, cues = build(1)
        far, _ = build(2)
        self.assertTrue(cues[0]['looped'])
        self.assertEqual(cues[0]['space'],'room')
        self.assertEqual(cues[0]['duration'],5.3)
        self.assertTrue(np.any(near[5*pro.RATE:]))
        self.assertFalse(np.any(near[264000:]))
        self.assertGreater(np.linalg.norm(near[:,1]), np.linalg.norm(near[:,0]))
        np.testing.assert_allclose(far,near*.5,atol=1e-6)

    def test_motion_and_reflections(self):
        dry, start, end = design.spatialize(np.ones(500),1,'sweep',False,48000)
        self.assertLess(start,0)
        self.assertGreater(end,0)
        self.assertGreater(dry[0,0],dry[0,1])
        pulse = np.zeros(12000)
        pulse[0] = 1
        room,_,_ = design.spatialize(pulse,0,'cut',True,48000)
        self.assertTrue(np.any(room[1:]))
        self.assertFalse(np.array_equal(room[:,0],room[:,1]))
        self.assertTrue(np.any(design.impact_body(pulse,48000)))

    def test_rotate_files(self):
        obs = [dict(time=t,object='food',action='food_chop',confidence=.93,
                    evidence='fixture') for t in (1,4)]
        cues = semantic.plan(dict(duration=6,events=[]),ROOT/'assets/sfx_library',obs)
        self.assertEqual(len({c['file'] for c in cues}),2)
