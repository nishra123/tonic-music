"""Where Tonic keeps its sounds, tools and cache.

The package itself is never written to (it may live in a read-only site-packages). Everything Tonic
downloads or builds goes in per-user folders:

    data   TONIC_HOME, or the OS user data folder   sounds (soundfonts/<library>/) and tools/
    cache  TONIC_CACHE, or the OS user cache folder synthesized tabla sets

Older locations are still read, so setups made before 0.6 keep working: a source checkout's own
soundfonts/ and tools/ folders, and ~/.local/share/soundfonts/.
"""
from __future__ import annotations

import os
import platform
import shutil
import subprocess
import sys

try:
    import platformdirs
except ImportError:  # pragma: no cover - platformdirs is a dependency; this only helps a bare checkout
    platformdirs = None

APP = "tonic"
PACKAGE_DIR = os.path.dirname(os.path.abspath(__file__))
_CHECKOUT = os.path.dirname(os.path.dirname(PACKAGE_DIR))       # <repo>/src/tonicmusic -> <repo>


def _fallback(kind: str) -> str:
    if os.name == "nt":
        return os.path.join(os.environ.get("LOCALAPPDATA", os.path.expanduser("~")), APP,
                            "Cache" if kind == "cache" else "")
    if sys.platform == "darwin":
        sub = "Caches" if kind == "cache" else "Application Support"
        return os.path.join(os.path.expanduser("~/Library"), sub, APP)
    base = os.environ.get("XDG_CACHE_HOME" if kind == "cache" else "XDG_DATA_HOME") or \
        os.path.expanduser("~/.cache" if kind == "cache" else "~/.local/share")
    return os.path.join(base, APP)


def data_dir() -> str:
    """Sounds and tools: TONIC_HOME, else the OS user data folder."""
    if os.environ.get("TONIC_HOME"):
        return os.path.abspath(os.path.expanduser(os.environ["TONIC_HOME"]))
    if platformdirs:
        return platformdirs.user_data_dir(APP, appauthor=False)
    return _fallback("data").rstrip("\\/")


def cache_dir() -> str:
    """Rebuildable files (synthesized tabla): TONIC_CACHE, else the OS user cache folder."""
    if os.environ.get("TONIC_CACHE"):
        return os.path.abspath(os.path.expanduser(os.environ["TONIC_CACHE"]))
    if platformdirs:
        return platformdirs.user_cache_dir(APP, appauthor=False)
    return _fallback("cache")


def soundfont_dirs() -> list[str]:
    """Folders holding sound libraries (each library is a subfolder, or a loose .sf2), first wins."""
    dirs = [os.path.join(data_dir(), "soundfonts"),
            os.path.join(_CHECKOUT, "soundfonts"),                 # source checkout, before 0.6
            os.path.expanduser("~/.local/share/soundfonts")]       # shared SoundFont folder (Linux habit)
    seen, out = set(), []
    for d in dirs:
        k = os.path.normcase(os.path.abspath(d))
        if k not in seen and os.path.isdir(d):
            seen.add(k)
            out.append(os.path.normpath(d))
    return out


def tool_dirs() -> list[str]:
    """Folders where `tonic setup` puts helper programs (sfizz), plus a checkout's own tools/."""
    return [os.path.normpath(d) for d in (os.path.join(data_dir(), "tools"), os.path.join(_CHECKOUT, "tools"))
            if os.path.isdir(d)]


def exe(name: str) -> str:
    return name + ".exe" if os.name == "nt" else name


def open_file(path: str) -> None:
    """Open a file with the system's default app (Windows, macOS, Linux)."""
    if os.name == "nt":
        os.startfile(path)  # type: ignore[attr-defined]
    elif sys.platform == "darwin":
        subprocess.Popen(["open", path])
    elif shutil.which("xdg-open"):
        subprocess.Popen(["xdg-open", path], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def os_name() -> str:
    """'windows' | 'macos' | 'linux' (anything else is treated like Linux)."""
    return {"Windows": "windows", "Darwin": "macos"}.get(platform.system(), "linux")
