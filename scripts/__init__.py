"""SFX Skill command line entry point."""
import argparse
import importlib.metadata
import subprocess
import sys
from pathlib import Path

def main():
    parser = argparse.ArgumentParser(prog="sfx-skill", description="Video sound effect planning and mixing")
    parser.add_argument("--version", action="version", version=importlib.metadata.version("sfx-skill"))
    parser.add_argument("command", choices=["doctor", "edit", "mix", "auto", "setup-model"], help="Operation to perform")
    args = sys.argv[1:]
    if not args or args[0] in ("-h", "--help", "--version"):
        parser.parse_args(args or ["--help"])
        return
    command = parser.parse_args(args[:1]).command
    if command == "doctor":
        from .doctor import main as diagnose
        return diagnose(args[1:])
    script = {"edit": "edit.py", "mix": "mix.py", "auto": "auto.py", "setup-model": "local_vision.py"}[command]
    rest = args[1:]
    if command == "edit":
        # Keep the CLI and checkpoint owner in the same process.
        import runpy
        path = Path(__file__).with_name(script)
        original = sys.argv
        sys.argv = [str(path), *rest]
        sys.path.insert(0, str(path.parent))
        try:
            runpy.run_path(str(path),run_name="__main__")
        finally:
            sys.path.pop(0)
            sys.argv = original
        return 0
    if command == "setup-model":
        rest = rest or ["--setup"]
    elif command != "edit" and not any(x in ("--help", "-h") for x in rest):
        import os
        if not os.environ.get("SFX_LIBRARY") and not any(x == "--library" or x.startswith("--library=") for x in rest):
            parser.error("Specify --library PATH or set SFX_LIBRARY to your licensed audio library")
    return subprocess.call([sys.executable, str(Path(__file__).with_name(script)), *rest])


