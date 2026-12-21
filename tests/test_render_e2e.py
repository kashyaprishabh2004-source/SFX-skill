import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "FFmpeg required")
class RenderTest(unittest.TestCase):
    def test_render_with_and_without_original_audio(self):
        with tempfile.TemporaryDirectory() as directory:
            p = Path(directory)
            def run(*args):
                subprocess.run(args, check=True, capture_output=True)
            sound = p / "tone.wav"
            run("ffmpeg", "-v", "error", "-f", "lavfi", "-i", "sine=frequency=880:duration=0.25", str(sound))
            cues = p / "cues.json"
            cues.write_text(json.dumps([{"time": 0.75, "file": sound.name, "gain_db": -6, "duration": 0.25}]))
            for original in (False, True):
                with self.subTest(original_audio=original):
                    video = p / f"input-{original}.mp4"
                    output = p / f"output-{original}.mp4"
                    stem = p / f"stem-{original}.wav"
                    args = ["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=c=blue:s=160x120:r=25:d=2"]
                    if original:
                        args += ["-f", "lavfi", "-i", "sine=frequency=440:duration=2", "-c:a", "aac"]
                    run(*args, "-c:v", "mpeg4", str(video))
                    before = hashlib.sha256(video.read_bytes()).digest()
                    run(sys.executable, str(ROOT / "scripts/mix.py"), str(video), str(cues), "--library", str(p), "--output", str(output), "--stem", str(stem))
                    info = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(output)]))
                    self.assertEqual({s["codec_type"] for s in info["streams"]}, {"video", "audio"})
                    self.assertAlmostEqual(float(info["format"]["duration"]), 2, delta=0.1)
                    self.assertEqual(before, hashlib.sha256(video.read_bytes()).digest())
                    raw = subprocess.check_output(["ffmpeg", "-v", "error", "-i", str(stem), "-f", "s16le", "-ac", "1", "-ar", "48000", "-"])
                    import array
                    samples = array.array("h", raw)
                    self.assertLess(max(map(abs, samples[:24000])), 10)
                    self.assertGreater(max(map(abs, samples[36000:48000])), 100)
                    self.assertLess(max(map(abs, samples[60000:84000])), 10)
                    rejected = subprocess.run([sys.executable, str(ROOT / "scripts/mix.py"), str(video), str(cues), "--library", str(p), "--output", str(output), "--stem", str(stem)], capture_output=True)
                    self.assertNotEqual(rejected.returncode, 0)
