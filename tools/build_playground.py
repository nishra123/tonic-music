"""Put what the playground page loads next to it: the tonicmusic wheel and the GeneralUser GS SoundFont.

    python tools/build_playground.py --out site/playground      # after `mkdocs build` (the docs workflow)
    python tools/build_playground.py --out docs/playground      # to try it locally, then serve that folder

The SoundFont comes from `tonic setup` (checked against its pinned SHA-256); neither file is kept in git.
"""
from __future__ import annotations

import argparse
import glob
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SF2 = "GeneralUser-GS.sf2"


def sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    out = os.path.abspath(a.out)
    if not os.path.exists(os.path.join(out, "index.html")):
        sys.exit(f"{out} has no index.html: build the docs first, or point --out at docs/playground")

    for old in glob.glob(os.path.join(out, "tonic_music-*.whl")):
        os.remove(old)
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run([sys.executable, "-m", "pip", "wheel", ROOT, "--no-deps", "-q", "-w", tmp], check=True)
        wheel = os.path.basename(glob.glob(os.path.join(tmp, "tonic_music-*.whl"))[0])
        shutil.copy(os.path.join(tmp, wheel), os.path.join(out, wheel))

    sys.path.insert(0, os.path.join(ROOT, "src"))
    from tonicmusic import assets, paths
    entry = next(f for f in assets.manifest()["packs"]["generaluser"]["files"] if f["path"] == SF2)
    def find():
        for d in paths.soundfont_dirs():
            for p in (os.path.join(d, "generaluser", SF2), os.path.join(d, SF2)):
                if os.path.exists(p) and os.path.getsize(p) == entry["size"]:
                    return p
        return None
    src = find()
    if src is None:
        assets.setup(["default"])
        src = find()
    if src is None or sha256(src) != entry["sha256"]:
        sys.exit("GeneralUser GS is missing or damaged: run  tonic setup")
    dst = os.path.join(out, SF2)
    if not (os.path.exists(dst) and os.path.getsize(dst) == entry["size"]):
        shutil.copy(src, dst)

    with open(os.path.join(out, "assets.json"), "w", encoding="utf-8") as f:
        json.dump({"wheel": wheel, "sf2": SF2, "sf2_sha256": entry["sha256"]}, f, indent=1)
    print(f"playground assets in {out}: {wheel}, {SF2}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
