import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import pro

ROOT = Path(__file__).resolve().parents[1]/'assets/sfx_library'


class ProTest(unittest.TestCase):
    def test_motion_peak(self):
        frames = [np.zeros((120,160),np.uint8) for _ in range(30)]
        for frame in frames[15:]:
            frame[:] = 140
        self.assertEqual([(e['frame'],e['kind']) for e in pro.inspect(frames,30)],[(15,'cut')])

    def test_tick_spacing_and_layers(self):
        layers = pro.sequence([dict(frame=5,kind='counter',ticks=[5,6,9,13]),
                               dict(frame=20,kind='sweep',change=18)],30)
        self.assertEqual([e[0] for e in layers],[5,9,13,20,23])

    def test_ducking_rotation_and_sync(self):
        events = [dict(frame=i,kind='sweep',change=8,pan=1) for i in (15,45,75)]
        mix,c = pro.build(events,30,3,ROOT,np.zeros(1))
        ducked,_ = pro.build(events,30,3,ROOT,np.ones(1))
        self.assertEqual(len(set(x['file'] for x in c)),3)
        self.assertAlmostEqual(float(np.max(ducked)/np.max(mix)),10**(-5/20),places=4)
        self.assertFalse(np.array_equal(mix[:,0],mix[:,1]))
        self.assertLessEqual(abs(np.argmax(np.sum(mix[:48000]**2,axis=1))-24000),1)

    def test_static_silence(self):
        self.assertEqual(pro.inspect([np.zeros((100,100),np.uint8)]*20,30),[])
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)/'silent.mp4'
            subprocess.run(['ffmpeg','-loglevel','error','-f','lavfi','-i',
                            'color=size=128x128:duration=1','-c:v','mpeg4',str(path)],check=True)
            cmd = [sys.executable,pro.__file__,str(path),'--out',str(path.parent/'run')]
            subprocess.run(cmd,check=True)
            self.assertEqual(json.loads((path.parent/'run/timeline.json').read_text()),[])
            self.assertEqual(len(pro.probe(path.parent/'run/final.mp4')['streams']),2)
            self.assertNotEqual(subprocess.run(cmd,capture_output=True).returncode,0)
