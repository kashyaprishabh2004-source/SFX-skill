"""Offline checks for a local edit installation."""
import argparse
import hashlib
import importlib
import json
import os
from pathlib import Path
import subprocess
import sys


def check_library(root, verify=False):
    root = root.resolve()
    rows = json.loads((root / "manifest.json").read_text(encoding="utf8"))
    if not isinstance(rows, list) or not rows:
        raise ValueError("Expected a nonempty manifest array")
    for i, row in enumerate(rows, 1):
        if not isinstance(row, dict) or not isinstance(row.get("file"), str):
            raise ValueError(f"Invalid file entry {i}")
        path = (root / row["file"]).resolve()
        if not path.is_relative_to(root) or not path.is_file() or not path.stat().st_size:
            raise ValueError(f"Missing, empty or outside library: {row['file']}")
        if verify:
            digest = hashlib.sha256()
            with path.open("rb") as stream:
                for block in iter(lambda: stream.read(1048576), b""):
                    digest.update(block)
            if digest.hexdigest() != row.get("sha256"):
                raise ValueError(f"Missing or mismatched SHA-256: {row['file']}")
    return len(rows)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--library", type=Path, default=os.getenv("SFX_LIBRARY", "assets/sfx_library"))
    parser.add_argument("--verify", action="store_true", help="Check every base manifest SHA-256")
    args = parser.parse_args(argv)
    failures = []
    print("Python", sys.version.split()[0])
    for tool in ("ffmpeg", "ffprobe"):
        try:
            subprocess.run([tool, "-version"], check=True, capture_output=True, timeout=10)
            print("OK", tool)
        except (OSError, subprocess.SubprocessError):
            failures.append(f"Install {tool} and add it to PATH")
    for module in ("numpy", "cv2", "webrtcvad", "onnxruntime", "tokenizers", "faster_whisper"):
        try:
            importlib.import_module(module)
            print("OK", module)
        except Exception as exc:
            failures.append(f"{module}: {exc}. Install the edit extra from the checkout.")
    try:
        count = check_library(args.library, args.verify)
        print("OK", count, "base files", "with matching hashes" if args.verify else "present")
    except (OSError, ValueError, RuntimeError) as exc:
        failures.append(f"Check --library or SFX_LIBRARY: {exc}")
    for message in failures:
        print("ERROR", message, file=sys.stderr)
    return int(bool(failures))


if __name__ == "__main__":
    sys.exit(main())
