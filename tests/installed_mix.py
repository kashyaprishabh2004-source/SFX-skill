"""Exercise the installed CLI outside the source checkout, without client media."""
from array import array
import json
from pathlib import Path
import subprocess
import tempfile


def smoke():
    with tempfile.TemporaryDirectory(prefix="SFX test ") as folder:
        def run(*args):
            return subprocess.check_output(args, cwd=folder, timeout=60)

        run("ffmpeg", "-v", "error", "-f", "lavfi", "-i",
            "color=size=160x90:rate=25:duration=1", "-c:v", "mpeg4", "clip.mp4")
        run("ffmpeg", "-v", "error", "-f", "lavfi", "-i",
            "sine=frequency=880:duration=0.2:sample_rate=48000", "test.wav")
        Path(folder, "cue.json").write_text(json.dumps([
            {"file": "test.wav", "time": 0.4, "gain_db": -6}
        ]))
        run("sfx-skill", "mix", "clip.mp4", "cue.json", "--library", ".",
            "--output", "result.mp4", "--stem", "stem.wav")
        streams = json.loads(run("ffprobe", "-v", "error", "-show_streams",
                                 "-of", "json", "result.mp4"))["streams"]
        if sorted(s["codec_type"] for s in streams) != ["audio", "video"]:
            raise RuntimeError("Missing or unexpected output streams")
        for name in ("stem.wav", "result.mp4"):
            samples = array("h", run("ffmpeg", "-v", "error", "-i", name, "-vn",
                                     "-ac", "1", "-ar", "48000", "-f", "s16le", "-"))
            if not 47520 <= len(samples) <= 49440:
                raise RuntimeError(f"Unexpected duration in {name}")
            active = [i for i, x in enumerate(samples) if abs(x) > 200]
            if not active or abs(active[0]-19200) > 960 or abs(active[-1]-28800) > 960:
                raise RuntimeError(f"Missing or mistimed cue in {name}")
            print(name, active[0]/48000, (active[-1]+1)/48000)


if __name__ == "__main__":
    smoke()
