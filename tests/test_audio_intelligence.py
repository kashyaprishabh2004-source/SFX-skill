import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from audio_intelligence import parse_report

class AudioReportTest(unittest.TestCase):
    def test_metrics(self):
        report = parse_report("silence_end: 2.0 | silence_duration: 0.5\nSummary:\n I: -17.3 LUFS\n LRA: 3.3 LU\n Peak: -0.2 dBFS")
        self.assertEqual(report["integrated_lufs"], -17.3)
        self.assertEqual(report["loudness_range_lu"], 3.3)
        self.assertEqual(report["true_peak_dbtp"], -0.2)
        self.assertTrue(report["peak_warning"])
        self.assertEqual(report["silences"][0]["duration"], 0.5)
    def test_missing_metrics(self):
        self.assertIsNone(parse_report("")["true_peak_dbtp"])
