"""Every instrument example and every ```python block in the docs must compile (no audio is rendered).
Run:  python -m pytest tests   or   python tests/test_examples.py"""
import contextlib
import glob
import io
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

from tonicmusic import api as tonic_api  # noqa: E402
from tonicmusic import catalog  # noqa: E402


def compile_script(code: str, name: str):
    """Run a song script with render() in check mode; return (ok, message, stderr)."""
    tonic_api.Song._cli = {"check": True}
    tonic_api.Song._rendered = False
    tonic_api.Song._last = None
    out, err = io.StringIO(), io.StringIO()
    try:
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            exec(compile(code, name, "exec"), {"__name__": "__main__"})
            if not tonic_api.Song._rendered and tonic_api.Song._last is not None:
                tonic_api.Song._last.render()
        return True, "", err.getvalue()
    except Exception as e:  # noqa: BLE001
        return False, f"{type(e).__name__}: {e}", err.getvalue()
    finally:
        tonic_api.Song._cli = {}


def doc_blocks():
    for path in sorted(glob.glob(os.path.join(ROOT, "docs", "**", "*.md"), recursive=True)) + \
            [os.path.join(ROOT, "README.md")]:
        text = open(path, encoding="utf-8").read()
        for i, m in enumerate(re.finditer(r"```python\n(.*?)```", text, re.S)):
            code = m.group(1)
            if "from tonicmusic import" in code and "# no-test" not in code:
                yield f"{os.path.relpath(path, ROOT)}#{i + 1}", code


def test_catalog_examples():
    bad = []
    for e in catalog.CATALOG_LIST:
        ok, msg, err = compile_script(catalog.example(e), f"<{e.name}>")
        if not ok or "natural range" in err:
            bad.append((e.name, msg or err.strip()))
    assert not bad, bad


OPTIONAL_LIBS = {"vsco", "musescore", "world"}    # packs beyond `tonic setup`'s default


def needs_missing_library(msg: str) -> bool:
    """An example written for an optional library that is not installed here (e.g. vsco in CI)."""
    m = re.search(r"no library '(\w+)'", msg)
    return bool(m) and m.group(1) in OPTIONAL_LIBS


def test_doc_examples():
    bad, skipped = [], []
    for where, code in doc_blocks():
        ok, msg, err = compile_script(code, where)
        if not ok:
            (skipped if needs_missing_library(msg) else bad).append((where, msg))
    assert not bad, bad
    if skipped:
        print(f"skipped {len(skipped)} example(s) that need an optional library: {[w for w, _ in skipped]}")


if __name__ == "__main__":
    n = fails = 0
    for e in catalog.CATALOG_LIST:
        ok, msg, err = compile_script(catalog.example(e), f"<{e.name}>")
        n += 1
        if not ok or "natural range" in err:
            fails += 1
            print("FAIL", e.name, msg, err.strip()[:300])
    for where, code in doc_blocks():
        ok, msg, err = compile_script(code, where)
        n += 1
        if not ok:
            fails += 1
            print("FAIL", where, msg)
    print(f"{n - fails}/{n} examples compile")
    sys.exit(1 if fails else 0)
