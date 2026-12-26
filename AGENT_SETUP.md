# Project-local agent setup

Open a trusted SFX Skill checkout as your workspace. Install Python 3.12 and FFmpeg with ffprobe. From the checkout root in an activated virtual environment run:

    python -m pip install ".[edit]"
    python scripts/install_agents.py all

Codex and Claude Code instructions already ship in the checkout. The helper uses the Codex instructions as the template and adds missing files such as Cursor's. Replace all with codex, claude or cursor for a single host. This checkout tool copies project instructions only. It leaves global settings alone. A standalone wheel does not include the checkout, instructions or audio. Review the template before copying it. If instructions change, review and move the old copies before rerunning.

| Host | Project file | Verification |
| --- | --- | --- |
| Codex | .agents/skills/sfx-skill/SKILL.md | Local CLI discovery verified |
| Claude Code | .claude/skills/sfx-skill/SKILL.md | File layout tested |
| Cursor | .cursor/skills/sfx-skill/SKILL.md | File layout tested |

Restart the host or reopen the project. Look for sfx-skill in the skills menu. Try “Use sfx-skill to plan effects for input.mp4. Show the proposed cues before rendering.” For direct editing run `sfx-skill edit input.mp4 --style auto`. See [optional models](UNIFIED_EDIT.md) and [library review](THIRD_PARTY_LICENSES.md). Keep client media outside version control. Host policies and model access may affect discovery or command execution.
