import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
import semantic


def event(action, t=1, confidence=.9):
    return dict(time=t, object='test', action=action, confidence=confidence, evidence='visible motion')


class SemanticTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        manifest = []
        for name in ('fireworks','sizzle','campfire','tap-water','coins-pour','pop-small-in'):
            f = self.root/(name+'.wav')
            f.touch()
            manifest.append(dict(file=f.name, license='CC0', peak=.6, duration=.06 if name=='pop-small-in' else .4))
        (self.root/'manifest.json').write_text(json.dumps(manifest))
        self.report = dict(duration=10, events=[])

    def plan(self, *rows):
        return semantic.plan(self.report,self.root,list(rows))

    def test_matching(self):
        cues = self.plan(event('food_frying'),event('fire_burning',3),event('tap_running',5))
        self.assertEqual([c['file'] for c in cues], ['sizzle.wav','campfire.wav','tap-water.wav'])

    def test_missing(self):
        self.assertEqual(self.plan(event('water_pour')), [])
        self.assertEqual(self.report['observations'][0]['status'],'missing_sound')

    def test_skip(self):
        self.assertEqual(self.plan(event('none'),event('splash',-1),event('tap_running',1,.4),
                                   event('card_reveal',10),event('unknown')), [])

    def test_priority(self):
        with patch.object(semantic.intelligent,'select',return_value=[dict(time=.95)]):
            cues = self.plan(event('card_reveal'),event('card_reveal',1.1))
            self.assertEqual([c['file'] for c in cues],['pop-small-in.wav'])

    def test_frames(self):
        with patch.object(semantic.cv2,'VideoCapture') as cap:
            cap.return_value.read.return_value = (True,np.zeros((80,40,3),np.uint8))
            rows = semantic.recognize('test',2,lambda _: [event('tap_running'),event('none',8)])
            self.assertEqual(rows,[event('tap_running')])
            cap.return_value.release.assert_called_once()


if __name__ == '__main__':
    unittest.main()
