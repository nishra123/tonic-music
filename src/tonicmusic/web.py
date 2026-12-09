"""Tonic in the browser (the playground): run a song script and hand the pieces to JavaScript.

The playground runs this module in Pyodide. Python does what it does on the desktop up to the MIDI file;
JavaScript then synthesizes (SpessaSynth, the same GeneralUser GS SoundFont), plays the synthesized tabla's
samples, mixes and masters. Nothing here starts a program or touches the network.

    result = build(code)        # a dict; result["ok"] False -> result["error"], result["line"]
"""
from __future__ import annotations

import io
import os
import re
import traceback

import mido

from . import api
from . import engine as E

SCRIPT = "song.py"


def _error(e: BaseException, log: str) -> dict:
    line = None
    for f in reversed(traceback.extract_tb(e.__traceback__)):
        if f.filename == SCRIPT:
            line = f.lineno
            break
    if isinstance(e, SyntaxError) and e.filename == SCRIPT:
        line = e.lineno
    msg = str(e) if isinstance(e, (api.MusicError, E.TonicError)) else f"{type(e).__name__}: {e}"
    if isinstance(e, NameError) and getattr(e, "name", None) == "song":
        msg += ' (the song starts with  song = Song("Title", tempo=100)  near the top)'
    elif isinstance(e, AttributeError) and getattr(e, "obj", None).__class__.__name__ in ("Part", "Song"):
        can = sorted(n for n in dir(type(e.obj)) if not n.startswith("_") and callable(getattr(type(e.obj), n)))
        msg += f" ({type(e.obj).__name__.lower()} can: {', '.join(can)})"
    elif isinstance(e, NameError) and getattr(e, "name", None):
        msg += f' (make it first, near the top: {e.name} = song.instrument("...") with an instrument name)'

    return {"ok": False, "error": re.sub(r"^line \d+: ", "", msg), "line": line, "log": log}


def _midi_bytes(mid: mido.MidiFile) -> bytes:
    buf = io.BytesIO()
    mid.save(file=buf)
    return buf.getvalue()


def _sfz_regions(path: str) -> dict:
    """The small SFZ subset tabla_synth writes: key -> {group, off_by, layers[(lovel, hivel, [samples])]}."""
    keys: dict = {}
    cur = None
    for raw in open(path, encoding="utf-8"):
        line = raw.split("//")[0].strip()
        if not line:
            continue
        kv = dict(re.findall(r"(\w+)=(\S+)", line))
        if line.startswith("<group>"):
            cur = {"group": int(kv.get("group", 0)), "off_by": int(kv.get("off_by", 0)), "layers": {}}
            keys[int(kv["key"])] = cur
        elif line.startswith("<region>") and cur is not None:
            lay = cur["layers"].setdefault((int(kv.get("lovel", 0)), int(kv.get("hivel", 127))), [])
            lay.append(kv["sample"])
    return keys


def _sample_events(mid: mido.MidiFile, sfz: str) -> list:
    """Note-ons of a one-shot SFZ part as (seconds, sample file, gain, group, off_by), round robin applied."""
    regions = _sfz_regions(sfz)
    rr: dict = {}
    out, t = [], 0.0
    for msg in mid:                                    # iterating a MidiFile gives delta times in seconds
        t += msg.time
        if msg.type != "note_on" or msg.velocity == 0 or msg.note not in regions:
            continue
        g = regions[msg.note]
        for (lo, hi), samples in g["layers"].items():
            if lo <= msg.velocity <= hi:
                i = rr.get((msg.note, lo), 0)
                rr[(msg.note, lo)] = i + 1
                gain = E.SFZ_GAIN * (msg.velocity / 127) ** 2          # sfz default amp_veltrack=100
                out.append([round(t, 5), samples[i % len(samples)], gain, g["group"], g["off_by"]])
                break
    return out


def build(code: str, section: str | None = None) -> dict:
    """Run a song script and return what the browser needs to render it."""
    log = io.StringIO()
    api.Song._cli = {"check": True}
    api.Song._rendered = False
    api.Song._last = None
    try:
        import contextlib
        with contextlib.redirect_stdout(log), contextlib.redirect_stderr(log):
            exec(compile(code, SCRIPT, "exec"), {"__name__": "__main__", "__file__": SCRIPT})
            song = api.Song._last
            if song is None:
                raise api.MusicError("the script made no Song: start with  song = Song(\"My song\", tempo=100)")
            if not song._parts:
                raise api.MusicError("add an instrument first, e.g. piano = song.instrument('piano')")
            score = E.parse_source(song.code())
            libs, default = E.discover_libraries(score)
            E.resolve_instruments(score, libs, default)
            mid, summary, secs = E.compile_song(score, section)
    except Exception as e:  # noqa: BLE001 - every mistake goes back to the editor
        return _error(e, log.getvalue())
    finally:
        api.Song._cli = {}

    sf2_names, sfz_parts = [], []
    for name, inst in score.instruments.items():
        if inst.kind == "sf2":
            sf2_names.append(name)
        elif inst.lib == "synth":
            sub = E.subset_midi(mid, score, [name])
            sfz_parts.append({"name": name, "dir": os.path.dirname(inst.file),
                              "events": _sample_events(sub, inst.file),
                              "reverb": inst.reverb})
        else:
            return _error(E.TonicError(f"{name}: the '{inst.lib}' library is not available in the playground "
                                       "(only GeneralUser GS sounds and the synthesized tabla are)"), log.getvalue())
    colour, lufs = E.MASTERS[score.master]
    return {
        "ok": True,
        "title": score.title,
        "log": log.getvalue(),
        "seconds": secs,
        "master": score.master,
        "lufs": score.loudness if score.loudness is not None else lufs,
        "midi": _midi_bytes(mid),                                      # everything, for download
        "sf2_midi": _midi_bytes(E.subset_midi(mid, score, sf2_names)) if sf2_names else None,
        "sfz_parts": sfz_parts,
        "instruments": [{"name": n, "lib": i.lib, "kind": i.kind,
                         "what": f"bank {i.bank} program {i.program}" if i.kind == "sf2" else "synthesized tabla",
                         "note": i.note or ""} for n, i in score.instruments.items()],
        "sections": [{"name": n, "start": s, "length": ln, "bpm": b} for n, s, ln, b in summary],
    }
