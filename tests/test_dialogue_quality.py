import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import pro
import studio
import retake_detection


class DialogueTests(unittest.TestCase):
    def test_two_layers_follow_same_beat(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "fx.wav").touch()
            (root / "manifest.json").write_text(json.dumps([dict(file="fx.wav", license="test")]))
            events = [dict(frame=30, kind="sweep", change=20)]
            with patch.object(studio, "rank", return_value=["fx.wav"]), \
                    patch.object(studio, "beats", return_value=[1.025]), \
                    patch.object(pro, "pcm", return_value=np.full(4800, 5000)):
                def render(voice):
                    return pro.build(events, 30, 2, root, np.full(70, voice),
                                     bed=np.full(32000, 3000), studio_mode=True)[1]
                quiet = render(0)
                self.assertEqual([c["beat_shift_ms"] for c in quiet], [25, 25])
                self.assertAlmostEqual(quiet[1]["anchor_time"] - quiet[0]["anchor_time"], 3/30)
                speech = render(1)
                self.assertEqual([c["reason"] for c in speech], ["sweep"])
                self.assertEqual(speech[0]["duck_db"], 8)

    def test_restarts(self):
        def detect(first, second):
            return retake_detection.detect([dict(start=0, end=2, text=first),
                                            dict(start=3, end=5, text=second)])
        restart = detect("Uh um book your table now", "Book your table now for Friday")
        self.assertEqual(restart[0]["type"], "possible_restart")
        self.assertTrue(restart[0]["review_required"])
        self.assertFalse(detect("Rent this home for only £2000 per month",
                                "Rent this home for only £2500 per month"))

    def test_reveal_requires_stability_and_preserves_onset(self):
        row = (20, 30, 60, np.zeros((8, 65)))
        frames = [np.zeros((80, 120), np.uint8)] * 10
        for duration in (1, 6, 8):
            masks = [[]] * 2 + [[row]] * duration + [[]] * (8-duration)
            with patch.object(pro, "line_mask", side_effect=masks):
                result = pro.inspect(iter(frames), 30)
            expected = [] if duration < 7 else [dict(frame=2, kind="reveal")]
            self.assertEqual(result, expected)
