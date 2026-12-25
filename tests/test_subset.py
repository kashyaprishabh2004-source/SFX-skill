import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from scripts.subset import build


class SubsetTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.repo = Path(tmp.name)
        self.dest = self.repo / "out"
        self.src = self.repo / "assets/sfx_library"
        (self.src / "licenses").mkdir(parents=True)
        (self.repo / "THIRD_PARTY_LICENSES.md").write_text("audit")
        for pack, index in [("daedal", "manifest.json"), ("phase2", "phase2/sounds.json")]:
            (self.src / pack).mkdir()
            name = pack + "/a.wav"
            (self.src / name).write_bytes(b"test")
            rows = [dict(file=name, license="CC0-1.0", sha256=hashlib.sha256(b"test").hexdigest()),
                    dict(file="owlish/x.wav"), dict(file="game800/x.wav")]
            (self.src / index).write_text(json.dumps(rows))

    def test_filter(self):
        self.assertEqual(build(self.repo, self.dest), 2)
        for index in ["manifest.json", "phase2/sounds.json"]:
            self.assertEqual(len(json.loads((self.dest / index).read_text())), 1)
        with self.assertRaises(ValueError):
            build(self.repo, self.dest)

    def test_damage(self):
        (self.src / "phase2/a.wav").write_bytes(b"wrong")
        with self.assertRaises(ValueError):
            build(self.repo, self.dest)
        self.assertFalse(self.dest.exists())
