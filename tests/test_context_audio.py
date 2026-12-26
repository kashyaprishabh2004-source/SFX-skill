import sys
import tempfile
from pathlib import Path
import unittest
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import local_vision
import pro
import semantic
import studio


class ContextAudioTests(unittest.TestCase):
    def test_activity_window(self):
        idx = next(i for i,c in enumerate(local_vision.CLASSES) if c[1]=='glass_slide')
        still = local_vision.observations([(0,idx,.96,0),(.5,idx,.92,0)])
        self.assertTrue(all(r['action']=='none' for r in still))
        rows = local_vision.observations([(0,idx,.96,0),(.5,idx,.92,.03),
                                           (1,idx,.9,.03),(1.5,idx,.9,0)])
        self.assertEqual(rows[1]['end'], 1)
        self.assertEqual(rows[1]['action'], 'glass_slide')

    def test_real_clips(self):
        library = ROOT/'assets/sfx_library'
        labels = ['water_pour','fire_burning','food_frying']
        observations = [dict(time=i+.117,end=i+.517,object='fixture',action=a,
                             confidence=.95,evidence='controlled timing',motion=.02)
                        for i,a in enumerate(labels)]
        base = semantic.plan(dict(duration=3,events=[]),library,observations)
        self.assertEqual([c['reason'] for c in base], labels)
        mix,cues = pro.build([],30,3,library,np.zeros(101),base,bed=[],studio_mode=True)
        self.assertEqual([c['context_trim_db'] for c in cues],[-3,-7,-7])
        for i,cue in enumerate(cues):
            self.assertEqual(cue['anchor_time'],i+.117)
            self.assertAlmostEqual(cue['duration'],.4)
            frame = mix[i*pro.RATE:(i+1)*pro.RATE]
            self.assertFalse(np.any(frame[:5616]))
            self.assertTrue(np.any(frame[5616:24816]))
            self.assertFalse(np.any(frame[24816:]))

    def test_sweep_duration(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            candidates = []
            for speed,duration in [('medium',.65),('fast',.32)]:
                name = 'whoosh-'+speed+'-soft.wav'
                (root/name).touch()
                candidates.append(dict(file=name,duration=duration,peak=.5))
            for strength,speed in [(9,'medium'),(20,'fast')]:
                ranked = studio.rank('sweep',candidates,root,None,{},30,30,strength,0)
                self.assertIn(speed,ranked[0])
