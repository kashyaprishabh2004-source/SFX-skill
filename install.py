"""Install SFX Skill in a project-local environment."""
from pathlib import Path
import os
import subprocess
import sys
import venv


def main():
    if sys.version_info < (3, 10):
        sys.exit("Use Python 3.10 or newer.")
    root = Path(__file__).resolve().parent
    env = root / ".venv"
    if env.exists() and not (env / "pyvenv.cfg").is_file():
        sys.exit("Existing .venv is not a virtual environment. Check the folder first.")
    venv.create(env, with_pip=True)
    bin_dir = env / ("Scripts" if os.name == "nt" else "bin")
    python = bin_dir / ("python.exe" if os.name == "nt" else "python")
    cli = bin_dir / ("sfx-skill.exe" if os.name == "nt" else "sfx-skill")
    subprocess.run([python, "-m", "pip", "install", ".[edit]"], cwd=root, check=True)
    result = subprocess.run([cli, "doctor", "--verify"], cwd=root)
    if not result.returncode:
        print(f'Ready. Run "{cli}" edit input.mp4 --style auto')
    return result.returncode


if __name__ == "__main__":
    sys.exit(main())
