import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
import local_vision as lv
import semantic


class LocalTests(unittest.TestCase):
    def test_offline_cache(self):
        with tempfile.TemporaryDirectory() as root, patch('urllib.request.urlopen') as request:
            with self.assertRaises(ValueError):
                lv.models(Path(root))
            request.assert_not_called()

    def test_still_weak_and_cut(self):
        for score, motion in ((.99,0),(.4,.06),(.94,.6)):
            rows = lv.observations([(0,9,.99,0),(.5,9,score,motion)])
            self.assertFalse(any(r['action'] != 'none' for r in rows))

    def test_sustained_action(self):
        rows = lv.observations([(i/2,9,.99,.04) for i in range(12)])
        self.assertEqual([r['time'] for r in rows if r['action']=='fire_burning'],[0])

    def test_assets(self):
        root = Path(__file__).resolve().parents[1]/'assets/sfx_library'
        data = json.loads((root/'phase2/sounds.json').read_text())
        self.assertEqual(len(data),6)
        for row in data:
            self.assertEqual(row['license'],'CC0-1.0')
            self.assertEqual(hashlib.sha256((root/row['file']).read_bytes()).hexdigest(),row['sha256'])
        for action in ('food_frying','food_chop','food_bite','water_pour','fire_burning'):
            obs = dict(time=1,action=action,object='test',confidence=.95,evidence='fixture')
            cues = semantic.plan(dict(duration=5,events=[]),root,[obs])
            self.assertEqual(cues[0]['reason'],action)
