import sys
import unittest
import shutil
import subprocess
import array
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from mix import final_audio_graph

class DuckingTest(unittest.TestCase):
    def test_graph(self):
        self.assertIsNone(final_audio_graph(False, True))
        self.assertIn("sidechaincompress", final_audio_graph(True, True))
        self.assertIn("loudnorm=I=-16", final_audio_graph(False, True, -16))

    @unittest.skipUnless(shutil.which("ffmpeg"), "FFmpeg required")
    def test_signal_reduction(self):
        def render(duck):
            raw = subprocess.check_output(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "aevalsrc=0.5*sin(2*PI*440*t):s=48000:d=2", "-f", "lavfi", "-i", "aevalsrc=0.2*sin(2*PI*880*t):s=48000:d=2", "-filter_complex", final_audio_graph(True, duck), "-map", "[a]", "-ac", "1", "-f", "f32le", "-"])
            samples = array.array("f", raw)
            import math
            return abs(sum(v*math.sin(2*math.pi*880*i/48000) for i,v in enumerate(samples) if 24000<=i<72000))
        self.assertLess(render(True), render(False)*0.8)

    @unittest.skipUnless(shutil.which("ffmpeg"), "FFmpeg required")
    def test_normalization_graph_executes(self):
        subprocess.run(["ffmpeg","-v","error","-f","lavfi","-i","sine=duration=2","-f","lavfi","-i","sine=frequency=880:duration=2","-filter_complex",final_audio_graph(True,True,-16),"-map","[a]","-f","null","-"],check=True)
