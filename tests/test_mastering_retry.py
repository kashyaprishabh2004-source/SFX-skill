import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import edit
import visual_v4


class RetryTests(unittest.TestCase):
    def test_selection(self):
        initial = dict(lufs=-16.4,true_peak_dbtp=-4.4,warnings=['review loudness'])
        for safe in (True,False):
            measured = dict(lufs=-14.,true_peak_dbtp=-2 if safe else -.2,
                            warnings=[] if safe else ['review true peak'])
            with tempfile.TemporaryDirectory() as d:
                root = Path(d)
                output = root/'final.mp4'
                output.write_bytes(b'first')
                (root/'adjusted.mp4').write_bytes(b'second')
                with patch('studio.check',side_effect=[initial,measured]), patch('pro.encode_mix') as encode:
                    result = edit.verify_mix(root/'in.mp4',root,True,4)
                    encode.assert_called_once_with(root/'in.mp4',root/'effects.wav',
                                                  root/'adjusted.mp4',True,4,True,2.4)
                self.assertEqual(output.read_bytes(), b'second' if safe else b'first')
                self.assertEqual(result['mastering_retry']['accepted'],safe)

    def test_skip(self):
        for report in [dict(lufs=None,true_peak_dbtp=None,warnings=['review loudness']),
                       dict(lufs=-14,true_peak_dbtp=-2,warnings=[]),
                       dict(lufs=-20,true_peak_dbtp=-10,warnings=['duration mismatch'])]:
            with patch('studio.check',return_value=report),patch('pro.encode_mix') as encode:
                self.assertEqual(edit.verify_mix(None,Path('.'),False,4),report)
                encode.assert_not_called()

    def test_geometry_outlier(self):
        data = dict(camera=[],tracks=[[[0,.4,.5,.12,2],[1,.5,.5,.4,5],[2,.4,.5,.12,2]]])
        _,rows = visual_v4.align(data,[],[dict(action='glass_clink',time=0)],30)
        self.assertEqual(rows[0]['track_frame'],1)
        self.assertEqual(rows[0]['screen_x'],.4)
        self.assertEqual(rows[0]['relative_distance'],2)

    def test_retry_failure_keeps_original(self):
        first = dict(lufs=-17,true_peak_dbtp=-6,warnings=['review loudness'])
        with patch('studio.check',return_value=first),patch('pro.encode_mix',side_effect=OSError):
            report = edit.verify_mix(None,Path('.'),True,5)
        self.assertFalse(report['mastering_retry']['accepted'])
        self.assertEqual(report['warnings'],first['warnings'])
