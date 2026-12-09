"""Render a short song for real (FluidSynth + ffmpeg) and check the files with ffprobe.
Skipped when FluidSynth, ffmpeg or a SoundFont is missing (run `tonic doctor`)."""
import json
import os
import re
import shutil
import subprocess
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

from tonicmusic import Song  # noqa: E402
from tonicmusic import api, engine  # noqa: E402


def _ready() -> str:
    try:
        engine.find_fluidsynth()
        engine.discover_libraries(None)
    except engine.TonicError as e:
        return str(e)
    return "" if shutil.which("ffmpeg") and shutil.which("ffprobe") else "ffmpeg/ffprobe not found"


pytestmark = pytest.mark.skipif(bool(_ready()), reason=_ready() or "ready")


def _probe(path: str) -> dict:
    out = subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-of", "json", path],
                         capture_output=True, text=True, check=True).stdout
    return json.loads(out)["streams"][0]


def _lufs(path: str) -> float:
    err = subprocess.run(["ffmpeg", "-hide_banner", "-i", path, "-af", "ebur128", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    return float(re.findall(r"I:\s+(-?[\d.]+) LUFS", err)[-1])


def test_render_four_bars(tmp_path):
    api.Song._cli = {}
    song = Song("Four Bars", tempo=120, master="warm")
    piano = song.instrument("piano")
    bass = song.instrument("fingered_bass")
    drums = song.drums()
    with song.section("a"):
        for c in ["C major", "A minor", "F major", "G major"]:
            piano.chord(c, beats=4)
        bass.bassline(["C", "A", "F", "G"], pattern="root-fifth")
        drums.groove("pop", bars=4)
    main = song.render("four_bars", folder=str(tmp_path), format="wav+flac+mp3", sample_rate=44100, bit_depth=16)

    wav, flac, mp3 = (str(tmp_path / f"four_bars.{e}") for e in ("wav", "flac", "mp3"))
    assert main == wav
    w = _probe(wav)
    assert (w["codec_name"], int(w["sample_rate"]), int(w["channels"])) == ("pcm_s16le", 44100, 2)
    f = _probe(flac)
    assert (f["codec_name"], int(f["sample_rate"])) == ("flac", 44100)
    m = _probe(mp3)
    assert m["codec_name"] == "mp3" and int(m["bit_rate"]) >= 300_000
    assert 7.5 < float(w["duration"]) < 12                       # 4 bars at 120 = 8 s, plus the tail
    assert abs(_lufs(wav) - (-14)) < 1.5                         # 'warm' masters to -14 LUFS
