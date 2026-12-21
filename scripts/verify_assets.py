"""Offline integrity and declared-license checks; not legal clearance."""
import argparse
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "assets/sfx_library"
EXT = {".wav", ".ogg", ".mp3", ".flac", ".aiff"}
DEMOS = {"whoosh.wav", "impact.wav", "pop.wav", "riser.wav"}

def verify(root):
    errors, pending, seen = [], [], set()
    for index in ("manifest.json", "phase2/sounds.json"):
        for row in json.loads((root / index).read_text(encoding="utf-8")):
            name = row["file"]
            path = root / name
            if name in seen or not path.resolve().is_relative_to(root.resolve()):
                errors.append(f"duplicate or unsafe path: {name}")
                continue
            seen.add(name)
            if row.get("license") != "CC0-1.0":
                errors.append(f"unexpected license declaration: {name}")
            if not re.fullmatch(r"[0-9a-f]{64}", row.get("sha256", "")):
                errors.append(f"invalid hash: {name}")
            elif not path.is_file():
                errors.append(f"missing: {name}")
            elif hashlib.sha256(path.read_bytes()).hexdigest() != row["sha256"]:
                errors.append(f"hash mismatch: {name}")
            if name.startswith(("game800/", "owlish/")):
                pending.append(name)
            if name.startswith("game800/") and not row.get("source_id"):
                errors.append(f"missing source ID: {name}")
            if not (row.get("source") or row.get("source_url")):
                errors.append(f"missing source: {name}")
    actual = {p.relative_to(root).as_posix() for p in root.rglob("*")
              if p.is_file() and p.suffix.lower() in EXT}
    errors.extend(f"unindexed audio: {n}" for n in sorted(actual - seen - DEMOS))
    return {"indexed": len(seen), "errors": errors, "pending_source_review": pending,
            "demo_hashes_excluded": sorted(actual & DEMOS)}

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--strict", action="store_true", help="also fail on pending source review")
    args = parser.parse_args()
    report = verify(ROOT)
    print(json.dumps(report, indent=2))
    raise SystemExit(bool(report["errors"] or (args.strict and report["pending_source_review"])))
