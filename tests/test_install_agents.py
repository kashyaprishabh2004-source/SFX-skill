import tempfile
import unittest
from pathlib import Path
from scripts.install_agents import ROOT, install


class AgentSetup(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        source = Path(".agents/skills/sfx-skill/SKILL.md")
        (self.root / source).parent.mkdir(parents=True)
        (self.root / source).write_bytes((ROOT / source).read_bytes())

    def test_repeatable(self):
        agents = ["codex", "claude", "cursor"]
        paths = install(self.root, agents)
        self.assertEqual(paths, install(self.root, agents))
        for path, folder in zip(paths, [".agents", ".claude", ".cursor"]):
            self.assertEqual(path, self.root / folder / "skills/sfx-skill/SKILL.md")
            self.assertIn("scripts/mix.py", path.read_text(encoding="utf8"))

    def test_preserve(self):
        path, = install(self.root, ["cursor"])
        path.write_text("custom")
        with self.assertRaises(FileExistsError):
            install(self.root, ["claude", "cursor"])
        self.assertFalse((self.root / ".claude").exists())
        self.assertEqual(path.read_text(), "custom")
