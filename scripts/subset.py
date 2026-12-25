"""Copy the documented subset for local editing. No legal clearance implied."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import tempfile

ROOT = Path(__file__).resolve().parents[1]
PACKS = {"kenney-impact", "kenney-ui", "kenney-digital", "daedal", "wyzowl"}


def build(repo, dest):
    source = (repo / "assets/sfx_library").resolve()
    dest = dest.absolute()
    if dest.exists() or dest.is_symlink() or dest.resolve().is_relative_to(source):
        raise ValueError("Choose a new folder outside the source library")
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        stage = Path(tmp) / "subset"
        stage.mkdir()
        seen = set()
        for index, packs in (("manifest.json", PACKS), ("phase2/sounds.json", {"phase2"})):
            selected = []
            for entry in json.loads((source / index).read_text(encoding="utf8")):
                name = Path(entry["file"])
                if name.parts[0] not in packs:
                    continue
                if ".." in name.parts or name in seen or entry.get("license") != "CC0-1.0":
                    raise ValueError(f"Invalid entry: {name}")
                original = (source / name).resolve()
                if not original.is_relative_to(source / name.parts[0]):
                    raise ValueError(f"Outside collection: {name}")
                target = stage / name
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(original, target)
                if hashlib.sha256(target.read_bytes()).hexdigest() != entry["sha256"]:
                    raise ValueError(f"Hash mismatch: {name}")
                seen.add(name)
                selected.append(entry)
            if not selected:
                raise ValueError(f"No eligible files in {index}")
            (stage / index).write_text(json.dumps(selected, indent=2), encoding="utf8")
        shutil.copytree(source / "licenses", stage / "licenses")
        shutil.copyfile(repo / "THIRD_PARTY_LICENSES.md", stage / "THIRD_PARTY_LICENSES.md")
        stage.rename(dest)
    return len(seen)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    print(build(ROOT, parser.parse_args().destination), "files copied")
