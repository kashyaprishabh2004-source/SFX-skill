import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts import doctor


class DoctorTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "sounds"
        self.root.mkdir()
        (self.root / "a.wav").write_bytes(b"audio")
        self.manifest = self.root / "manifest.json"
        self.manifest.write_text(json.dumps([dict(file="a.wav", sha256=hashlib.sha256(b"audio").hexdigest())]))

    def test_changed_file(self):
        self.assertEqual(doctor.check_library(self.root, True), 1)
        (self.root / "a.wav").write_bytes(b"changed")
        with self.assertRaises(ValueError):
            doctor.check_library(self.root, True)

    def test_invalid(self):
        for data in ("[]", "{}", "[null]", '[{"file":"missing"}]', '[{"file":"../outside"}]'):
            (self.root.parent / "outside").write_bytes(b"x")
            self.manifest.write_text(data)
            with self.assertRaises(ValueError):
                doctor.check_library(self.root)

    @patch.object(doctor.importlib, "import_module")
    @patch.object(doctor.subprocess, "run")
    def test_exit(self, run, imports):
        args = ["--library", str(self.root), "--verify"]
        self.assertEqual(doctor.main(args), 0)
        run.side_effect = FileNotFoundError()
        self.assertEqual(doctor.main(args), 1)
