"""`tonic setup` (download the sound libraries) and `tonic doctor` (check that everything is in place).

The sounds are not inside the Python package: they are 30-750 MB, and PyPI rejects files over 100 MB.
data/sounds.json pins each library to an exact upstream version (a commit or a fixed file) with a SHA-256 for
every file, so a download is either exactly what was tested or it is refused.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
import threading
import time
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor
from importlib import resources

from . import paths

USER_AGENT = "tonic-music-setup"


class SetupError(Exception):
    pass


def manifest() -> dict:
    return json.loads(resources.files(__package__).joinpath("data/sounds.json").read_text(encoding="utf-8"))


def packs_for(groups) -> list[str]:
    m = manifest()
    out = []
    for g in groups:
        names = m["groups"].get(g) or ([g] if g in m["packs"] else None)
        if names is None:
            raise SetupError(f"unknown sound pack {g!r} (have: {', '.join(list(m['groups']) + list(m['packs']))})")
        out += [n for n in names if n not in out]
    return out


def _sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def _good(path: str, entry: dict) -> bool:
    return os.path.isfile(path) and os.path.getsize(path) == entry["size"] and _sha256(path) == entry["sha256"]


def _targets(dest: str, entry: dict) -> list[str]:
    """The files an entry leaves on disk: the file itself, or what is extracted from it."""
    if "extract" in entry:
        return [os.path.join(dest, v) for v in entry["extract"].values()]
    return [os.path.join(dest, *entry["path"].split("/"))]


def _installed(dest: str, entry: dict) -> bool:
    if "extract" in entry:
        return all(os.path.isfile(t) for t in _targets(dest, entry))
    return _good(_targets(dest, entry)[0], entry)


class _Progress:
    def __init__(self, title: str, total: int, log):
        self.title, self.total, self.done, self.log = title, max(total, 1), 0, log
        self.lock, self.last = threading.Lock(), 0.0
        self.tty = sys.stderr.isatty()

    def add(self, n: int):
        with self.lock:
            self.done += n
            now = time.monotonic()
            if self.tty and (now - self.last > 0.2 or self.done >= self.total):
                self.last = now
                pct = 100 * self.done / self.total
                sys.stderr.write(f"\r  {self.title}: {pct:5.1f}%  {self.done / 1e6:7.1f} / {self.total / 1e6:.1f} MB")
                sys.stderr.flush()

    def end(self):
        if self.tty:
            sys.stderr.write("\n")


def _download(url: str, part: str, entry: dict, progress: _Progress):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    h = hashlib.sha256()
    got = 0
    try:
        with urllib.request.urlopen(req, timeout=60) as r, open(part, "wb") as f:
            for block in iter(lambda: r.read(1 << 18), b""):
                f.write(block)
                h.update(block)
                got += len(block)
                progress.add(len(block))
    except OSError as e:
        progress.add(-got)
        raise SetupError(f"download failed: {url}\n    {e}") from None
    if got != entry["size"] or h.hexdigest() != entry["sha256"]:
        os.remove(part)
        progress.add(-got)
        raise SetupError(f"checksum mismatch for {url} (the file upstream changed or the download was damaged); "
                         "nothing was installed from it")


def _fetch(entry: dict, dest: str, local_dirs: list[str], progress: _Progress) -> str:
    """Put one manifest entry in place. Returns 'ok' (already there), 'copied' or 'downloaded'."""
    if _installed(dest, entry):
        progress.add(entry["size"])
        return "ok"
    final = os.path.join(dest, *entry["path"].split("/"))
    os.makedirs(os.path.dirname(final), exist_ok=True)
    part = final + ".part"
    how = "downloaded"
    for d in local_dirs:                                   # --from: a folder that already has the file
        cand = os.path.join(d, *entry["path"].split("/"))
        if _good(cand, entry):
            shutil.copyfile(cand, part)
            progress.add(entry["size"])
            how = "copied"
            break
    else:
        _download(entry["url"], part, entry, progress)
    if "extract" in entry:
        with zipfile.ZipFile(part) as z:
            for member, name in entry["extract"].items():
                with z.open(member) as src, open(os.path.join(dest, name), "wb") as out:
                    shutil.copyfileobj(src, out)
        os.remove(part)
    else:
        os.replace(part, final)
    return how


def setup(groups=("default",), *, from_dir: str | None = None, log=print, workers: int = 4) -> int:
    """Install sound packs into the user data folder. Safe to run again: good files are kept."""
    m = manifest()
    names = packs_for(groups)
    root = paths.data_dir()
    log(f"  sounds go to {root}")
    for name in names:
        pack = m["packs"][name]
        if pack.get("os") and pack["os"] != os.name:
            log(f"  skip    {name}: {pack['title']} - this download is for Windows only; "
                "on macOS/Linux install sfizz from https://sfz.tools/sfizz/ or your package manager")
            continue
        dest = os.path.join(root, *pack["folder"].split("/"))
        locals_ = []
        if from_dir:
            base = os.path.abspath(from_dir)
            locals_ = [os.path.join(base, os.path.basename(pack["folder"])), base]
        total = sum(e["size"] for e in pack["files"])
        log(f"  {name:<12} {pack['title']}  ({total / 1e6:.0f} MB, licence: {pack['licence']})")
        progress = _Progress(name, total, log)
        with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
            results = list(pool.map(lambda e: _fetch(e, dest, locals_, progress), pack["files"]))
        progress.end()
        counts = {k: results.count(k) for k in ("ok", "copied", "downloaded") if k in results}
        log("               " + ", ".join(f"{v} {k if k != 'ok' else 'already there'}" for k, v in counts.items()))
    log("  done. Check everything with:  tonic doctor")
    return 0


def verify(pack_name: str) -> tuple[str | None, list[str]]:
    """Find where a pack is installed (data folder or an older location) and list its missing/bad files."""
    pack = manifest()["packs"][pack_name]
    where = verify_quick(pack_name)
    if where is None:
        return None, []
    bad = [e["path"] for e in pack["files"] if not e["path"].upper().startswith("LICENSE") and not _installed(where, e)]
    return where, bad


# --------------------------------------------------------------------------- doctor

INSTALL = {
    "windows": {"ffmpeg": "winget install --id Gyan.FFmpeg",
                "fluidsynth": "download the win64 zip from https://github.com/FluidSynth/fluidsynth/releases, "
                              "unzip it, and add its bin folder to PATH (or set TONIC_FLUIDSYNTH to fluidsynth.exe)"},
    "macos": {"ffmpeg": "brew install ffmpeg", "fluidsynth": "brew install fluid-synth"},
    "linux": {"ffmpeg": "sudo apt install ffmpeg      (Fedora: sudo dnf install ffmpeg-free)",
              "fluidsynth": "sudo apt install fluidsynth  (Fedora: sudo dnf install fluidsynth)"},
}


def _version(cmd: list[str]) -> str:
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=20, encoding="utf-8", errors="replace")
        first = (r.stdout or r.stderr).strip().splitlines()
        return first[0][:70] if first else ""
    except (OSError, subprocess.SubprocessError):
        return ""


def doctor(check_files: bool = False, log=print) -> int:
    from . import __version__
    from . import engine as E

    osn = paths.os_name()
    problems = 0

    def row(ok, what, detail, fix=""):
        nonlocal problems
        mark = {True: "ok  ", False: "MISSING", None: "--  "}[ok]
        log(f"  {mark:<8}{what:<14}{detail}")
        if fix:
            log(f"  {'':<8}{'':<14}-> {fix}")
        if ok is False:
            problems += 1

    log(f"  tonic-music {__version__}  ({os.path.dirname(paths.PACKAGE_DIR)})")
    row(sys.version_info >= (3, 10), "python", sys.version.split()[0], "" if sys.version_info >= (3, 10) else
        "Tonic needs Python 3.10 or newer")
    try:
        import mido  # noqa: F401
        from importlib.metadata import version
        row(True, "mido", version("mido"))
    except ImportError:
        row(False, "mido", "not installed", "pip install mido")

    try:
        fs = E.find_fluidsynth()
        row(True, "fluidsynth", f"{fs}  {_version([fs, '--version'])}")
    except E.TonicError:
        row(False, "fluidsynth", "not found (renders every SoundFont instrument)", INSTALL[osn]["fluidsynth"])
    ff = shutil.which("ffmpeg")
    row(bool(ff), "ffmpeg", f"{ff}  {_version([ff, '-version'])[:40]}" if ff else
        "not found (mixing, mastering, WAV/FLAC/MP3 export)", "" if ff else INSTALL[osn]["ffmpeg"])
    try:
        sz = E.find_sfizz()
        row(True, "sfizz", sz)
    except E.TonicError:
        row(None, "sfizz", "not found (optional: only .sfz libraries such as vsco need it)",
            "tonic setup --orchestra" if os.name == "nt" else "build it from https://sfz.tools/sfizz/")

    log("")
    log(f"  data    {paths.data_dir()}")
    log(f"  cache   {paths.cache_dir()}")
    log(f"  sounds  {'  |  '.join(paths.soundfont_dirs()) or '(no sound folder yet)'}")
    log("")
    try:
        libs, default = E.discover_libraries(None)
        for n, l in libs.items():
            row(True, n, f"{l.kind}  {len(l.presets):>4} instruments{'   (default)' if n == default else ''}")
    except E.TonicError:
        row(False, "sounds", "no SoundFont installed", "tonic setup")

    m = manifest()
    log("")
    for name, pack in m["packs"].items():
        if pack.get("os") and pack["os"] != os.name:
            continue
        where, bad = verify(name) if check_files else (verify_quick(name), [])
        if where is None:
            hint = "tonic setup" if name in m["groups"]["default"] else \
                f"tonic setup --{next(g for g, v in m['groups'].items() if name in v and g != 'all')}"
            row(None, name, "not installed", hint)
        elif bad:
            row(False, name, f"{len(bad)} file(s) missing or damaged in {where}", f"tonic setup --pack {name}")
        else:
            row(True, name, where + ("  (all files verified)" if check_files else ""))
    log("")
    log("  everything needed is in place" if not problems else
        f"  {problems} problem(s): run the commands after -> above, then  tonic doctor  again")
    return 0 if not problems else 1


def verify_quick(pack_name: str) -> str | None:
    """Where a pack is installed, judged by its first file existing (no checksums)."""
    pack = manifest()["packs"][pack_name]
    sub = os.path.basename(pack["folder"])
    dirs = paths.tool_dirs() if pack["folder"].startswith("tools/") else paths.soundfont_dirs()
    cands = [os.path.join(d, sub) for d in dirs] + ([] if pack["folder"].startswith("tools/") else dirs)
    for c in cands:
        if any(os.path.isfile(t) for t in _targets(c, pack["files"][0])):
            return c
    return None
