"""The package layout, user folders and `tonic setup` checksums (no network: file:// URLs)."""
import hashlib
import json
import os
import pathlib
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

import tonicmusic  # noqa: E402
from tonicmusic import assets, paths  # noqa: E402


def test_public_api():
    assert set(tonicmusic.__all__) == {"Song", "chord", "MusicError", "about", "find_instruments", "GROOVES"}
    assert tonicmusic.__version__.count(".") == 2


def test_manifest_is_complete():
    m = assets.manifest()
    for name, pack in m["packs"].items():
        assert pack["files"], name
        for e in pack["files"]:
            assert e["url"].startswith("https://"), e
            assert len(e["sha256"]) == 64 and e["size"] > 0, e
    for group, names in m["groups"].items():
        assert all(n in m["packs"] for n in names), group


def test_user_folders_follow_env(tmp_path, monkeypatch):
    monkeypatch.setenv("TONIC_HOME", str(tmp_path / "home"))
    monkeypatch.setenv("TONIC_CACHE", str(tmp_path / "cache"))
    assert paths.data_dir() == str(tmp_path / "home")
    assert paths.cache_dir() == str(tmp_path / "cache")


def _fake_pack(monkeypatch, tmp_path, content: bytes, claimed: bytes):
    src = tmp_path / "upstream" / "sound.sf2"
    src.parent.mkdir()
    src.write_bytes(content)
    m = {"version": 1, "groups": {"default": ["fake"]},
         "packs": {"fake": {"title": "Fake", "folder": "soundfonts/fake", "licence": "test",
                            "files": [{"url": pathlib.Path(src).as_uri(), "path": "sound.sf2",
                                       "sha256": hashlib.sha256(claimed).hexdigest(), "size": len(claimed)}]}}}
    monkeypatch.setattr(assets, "manifest", lambda: json.loads(json.dumps(m)))
    monkeypatch.setenv("TONIC_HOME", str(tmp_path / "home"))
    return tmp_path / "home" / "soundfonts" / "fake" / "sound.sf2"


def test_setup_downloads_and_verifies(tmp_path, monkeypatch):
    target = _fake_pack(monkeypatch, tmp_path, b"RIFF good bytes", b"RIFF good bytes")
    assert assets.setup(["default"], log=lambda *a: None) == 0
    assert target.read_bytes() == b"RIFF good bytes"
    assert assets.setup(["default"], log=lambda *a: None) == 0          # second run keeps the good file


def test_setup_refuses_a_changed_file(tmp_path, monkeypatch):
    target = _fake_pack(monkeypatch, tmp_path, b"RIFF evil bytes", b"RIFF good bytes")
    with pytest.raises(assets.SetupError, match="checksum mismatch"):
        assets.setup(["default"], log=lambda *a: None)
    assert not target.exists()
    assert not target.with_name("sound.sf2.part").exists()


def test_unknown_pack_is_explained():
    with pytest.raises(assets.SetupError, match="unknown sound pack"):
        assets.packs_for(["nope"])
