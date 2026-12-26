"""Install project-local discovery files in an SFX Skill checkout."""
import argparse
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOCATIONS = {"codex": ".agents", "claude": ".claude", "cursor": ".cursor"}


def install(root, agents):
    root = root.resolve()
    source = (root / "SKILL.md").read_text(encoding="utf8")
    if not source.startswith("---\nname: sfx-skill\ndescription: ") or "\n---\n" not in source:
        raise ValueError("Check SKILL.md front matter")
    header, body = source.split("\n---\n", 1)
    content = (header + "\n---\n" +
               "Use the SFX Skill checkout root three directories above this file "
               "for all relative commands, documents and library paths. Resolve the "
               "user's input and output paths before changing directories. Keep media "
               "local unless the user explicitly authorizes an upload.\n\n" + body)
    paths = []
    for agent in dict.fromkeys(agents):
        path = root / LOCATIONS[agent] / "skills" / "sfx-skill" / "SKILL.md"
        if path.resolve() != path or path.is_symlink():
            raise ValueError(f"Refusing redirected path {path}")
        if path.exists() and path.read_text(encoding="utf8") != content:
            raise FileExistsError(f"Review and move existing instructions first: {path}")
        paths.append(path)
    for path in paths:
        path.parent.mkdir(parents=True, exist_ok=True)
        if not path.exists():
            with path.open("x", encoding="utf8") as f:
                f.write(content)
    return paths


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("agents", choices=[*LOCATIONS, "all"], nargs="+")
    args = parser.parse_args()
    for installed in install(ROOT, LOCATIONS if "all" in args.agents else args.agents):
        print(installed)
