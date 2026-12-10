"""What the playground's AI is told, and how its answers are read.

The AI never starts from a blank page: it gets a working song (the starter song from the prompt reader, or the
visitor's own code) and a request, and returns the whole changed song. Tonic then checks it; if it fails, the AI is
shown the error and tries again. The same messages are used to measure models and to make training examples.

    msgs = messages("add a flute melody in the chorus", code)
    code2 = extract_code(model_reply)
    msgs += retry(model_reply, line, error)        # when web.build(code2) fails
"""
from __future__ import annotations

import re

SYSTEM = '''You change songs written in Tonic, a Python library for music. You get a song and a request.
Reply with the complete changed song in one ```python block, nothing else. Keep everything the request does not
mention. Use only the functions below.

from tonicmusic import *
song = Song("Title", tempo=100, time="4/4", master="warm")   # master: clean warm cinematic loud lofi
#   also swing=0.2 (0-0.5), humanize=0.3; Indian: Song("T", sa="C#", raga="yaman", taal="teental")
piano = song.instrument("acoustic_grand", volume=0.8, pan=-0.2, reverb=0.3)   # pan -1 left .. 1 right
drums = song.drums("standard")     # kits: standard room power electronic 808 dance jazz brush orchestra
tabla = song.tabla();  tanpura = song.tanpura()               # Indian songs only

with song.section("verse", repeat=2, tempo=110):   # all music goes inside sections, in order
    piano.play("C4 E4 G4 E4", beats=0.5)           # notes one after another; beats = length of each
    piano.play("C5", beats=2, loud="f").rest(2)    # loud: pp p mp mf f ff; rest(beats) = silence
    piano.chord("Am7", beats=4, octave=3)          # chords: C, Cm, C7, Cmaj7, Cm7, Csus4, "A minor"
    guitar.strum("G", pattern="D-DU-UDU")          # one bar; pattern: D down, U up, - ring, x mute
    guitar.pick("C", pattern="p i m a m i p i")
    harp.arpeggio("F", beats=0.5, times=2, pattern="updown")   # up down updown alberti broken
    bass.bassline(["C", "Am", "F", "G"], pattern="root")       # root half root-fifth octave eighths walking
    drums.groove("rock", bars=3).fill("toms", beats=4)         # fills: toms snare rock build crash
    drums.beat(kick="x---x---x---x---", snare="----x-------x---", hihat="x-x-x-x-x-x-x-x-")
    drums.hit("kick", "snare", beats=1)            # drums: kick snare hihat open_hat crash ride clap tom1 tom2
    flute.trill("E5", "F#5", beats=2); violin.slide("A4", "C5", beats=2)
song.again("verse")          # play a section again, between sections
song.render()

Grooves: rock pop ballad funk disco house techno hiphop trap lofi rnb reggae ska reggaeton bossa_nova samba
country punk metal dnb dubstep march shuffle jazz waltz
Instruments: acoustic_grand electric_piano_1 harpsichord organ vibraphone marimba music_box celesta kalimba
steel_drums nylon_guitar steel_guitar jazz_guitar clean_guitar overdrive_guitar distortion_guitar ukulele
banjo mandolin fingered_bass picked_bass acoustic_bass slap_bass_1 synth_bass_1 violin viola cello contrabass
strings slow_strings pizzicato_strings harp trumpet muted_trumpet trombone tuba french_horn brass_section flute
piccolo recorder pan_flute clarinet oboe bassoon alto_sax tenor_sax harmonica accordion choir_aahs voice_oohs
square_lead saw_lead warm_pad halo_pad polysynth_pad sitar sarangi santoor shehnai bansuri koto erhu bagpipe
timpani taiko rain seashore wind bird_tweet thunder
Notes: C4 = middle C, sharps C#4, flats Bb3. Ranges: bass E1-G3, guitar E2-E5, piano A0-C8, flute C4-C7,
violin G3-A7, cello C2-A5, trumpet F#3-D6, voice C3-C6.
Indian songs: notes are sargam S R G M P D N (komal r g d n, tivra m), N, = lower octave, S^ = upper;
tabla.theka(cycles=2).tihai(); tanpura.drone(); sections use cycles=N instead of repeat.
Ragas: yaman bhupali bhairavi malkauns hamsadhwani kafi bilawal durga bihag khamaj desh bageshri darbari
Taals: teental keherwa dadra rupak jhaptaal ektaal
Rules:
- Always make the change that was asked for. Never return the song unchanged.
- Create every instrument at the top with song.instrument(...) before you use it in a section.
- song.drums() takes a kit; drums.groove() takes a groove name from the Grooves list.
- Section names are one word: letters, digits and _ ("drum_solo", not "drum solo").
- To play a section more times, use repeat=N in song.section(...).
- Parts in one section should add up to the same number of beats.

Example. Request: add a flute melody to the verse and make it 90 bpm
Before:
song = Song("Morning", tempo=120, master="warm")
piano = song.instrument("acoustic_grand")
with song.section("verse"):
    piano.chord("C", beats=4).chord("G", beats=4)
song.render()
After:
song = Song("Morning", tempo=90, master="warm")
piano = song.instrument("acoustic_grand")
flute = song.instrument("flute", volume=0.7, reverb=0.35)
with song.section("verse"):
    piano.chord("C", beats=4).chord("G", beats=4)
    flute.play("E5 D5 C5 E5", beats=1).play("D5", beats=4)
song.render()'''

