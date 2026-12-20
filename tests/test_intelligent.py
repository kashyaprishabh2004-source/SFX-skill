import json
import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
from intelligent import select

class SelectionTests(unittest.TestCase):
    def test_selection(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            entries=[]
            for name in ('a/zoom.wav','b/zoom.wav'):
                f=root/name
                f.parent.mkdir(exist_ok=True)
                f.touch()
                entries.append(dict(file=name,category='bounce-spin-zoom',duration=.55,peak=.5,license='CC0-1.0'))
            (root/'manifest.json').write_text(json.dumps(entries))
            report=dict(duration=5,events=[dict(time=t,type='zoom',strength=s) for t,s in [(0,.1),(1,.8),(1.1,.8),(2,.8)]])
            cues=select(report,root)
            self.assertEqual([c['time'] for c in cues],[1,2])
            self.assertNotEqual(cues[0]['file'],cues[1]['file'])
            self.assertTrue(all(-36<=c['gain_db']<=-12 for c in cues))
            self.assertEqual(cues,select(report,root))
    def test_empty(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/'manifest.json').write_text('[]')
            self.assertEqual(select(dict(duration=1,events=[dict(time=0,type='zoom',strength=1)]),root),[])
if __name__=='__main__':
    unittest.main()
