import sys
import unittest
import tempfile
import shutil
import subprocess
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from footage_trim import plan,render,probe,detect

class TrimTest(unittest.TestCase):
    def test_padding(self):
        p=plan(10,[(2,4),(6,6.3)])
        self.assertEqual(p["remove"],[[2.2,3.8]])
        self.assertAlmostEqual(p["estimated_duration"],8.4)
    def test_no_silence(self):
        self.assertEqual(plan(3,[])["keep"],[[0,3]])
    def test_edges(self):
        self.assertEqual(plan(5,[(0,5)])["keep"],[[0,.5],[4.5,5]])
    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),"FFmpeg required")
    def test_render(self):
        with tempfile.TemporaryDirectory() as tmp:
            src=Path(tmp)/"input.mp4"
            out=Path(tmp)/"output.mp4"
            subprocess.run(["ffmpeg","-v","error","-f","lavfi","-i","color=s=160x120:r=25:d=3","-f","lavfi","-i","anullsrc=r=48000:cl=stereo","-t","3","-c:v","libx264","-c:a","aac",str(src)],check=True)
            before=src.read_bytes()
            d=probe(src)
            self.assertTrue(detect(src))
            render(src,out,[[0,1],[2,3]],d)
            self.assertAlmostEqual(probe(out),2,delta=.12)
            self.assertEqual(src.read_bytes(),before)
            with self.assertRaises(ValueError):
                render(src,out,[[0,1]],d)