FENCE = re.compile(r"```(?:python|py)?\s*\n(.*?)(?:```|$)", re.S)


def messages(request: str, code: str) -> list[dict]:
    """Chat messages for one request on one song."""
    return [{"role": "system", "content": SYSTEM},
            {"role": "user", "content": f"Song:\n```python\n{code.strip()}\n```\nRequest: {request.strip()}"}]


def max_tokens(code: str) -> int:
    """A cap on the answer's length: the song back plus room for additions (runaway answers stop here)."""
    return int(len(code) / 3.2 * 1.4) + 400


def retry(reply: str, line: int | None, error: str) -> list[dict]:
    """Messages to add after a reply whose code Tonic refused."""
    where = f"line {line}" if line else "the code"
    return [{"role": "assistant", "content": reply},
            {"role": "user", "content": f"Tonic refused {where}: {error}\nFix it. Reply with the complete song."}]


def extract_code(reply: str) -> str:
    """The song from a reply: the longest fenced block, else the reply from its first Tonic line."""
    blocks = [b.strip() for b in FENCE.findall(reply)]
    if blocks:
        code = max(blocks, key=len)
    else:
        i = reply.find("from tonicmusic")
        code = reply[i:] if i >= 0 else reply
    if "from tonicmusic" not in code:
        code = "from tonicmusic import *\n" + code
    if "song.render()" not in code:
        code = code.rstrip() + "\n\nsong.render()\n"
    return code.strip() + "\n"


def facts(code: str, result: dict) -> dict:
    """Names a request check can use: sounds, tempo, sections (play order), code, r (web.build's result)."""
    m = re.search(r"Song\([^)]*?tempo\s*=\s*(\d+)", code, re.S)
    return {"code": code, "r": result, "sounds": re.findall(r'instrument\(\s*"([\w:]+)"', code),
            "tempo": int(m.group(1)) if m else None,
            "sections": [s["name"] for s in result.get("sections", [])]}


def check_reply(reply: str, check: str | None = None, start: str | None = None) -> dict:
    """Read a reply, let Tonic build it; with `check` (a Python expression over facts()), also judge the request.
    Returns code, ok, line, error, done, and retry (messages to send back) when Tonic refused it."""
    from . import web
    code = extract_code(reply)
    r = web.build(code)
    out = {"code": code, "ok": r["ok"], "line": r.get("line"), "error": r.get("error"), "done": None}
    if not r["ok"]:
        out["retry"] = retry(reply, r.get("line"), r["error"])
    elif check:
        env = facts(code, r) | {"re": re}
        if start is not None:
            env["start"] = start
            env["start_sections"] = [s["name"] for s in web.build(start).get("sections", [])]
        try:
            out["done"] = bool(eval(check, {}, env))  # noqa: S307 - checks come from our own case files
        except Exception:  # noqa: BLE001
            out["done"] = False
    return out
