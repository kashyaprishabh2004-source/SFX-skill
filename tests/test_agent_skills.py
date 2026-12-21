import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

class AgentSkillsTest(unittest.TestCase):
    def test_skill_parity(self):
        codex = (ROOT / '.agents/skills/sfx-skill/SKILL.md').read_text(encoding='utf-8')
        claude = (ROOT / '.claude/skills/sfx-skill/SKILL.md').read_text(encoding='utf-8')
        self.assertEqual(codex, claude)
        self.assertTrue(codex.startswith('---\nname: sfx-skill\ndescription: '))
        for term in ('--plan-only', 'scripts/mix.py', 'explicit permission', 'Never overwrite input'):
            self.assertIn(term, codex)
        for path in ('scripts/auto.py', 'scripts/mix.py', 'SKILL.md', 'THIRD_PARTY_LICENSES.md'):
            self.assertTrue((ROOT / path).is_file())
