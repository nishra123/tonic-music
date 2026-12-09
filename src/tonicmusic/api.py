"""
Tonic for Python - write music as an ordinary Python script.

    from tonicmusic import *

    song = Song("First Song", tempo=96)
    piano = song.instrument("piano")
    drums = song.drums()

    with song.section("verse", repeat=2):
        for name in ["C major", "A minor", "F major", "G major"]:
            piano.chord(name, beats=4)
        drums.beat(kick="x---x---x---x---", snare="----x-------x---", repeat=4)

    song.render()

Everything Python gives you (variables, loops, functions, if/else, lists) works. Each call is checked at once, so
a mistake raises MusicError on your own line. song.code() shows the same song in Tonic's compact .ton notation.
"""
from __future__ import annotations

import copy
import math
import os
import re
import runpy
import sys
import traceback

from . import catalog as CAT
from . import engine as T
from . import paths
from .engine import CHORDS, DYNAMICS, DRUMS, R, TonicError

__all__ = ["Song", "chord", "MusicError", "about", "find_instruments", "GROOVES"]
_LIBS = None


class MusicError(Exception):
    """A mistake in a song script (bad note, unknown instrument, ...)."""


def _clean(e: Exception) -> MusicError:
    return MusicError(re.sub(r"^line \d+: ", "", str(e)))


def _hint(word: str, choices) -> str:
    import difflib
    close = difflib.get_close_matches(str(word).lower(), list(choices), n=3, cutoff=0.6)
    return f" Did you mean {' or '.join(repr(c) for c in close)}?" if close else ""


def _excepthook(kind, err, tb):
    """`python song.py`: show a MusicError as one line pointing at the user's own line."""
    if not issubclass(kind, MusicError):
        return _prev_hook(kind, err, tb)
    here = os.path.dirname(os.path.abspath(__file__))
    frames = [f for f in traceback.extract_tb(tb) if os.path.dirname(os.path.abspath(f.filename)) != here]
    where = f" ({os.path.basename(frames[-1].filename)} line {frames[-1].lineno})" if frames else ""
    print(f"tonic: {err}{where}", file=sys.stderr)


_prev_hook = sys.excepthook
sys.excepthook = _excepthook


def _beats(x) -> str:
    try:
        x = float(x)
    except (TypeError, ValueError):
        raise MusicError(f"beats must be a number, not {x!r}")
    if x <= 0:
        raise MusicError("beats must be more than 0")
    return ("%.9f" % x).rstrip("0").rstrip(".") + "b"


def _loud_mod(loud) -> str:
    if loud is None:
        return ""
    if isinstance(loud, str):
        if loud.lower() not in DYNAMICS:
            raise MusicError(f"loud must be one of {', '.join(DYNAMICS)} or a number 1-127")
        return f"!{DYNAMICS[loud.lower()]}"
    v = int(loud)
    if not 1 <= v <= 127:
        raise MusicError("loud as a number must be 1-127")
    return f"!{v}"


STYLES = {None: "", "normal": "", "staccato": "'", "short": "'", "accent": ">", "legato": "=", "long": "="}


def _style_mod(style) -> str:
    if style not in STYLES:
        raise MusicError(f"style must be one of {', '.join(k for k in STYLES if k)}")
    return STYLES[style]


# --------------------------------------------------------------------------- chords

NOTE_NAMES = "C C# D D# E F F# G G# A A# B".split()
QUALITY_WORDS = {
    "": "", "major": "", "maj": "", "minor": "m", "min": "m", "diminished": "dim", "dim": "dim",
    "augmented": "aug", "aug": "aug", "major7": "maj7", "maj7": "maj7", "minor7": "m7", "min7": "m7",
    "dominant7": "7", "dom7": "7", "seventh": "7", "7": "7", "sus2": "sus2", "sus4": "sus4", "sus": "sus4",
    "power": "5", "5": "5", "6": "6", "minor6": "m6", "9": "9", "major9": "maj9", "minor9": "m9",
    "add9": "add9", "half-diminished": "m7b5", "halfdiminished": "m7b5", "diminished7": "dim7", "dim7": "dim7",
}


class Chord(list):
    """Notes that sound together, e.g. chord("A minor") -> ['A4', 'C5', 'E5']."""

    def __repr__(self):
        return f"chord({' '.join(self)})"


def _name(k: int) -> str:
    return f"{NOTE_NAMES[k % 12]}{k // 12 - 1}"


def chord(name, octave: int = 4) -> Chord:
    """chord("C major"), chord("Am7", octave=3), chord("F#m7b5"), chord("C4 E4 G4"), chord(["D3", "A3"])."""
    if isinstance(name, Chord):
        return name
    if isinstance(name, (list, tuple)):
        return Chord(str(n) for n in name)
    text = str(name).strip()
    parts = text.split()
    if len(parts) > 1 and all(T.parse_pitch(p) is not None for p in parts):
        return Chord(parts)
    m = re.match(r"^([A-Ga-g])(#|b)?\s*(.*)$", text)
    if not m:
        raise MusicError(f"cannot read chord {name!r} (try 'C major', 'Am7' or 'C4 E4 G4')")
    root = T.parse_pitch(m.group(1).upper() + (m.group(2) or "") + str(octave))
    rest = m.group(3).strip()
    if rest in CHORDS:
        q = rest
    else:
        q = QUALITY_WORDS.get(rest.lower().replace(" ", ""))
        if q is None:
            raise MusicError(f"unknown chord type {rest!r} in {name!r}.{_hint(rest, QUALITY_WORDS)} Try: major, "
                             "minor, 7, maj7, m7, dim, aug, sus2, sus4, 9, add9")
    return Chord(_name(root + iv) for iv in CHORDS[q])


# --------------------------------------------------------------------------- instrument helpers

# One-bar drum grooves: name -> (step in beats, {drum: pattern}). 16 steps of 16th notes unless noted.
GROOVES = {
    "rock":       (0.25, {"kick": "x-------x-x-----", "snare": "----x-------x---", "hihat": "x-x-x-x-x-x-x-x-"}),
    "pop":        (0.25, {"kick": "x-----x-x-------", "snare": "----x-------x---", "clap": "----x-------x---",
                          "hihat": "x-x-x-x-x-x-x-x-"}),
    "ballad":     (0.25, {"kick": "x-------x-x-----", "rim": "----x-------x---", "hihat": "x-x-x-x-x-x-x-x-"}),
    "funk":       (0.25, {"kick": "x-x----x--x-----", "snare": "----x--o-o--x--o", "hihat": "xoxoxoxoxoxoxoxo"}),
    "disco":      (0.25, {"kick": "x---x---x---x---", "snare": "----x-------x---", "hihat": "x---x---x---x---",
                          "open_hat": "--x---x---x---x-"}),
    "house":      (0.25, {"kick": "x---x---x---x---", "clap": "----x-------x---", "open_hat": "--x---x---x---x-",
                          "hihat": "o-o-o-o-o-o-o-o-"}),
    "techno":     (0.25, {"kick": "x---x---x---x---", "clap": "----x-------x---", "open_hat": "--x---x---x---x-",
                          "hihat": "oooooooooooooooo"}),
    "hiphop":     (0.25, {"kick": "x------x-x------", "snare": "----x-------x---", "hihat": "x-x-x-x-x-x-x-x-"}),
    "trap":       (0.25, {"kick": "x------x--x-----", "clap": "--------x-------", "hihat": "x-x-x-x-xxxxx-x-"}),
    "lofi":       (0.25, {"kick": "x-----x---x-----", "snare": "----x-------x---", "hihat": "x-o-x-o-x-o-x-o-"}),
    "rnb":        (0.25, {"kick": "x--x---x-x------", "snare": "----x-------x---", "hihat": "x-x-x-x-x-x-x-x-"}),
    "reggae":     (0.25, {"kick": "--------x-------", "rim": "--------x-------", "hihat": "x-x-x-x-x-x-x-x-"}),
    "ska":        (0.25, {"kick": "x-------x-------", "snare": "----x-------x---", "hihat": "--x---x---x---x-"}),
    "reggaeton":  (0.25, {"kick": "x---x---x---x---", "snare": "---x--x----x--x-", "hihat": "x-x-x-x-x-x-x-x-"}),
    "bossa_nova": (0.25, {"kick": "x--xx--xx--xx--x", "rim": "x--x--x---x--x--", "hihat": "x-x-x-x-x-x-x-x-"}),
    "samba":      (0.25, {"kick": "x--xx--xx--xx--x", "surdo": "----x-------x---", "shaker": "xoxXxoxXxoxXxoxX"}),
    "country":    (0.25, {"kick": "x-------x-------", "snare": "ooooXoooooooXooo"}),
    "punk":       (0.25, {"kick": "x---x---x---x---", "snare": "--x---x---x---x-", "crash": "x-x-x-x-x-x-x-x-"}),
    "metal":      (0.25, {"kick": "xxxxxxxxxxxxxxxx", "snare": "----x-------x---", "ride": "x---x---x---x---"}),
    "dnb":        (0.25, {"kick": "x---------x-----", "snare": "----x-------x---", "hihat": "x-x-x-x-x-x-x-x-"}),
    "dubstep":    (0.25, {"kick": "x---------------", "snare": "--------x-------", "hihat": "x-x-x-x-x-x-x-x-"}),
    "march":      (0.25, {"bass_drum": "x---x---x---x---", "snare": "x-xxx-x-x-xxx-x-", "cymbal": "x-------x-------"}),
    # triplet feels: 12 steps of eighth-note triplets (step 1/3 beat)
    "shuffle":    (1 / 3, {"kick": "x-----x-----", "snare": "---x-----x--", "hihat": "x-xx-xx-xx-x"}),
    "jazz":       (1 / 3, {"ride": "x--x-xx--x-x", "pedal_hihat": "---x-----x--", "kick": "o--o--o--o--"}),
    # 3/4: 12 steps of 16ths
    "waltz":      (0.25, {"kick": "x-----------", "snare": "----x---x---", "hihat": "x---x---x---"}),
}

# Guitar: standard tuning E2 A2 D3 G3 B3 E4 (low to high). Open shapes, frets low E -> high e, x = not played.
TUNING = [40, 45, 50, 55, 59, 64]
UKULELE = [67, 60, 64, 69]                    # G4 C4 E4 A4, re-entrant
OPEN_SHAPES = {
    "C": "x32010", "D": "xx0232", "E": "022100", "G": "320003", "A": "x02220", "F": "133211",
    "Cm": "x35543", "Dm": "xx0231", "Em": "022000", "Fm": "133111", "Gm": "355333", "Am": "x02210",
    "Bm": "x24432", "C7": "x32310", "D7": "xx0212", "E7": "020100", "G7": "320001", "A7": "x02020",
    "B7": "x21202", "Am7": "x02010", "Em7": "022030", "Dm7": "xx0211", "Cmaj7": "x32000", "Fmaj7": "xx3210",
    "Gmaj7": "320002", "Amaj7": "x02120", "Dmaj7": "xx0222", "Asus2": "x02200", "Asus4": "x02230",
    "Dsus2": "xx0230", "Dsus4": "xx0233", "Esus4": "022200", "Bb": "x13331", "E5": "022xxx",
    "A5": "x022xx", "D5": "xx023x", "G5": "355xxx", "C5": "x355xx", "F5": "133xxx",
}
# movable barre shapes (relative to the root fret): E-shape (root on string 6) and A-shape (root on string 5)
E_SHAPES = {"": "022100", "m": "022000", "7": "020100", "m7": "020000", "maj7": "021100", "5": "022xxx",
            "sus4": "022200"}
A_SHAPES = {"": "x02220", "m": "x02210", "7": "x02020", "m7": "x02010", "maj7": "x02120", "5": "x022xx",
            "sus2": "x02200", "sus4": "x02230", "m7b5": "x0101x", "dim7": "x0121x"}


def _shape_name(name: str):
    """'G major' -> ('G', ''), 'F#m7' -> ('F#', 'm7')."""
    m = re.match(r"^([A-Ga-g])(#|b)?\s*(.*)$", str(name).strip())
    if not m:
        return None
    root = m.group(1).upper() + (m.group(2) or "")
    rest = m.group(3).strip()
    q = rest if rest in CHORDS else QUALITY_WORDS.get(rest.lower().replace(" ", ""))
    return None if q is None else (root, q)


def _frets(shape: str, base: int = 0, tuning=TUNING):
    return [_name(tuning[i] + base + int(c)) for i, c in enumerate(shape) if c != "x"]


def _voicing(name, instrument: str = "") -> list:
    """Notes of a chord as a guitarist (or ukulele player) would hold it, low string first."""
    if isinstance(name, (list, tuple, Chord)):
        return list(chord(name))
    parsed = _shape_name(name)
    if parsed and "uke" not in instrument and "ukulele" not in instrument and instrument not in (
            "mandolin", "banjo", "harp", "koto", "swarmandal"):
        root, q = parsed
        key = root + q
        flat = {"Db": "C#", "Eb": "D#", "Gb": "F#", "Ab": "G#", "Bb": "A#"}
        if key in OPEN_SHAPES:
            return _frets(OPEN_SHAPES[key])
        pc = T.parse_pitch(flat.get(root, root) + "2") % 12
        e_fret, a_fret = (pc - 4) % 12, (pc - 9) % 12
        if q in E_SHAPES and (e_fret <= a_fret or q not in A_SHAPES) and e_fret > 0:
            return _frets(E_SHAPES[q], e_fret)
        if q in A_SHAPES and a_fret > 0:
            return _frets(A_SHAPES[q], a_fret)
    # anything else: a spread voicing built from the chord tones
    tones = [T.parse_pitch(n) for n in chord(name, 2)]
    if "uke" in instrument or "ukulele" in instrument:
        pcs = {t % 12 for t in tones}
        return [_name(s + min((p - s) % 12 for p in pcs)) for s in UKULELE]
    root = tones[0] if tones[0] >= 40 else tones[0] + 12
    upper = sorted({t + 12 * k for t in tones[1:] + [tones[0]] for k in (1, 2) if root + 4 < t + 12 * k <= 76})
    picked, last = [root], root
    for t in upper:
        if t - last >= 3 and len(picked) < 6:
            picked.append(t)
            last = t
    return [_name(k) for k in picked]


def _invert(notes: "Chord", inversion: int) -> "Chord":
    notes = list(notes)
    for _ in range(int(inversion) % max(1, len(notes))):
        low = notes.pop(0)
        notes.append(_name(T.parse_pitch(low) + 12))
    return Chord(notes)


def _is_chord_name(x) -> bool:
    return isinstance(x, str) and T.parse_pitch(x) is None and _shape_name(x) is not None and \
        not re.match(r"^[A-G](#|b)?-?\d$", x)


def _ring(beats: float) -> str:
    return ("%.4f" % max(0.05, float(beats))).rstrip("0").rstrip(".")


def _where() -> str:
    """' (song.py line 12)': the first stack frame outside Tonic."""
    here = os.path.dirname(os.path.abspath(__file__))
    for f in reversed(traceback.extract_stack()[:-1]):
        if os.path.dirname(os.path.abspath(f.filename)) != here and not f.filename.startswith("<frozen"):
            return f" ({os.path.basename(f.filename)} line {f.lineno})"
    return ""


def about(name: str) -> str:
    """Everything about one instrument: what it is, its range, how to write for it, and an example.
    print(about("violin"))"""
    e = CAT.lookup(name)
    if e is None:
        names = set(CAT.CATALOG) | set(CAT.ALIAS_OF)
        raise MusicError(f"no instrument called {name!r}.{_hint(name, names)}")
    fam = CAT.FAMILY[e.family]
    also = f"\n  also called: {', '.join(e.aliases)}" if e.aliases else ""
    tip = f"\n  tip: {e.tip}" if e.tip else ""
    return (f"{e.name}  ({fam.title})\n  {e.about}\n  range: {e.low} - {e.high}{also}{tip}\n"
            f"  example:\n" + "\n".join("    " + ln for ln in CAT.example(e).splitlines()))


def find_instruments(search: str = "", family: str | None = None) -> list:
    """Names of every built-in instrument, optionally filtered by a word or a family:
    find_instruments("guitar"), find_instruments(family="brass").
    Families: keyboards, mallets, organs, guitars, bass, strings, brass, woodwinds, voices, synth_leads,
    synth_pads, world, percussion, fx."""
    out = []
    for e in CAT.CATALOG_LIST:
        if family and e.family != family:
            continue
        text = " ".join([e.name, e.family, e.about, *e.aliases]).lower()
        if search.lower() in text:
            out.append(e.name)
    return out


# --------------------------------------------------------------------------- song

class _Section:
    def __init__(self, name, tempo=None, cycles=None, accelerate=None):
        self.name = name
        self.tempo = tempo
        self.cycles = cycles
        self.accelerate = accelerate
        self.lines: dict[str, list[str]] = {}      # track -> tokens
        self.grids: list[tuple] = []               # (track, drum, pattern)
        self.gens: dict[str, list[str]] = {}       # track -> generator items
        self.cues: list[str] = []
        self.length: dict[str, float] = {}         # track -> beats written on its note line
        self.cursor: dict[str, float] = {}         # track -> where its next call starts (beats)
        self.auto: list[tuple] = []                # (track, drum, step, pattern, offset): fill the section


class Song:
    """A piece of music. Create instruments with song.instrument(...), write sections with `with song.section(...)`,
    then call song.render()."""

    _last: "Song | None" = None
    _cli: dict = {}
    _rendered = False

    def __init__(self, title: str = "Untitled", tempo=100, time: str = "4/4", *, sa: str | None = None,
                 raga: str | None = None, taal: str | None = None, swing: float = 0, swing_on: int = 8,
                 humanize: float = 0, master: str = "cinematic", loudness: float | None = None, seed: int = 7,
                 soundfont: str | None = None):
        self.title = title
        self._head = [f'title "{title}"']
        self._sa = 60
        self._set_tempo_check(tempo)
        self._head.append(f"tempo {tempo}")
        if taal:
            self._check(lambda: R.taal(taal), f"unknown taal {taal!r}.{_hint(taal, R.TAALS)} "
                                              f"Known: {', '.join(R.TAALS)}")
            self._head.append(f"taal {taal}")
        else:
            if not re.match(r"^\d+/\d+$", str(time)):
                raise MusicError("time looks like '4/4' or '3/4'")
            self._head.append(f"time {time}")
        if sa:
            self._head.append(f"sa {sa}")
            score = self._parse_head()
            self._sa = score.sa
        if raga:
            self._check(lambda: R.raga(raga), f"unknown raga {raga!r}.{_hint(raga, R.RAGAS)} "
                                              f"Known: {', '.join(R.RAGAS)}")
            self._head.append(f"raga {raga}")
        if swing:
            self._head.append(f"swing {swing} {swing_on}")
        if humanize:
            self._head.append(f"humanize {humanize}")
        if master not in T.MASTERS:
            raise MusicError(f"master must be one of {', '.join(T.MASTERS)}")
        self._head.append(f"master {master}")
        if loudness is not None:
            self._head.append(f"loudness {loudness}")
        self._head.append(f"seed {int(seed)}")
        if soundfont:
            self._head.append(f'soundfont "{soundfont}"')
        self._bar = self._parse_head().bar          # beats per bar (or matras per avart)
        self._inst_lines: list[str] = []
        self._parts: dict[str, Part] = {}
        self._sections: dict[str, _Section] = {}
        self._arrange: list[str] = []
        self._explicit_arrange: list[str] | None = None
        self._current: _Section | None = None
        Song._last = self

    # ----- helpers
    @staticmethod
    def _check(fn, msg):
        try:
            fn()
        except (KeyError, ValueError):
            raise MusicError(msg) from None

    def _set_tempo_check(self, tempo):
        if isinstance(tempo, str):
            if tempo.lower() not in R.LAYA:
                raise MusicError(f"tempo is a number (BPM) or one of {', '.join(R.LAYA)}")
        elif not (isinstance(tempo, (int, float)) and 10 <= tempo <= 400):
            raise MusicError("tempo must be a BPM between 10 and 400")

    def _parse_head(self):
        try:
            return T.parse_source("\n".join(self._head + ["instrument _probe piano"]))
        except TonicError as e:
            raise _clean(e) from None

    def _sec(self) -> _Section:
        if self._current is None:                       # playing outside any section
            if "main" not in self._sections:
                self._sections["main"] = _Section("main")
                self._arrange.append("main")
            return self._sections["main"]
        return self._current

    # ----- instruments
    def instrument(self, sound: str, name: str | None = None, *, volume: float = 0.8, pan: float = 0.0,
                   reverb: float = 0.25, chorus: float = 0.0, octave: int = 0, transpose: int = 0,
                   loud="mf", library: str | None = None, tuning: str | None = None,
                   pluck: float | None = None) -> "Part":
        """song.instrument("piano"), song.instrument("cello", library="vsco"), song.instrument("vsco:horn").
        See `tonic instruments` and `tonic libraries`."""
        if not isinstance(sound, str) or not sound.strip():
            raise MusicError("instrument needs a sound name, e.g. song.instrument('piano')")
        sound = sound.strip().lower()
        preset = f"{library}:{sound}" if library and ":" not in sound else sound
        base = re.sub(r"\W", "_", name or sound.split(":")[-1]) or "part"
        if base in ("all", "tempo"):
            base += "_part"
        nm, i = base, 2
        while nm in self._parts:
            nm, i = f"{base}{i}", i + 1
        if name and nm != base:
            raise MusicError(f"there is already an instrument called {name!r}")
        words = ["instrument", nm, preset, "vol", str(volume), "pan", str(pan), "reverb", str(reverb),
                 "chorus", str(chorus)]
        if octave:
            words += ["octave", str(int(octave))]
        if transpose:
            words += ["transpose", str(int(transpose))]
        if loud != "mf":
            words += ["velocity", str(_loud_mod(loud)[1:])]
        if tuning:
            words += ["tuning", tuning]
        if pluck:
            words += ["pluck", str(pluck)]
        try:
            probe = T._parse_instrument(words, None)
            if probe.spec and ":" not in probe.spec and T.resolve_preset(probe.spec) is None \
                    and probe.spec not in T.STAND_INS:
                # not a built-in name: it may still be a preset inside an installed library
                global _LIBS
                if _LIBS is None:
                    _LIBS, _ = T.discover_libraries(None)
                libs = _LIBS
                if not any(T.norm(probe.spec) in l.presets for l in libs.values()):
                    names = set(T.INSTRUMENTS) | set(T.ALIASES) | set(T.STAND_INS)
                    raise MusicError(f"unknown instrument {sound!r}.{_hint(sound, names)} "
                                     "All sounds: tonic instruments")
        except TonicError as e:
            raise _clean(e) from None
        if probe.synth_tabla:
            probe.bol_overrides = T.tabla_synth.SYNTH_OVERRIDES
        self._inst_lines.append(" ".join(words))
        part = Part(self, nm, probe)
        self._parts[nm] = part
        return part

    def drums(self, kit: str = "standard", name: str | None = None, *, volume: float = 0.85,
              pan: float = 0.0, reverb: float = 0.15) -> "Part":
        """A drum kit: standard, room, power, electronic, 808, dance, jazz, brush, orchestra, sfx."""
        return self.instrument(f"drums:{kit}" if kit != "standard" else "drums", name or "drums",
                               volume=volume, pan=pan, reverb=reverb)

    def tabla(self, name: str = "tabla", *, volume: float = 0.9, pan: float = 0.0, reverb: float = 0.15) -> "Part":
        """A tabla synthesized in code, tuned to the song's Sa."""
        return self.instrument("tabla", name, volume=volume, pan=pan, reverb=reverb)

    def tanpura(self, tuning: str = "pa", name: str = "tanpura", *, volume: float = 0.55, pan: float = -0.25,
                reverb: float = 0.55, pluck: float = 1.05) -> "Part":
        """A tanpura drone part; tuning is pa, ma, ni or komal_ni. Use part.drone() in a section."""
        return self.instrument("tanpura", name, volume=volume, pan=pan, reverb=reverb, octave=-1,
                               tuning=tuning, pluck=pluck)

    # ----- structure
    def section(self, name: str, *, repeat: int = 1, tempo=None, cycles: int | None = None,
                accelerate=None):
        """with song.section("verse", repeat=2, tempo=110): ...
        tempo: BPM or laya name for this section; cycles: length in avarts (riyaz parts);
        accelerate: BPM added every avart, or (step, max)."""
        if not re.match(r"^\w+$", name):
            raise MusicError("section names use letters, digits and _ only")
        if name in self._sections:
            raise MusicError(f"section {name!r} already exists; to play it again use song.again({name!r})")
        if tempo is not None:
            self._set_tempo_check(tempo)
        acc = None
        if accelerate:
            acc = tuple(accelerate) if isinstance(accelerate, (list, tuple)) else (accelerate, 999)
        sec = _Section(name, tempo, cycles, acc)
        song = self

        class _Ctx:
            def __enter__(self_inner):
                if song._current is not None:
                    raise MusicError("sections cannot be nested")
                song._sections[name] = sec
                song._current = sec
                return sec

            def __exit__(self_inner, *exc):
                song._current = None
                song._arrange += [name] * int(repeat)
                return False

        return _Ctx()

    def again(self, name: str, times: int = 1):
        """Play an earlier section again at this point of the song."""
        if name not in self._sections:
            raise MusicError(f"no section called {name!r}")
        self._arrange += [name] * int(times)

    def arrange(self, *names: str):
        """Set the full order yourself: song.arrange("intro", "verse", "chorus", "verse", "chorus*2")."""
        order = []
        for n in names:
            m = re.match(r"^(\w+)(?:\*(\d+))?$", n)
            if not m or m.group(1) not in self._sections:
                raise MusicError(f"arrange: no section called {n!r}")
            order += [m.group(1)] * int(m.group(2) or 1)
        self._explicit_arrange = order

    def tempo_ramp(self, start: float, end: float):
        """Inside a section: glide the tempo from start to end BPM across the section."""
        self._sec().cues.append(f"cue tempo {float(start):g} -> {float(end):g}")

    def fade(self, start: float, end: float):
        """Inside a section: fade every instrument from start to end (0..1) across the section."""
        self._sec().cues.append(f"cue all fade {float(start):g} -> {float(end):g}")

    # ----- output
    def code(self) -> str:
        """The same song in Tonic's compact .ton notation."""
        out = self._head + [""] + self._inst_lines + [""]
        for s in self._sections.values():
            out.append(f"section {s.name} {{")
            if s.tempo is not None:
                out.append(f"  tempo {s.tempo}")
            if s.cycles:
                out.append(f"  cycles {int(s.cycles)}")
            if s.accelerate:
                out.append(f"  accelerate {s.accelerate[0]:g} max {s.accelerate[1]:g}")
            for track, toks in s.lines.items():
                out.append(f"  {track}: {' '.join(toks)}")
            for track, items in s.gens.items():
                out.append(f"  {track}: {' '.join(items)}")
            for track, drum, pat in s.grids:
                out.append(f"  {track} {drum}: {pat}")
            auto_tracks = {a[0] for a in s.auto}
            end = max([c for t, c in s.cursor.items() if t not in auto_tracks] or [0.0])
            for track, drum, step, pat, offset in s.auto:
                plen = len(pat) * step
                if end > offset + 1e-9:
                    reps = max(1, math.ceil((end - offset) / plen - 1e-9))
                else:
                    reps = max(1, round(4 * self._bar / plen))
                spec = drum + ("" if step == 0.25 else f"/{_beats(step)}") + (f"@{_beats(offset)}" if offset else "")
                out.append(f"  {track} {spec}: {pat * int(reps)}")
            out += [f"  {c}" for c in s.cues]
            out.append("}")
            out.append("")
        order = self._explicit_arrange if self._explicit_arrange is not None else self._arrange
        if order:
            out.append("arrange " + " ".join(order))
        return "\n".join(out) + "\n"

    def render(self, file: str | None = None, *, folder: str | None = None, format="wav+mp3",
               sample_rate: int = 48000, bit_depth: int = 24, mp3: bool | None = None,
               video: bool = False, stems: bool = False, master: str | None = None,
               section: str | None = None, open: bool = False):
        """Synthesize, mix and master the song, and save it.

        format       "wav", "flac", "mp3" or any mix joined with + (default "wav+mp3").
                     WAV and FLAC are lossless; MP3 is a 320 kb/s copy for sharing.
        sample_rate  44100 (CD), 48000 (video/streaming, default), 88200 or 96000 (hi-res)
        bit_depth    16 (CD, dithered), 24 (studio, default) or 32 (float, for further mixing)
        stems        also save one WAV per sound library / instrument group
        video        also save an MP4 with a moving spectrum
        Returns the path of the main audio file."""
        Song._rendered = True
        if not self._parts:
            raise MusicError("add an instrument first, e.g. piano = song.instrument('piano')")
        if not any(s.lines or s.grids or s.gens for s in self._sections.values()):
            raise MusicError("nothing to play yet: call part.play(...) or write a section")
        cli = Song._cli
        script = getattr(sys.modules.get("__main__"), "__file__", None)
        src_dir = os.path.dirname(os.path.abspath(script)) if script else os.getcwd()
        stem = file or (os.path.splitext(os.path.basename(script))[0] if script else
                        re.sub(r"\W+", "_", self.title).strip("_").lower() or "song")
        out_dir = cli.get("out") or folder or os.path.join(src_dir, "out")
        fmts = {f.strip().lower() for f in str(format).split("+")}
        if mp3 is not None:                       # older keyword
            fmts = (fmts | {"mp3"}) if mp3 else (fmts - {"mp3"})
        if not fmts or fmts - {"wav", "flac", "mp3"}:
            raise MusicError('format is "wav", "flac", "mp3" or a mix like "wav+mp3"')
        if cli.get("no_mp3"):
            fmts.discard("mp3")
        if cli.get("flac"):
            fmts.add("flac")
        rate = cli.get("rate") or sample_rate
        bits = cli.get("bits") or bit_depth
        if rate not in T.SAMPLE_RATES:
            raise MusicError(f"sample_rate must be one of {', '.join(map(str, T.SAMPLE_RATES))}")
        if bits not in T.BIT_DEPTHS:
            raise MusicError("bit_depth must be 16, 24 or 32")
        try:
            score = T.parse_source(self.code())
            outs = T.produce(score, src_dir, out_dir, stem, section=cli.get("section") or section,
                             master=cli.get("master") or master, mp3="mp3" in fmts, flac="flac" in fmts,
                             keep_wav="wav" in fmts or not fmts & {"flac", "mp3"}, rate=rate, bits=bits,
                             video=video or cli.get("video", False), stems=stems or cli.get("stems", False),
                             midi_only=cli.get("midi_only", False), check=cli.get("check", False))
        except TonicError as e:
            raise _clean(e) from None
        main = next((o for ext in (".wav", ".flac", ".mp3") for o in outs if o.endswith(ext)), None)
        if open and main:
            paths.open_file(main)
        return main

    def __repr__(self):
        return f"Song({self.title!r}, {len(self._parts)} instruments, sections {list(self._sections)})"


# --------------------------------------------------------------------------- parts

class Part:
    """One instrument in the song. Every call adds to the current section, one after another."""

    def __init__(self, song: Song, name: str, probe):
        self.song = song
        self.name = name
        self._probe = probe
        self._warned: set = set()

    def __repr__(self):
        return f"<{self.name}>"

    # validation through the real parser, so errors match the engine exactly
    def _validate(self, text: str):
        try:
            T.LineParser(copy.copy(self._probe), 0, self.song._sa).run(text)
        except TonicError as e:
            raise _clean(e) from None

    def _add(self, tokens: list[str]):
        sec = self.song._sec()
        if self.name in sec.gens:
            raise MusicError(f"{self.name} already plays a generated part ({' '.join(sec.gens[self.name])}) "
                             f"in section {sec.name!r}; use another section or another instrument")
        if any(a[0] == self.name for a in sec.auto):
            raise MusicError(f"{self.name}.groove() without bars= fills the whole section, so nothing can follow "
                             f"it; give it bars=, e.g. groove('rock', bars=3) then fill()")
        line = sec.length.get(self.name, 0.0)
        at = sec.cursor.get(self.name, 0.0)
        if at > line + 1e-9:                         # a beat()/groove() moved this part on: catch the line up
            tokens = [f"~/{_beats(at - line)}"] + tokens
        text = " ".join(tokens)
        try:
            lp = T.LineParser(copy.copy(self._probe), 0, self.song._sa)
            pos = lp.run(text)
        except TonicError as e:
            raise _clean(e) from None
        self._check_range(lp.notes, sec.name)
        sec.lines.setdefault(self.name, []).extend(tokens)
        sec.length[self.name] = line + pos
        sec.cursor[self.name] = line + pos
        return self

    def _check_range(self, notes, section):
        if self._probe.drums or not notes:
            return
        rng = CAT.range_of(self._probe.spec or self.name)
        if not rng:
            return
        lo, hi = min(n.key for n in notes), max(n.key for n in notes)
        key = (section, lo < rng[0], hi > rng[1])
        if (lo < rng[0] or hi > rng[1]) and key not in self._warned:
            self._warned.add(key)
            bad = _name(lo) if lo < rng[0] else _name(hi)
            side = "below" if lo < rng[0] else "above"
            print(f"tonic: note: {bad} is {side} the {self.name}'s natural range "
                  f"({_name(rng[0])}-{_name(rng[1])}); it will play, but may sound unnatural{_where()}",
                  file=sys.stderr)

    def _seq(self, notes) -> list:
        if isinstance(notes, Chord):
            return [notes]
        if isinstance(notes, (list, tuple)):
            out = []
            for n in notes:
                out += [n] if isinstance(n, Chord) else self._seq(n)
            return out
        if not isinstance(notes, str):
            raise MusicError(f"notes are text like 'C4 E4 G4', a list, or a chord(...), not {notes!r}")
        return [t for t in notes.split() if t != "|"]

    # ----- playing
    def play(self, notes, beats: float = 1, *, loud=None, style=None):
        """Play notes one after another.
        piano.play("C4 E4 G4")              three notes, one beat each
        piano.play("C4 E4 G4", beats=0.5)   eighth notes
        piano.play(["C4", "rest", "E4"])    a list works too; rest (or ~) is silence
        piano.play(chord("C major"), beats=4)
        sitar.play("S R G M P")             sargam (with sa=..., Sa is the song's tonic)
        drums.play("kick snare kick snare") drum names on drums, bols on tabla"""
        mods = _loud_mod(loud) + _style_mod(style)
        b = _beats(beats)
        toks = []
        for n in self._seq(notes):
            if isinstance(n, Chord):
                toks.append(f"[{' '.join(n)}]/{b}{mods}")
            elif n.lower() in ("~", "-", "rest", "_"):
                toks.append(f"~/{b}")
            elif "/" in n:                                   # already carries its own length
                toks.append(n + mods)
            else:
                toks.append(f"{n}/{b}{mods}")
        return self._add(toks)

    def chord(self, name, beats: float = 4, *, octave: int = 4, inversion: int = 0, loud=None, style=None):
        """Notes together. piano.chord("C major", beats=4), piano.chord("Am7", octave=3),
        piano.chord("F major", inversion=2) (top note moved down: smoother changes), piano.chord("C4 E4 G4")."""
        return self.play(_invert(chord(name, octave), inversion), beats, loud=loud, style=style)

    def arpeggio(self, name, beats: float = 0.5, *, octave: int = 4, times: int = 1, pattern: str = "up",
                 up: bool = True, inversion: int = 0, pedal: bool = False, loud=None, style=None):
        """A chord's notes one after another.
        pattern: up, down, updown, alberti (low-high-middle-high), broken (1-3-2-4 ...)
        pedal=True lets every note ring to the end, like a piano's sustain pedal or a harp."""
        notes = list(_invert(chord(name, octave), inversion))
        if not up:
            pattern = "down"
        seqs = {"up": notes, "down": notes[::-1], "updown": notes + notes[-2:0:-1],
                "alberti": [notes[0], notes[-1], notes[len(notes) // 2], notes[-1]],
                "broken": [n for i in range(0, len(notes) - 1) for n in (notes[i], notes[i + 1])]}
        if pattern not in seqs:
            raise MusicError(f"arpeggio pattern is one of {', '.join(seqs)}")
        seq = seqs[pattern] * int(times)
        if not pedal:
            return self.play(seq, beats, loud=loud, style=style)
        step = float(beats)
        total = step * len(seq)
        mods = _loud_mod(loud)
        return self._add([f"{n}/{_beats(step)}{mods}!l{_ring(total - i * step)}" for i, n in enumerate(seq)])

    def rest(self, beats: float = 1):
        """Silence for this instrument."""
        return self._add([f"~/{_beats(beats)}"])

    def slide(self, start: str, end: str, beats: float = 2, *, loud=None):
        """Glide from one note to another (up to 12 semitones): sitar.slide("G", "M", beats=2)."""
        return self._add([f"{start}~{end}/{_beats(beats)}{_loud_mod(loud)}"])

    def trill(self, note: str, upper: str, beats: float = 1, *, speed: float = 0.125, loud=None):
        """Fast alternation of two notes: flute.trill("E5", "F#5", beats=2)."""
        n = max(2, round(float(beats) / speed))
        return self.play([note if i % 2 == 0 else upper for i in range(n)], float(beats) / n, loud=loud)

    def grace(self, grace_note: str, note: str, beats: float = 1, *, loud=None):
        """A quick ornament note just before the main note: whistle.grace("E5", "D5", beats=1)."""
        g = min(0.125, float(beats) / 4)
        return self.play(grace_note, g, loud=loud).play(note, float(beats) - g, loud=loud)

    def tremolo(self, notes, beats: float = 1, *, speed: float = 0.125, loud=None):
        """Rapidly repeat a note or chord (marimba, mandolin, timpani roll): timpani.tremolo("D2", beats=4)."""
        n = max(1, round(float(beats) / speed))
        item = notes if isinstance(notes, Chord) else chord(notes) if " " in str(notes) or _is_chord_name(notes) \
            else notes
        return self.play([item] * n, float(beats) / n, loud=loud)

    def hit(self, *drums: str, beats: float = 1, loud=None, style=None):
        """Drum strikes one after another: drums.hit("kick", "snare", "kick", "snare")."""
        return self.play(list(drums), beats, loud=loud, style=style)

    def notes(self, text: str):
        """Tonic's compact notation for power users: piano.notes("C4/e D4 E4 (F4 G4)*2 [C4 E4]/h")."""
        return self._add(text.split())

    # ----- guitars
    def strum(self, name=None, pattern: str = "D-DU-UDU", beats: float = 4, *, times: int = 1, loud=None,
              cycles: int | None = None):
        """Strum a chord the way a guitarist does, string by string.
        guitar.strum("G major")                           one bar of D-DU-UDU
        guitar.strum("Am", pattern="D-D-D-D-", times=2)   two bars
        Pattern letters, each an equal slice of `beats`:
          D down-strum (all strings)   U up-strum (top strings, lighter)   d / u softer strokes
          x muted chuck                - let the last stroke ring
        Shapes are real open / barre guitar chords (ukulele shapes on a ukulele).
        On a swarmandal in a raga song, strum() with no chord plays the raga glissando on every sam."""
        if name is None:
            return self._gen("strum", cycles)
        pattern = pattern.replace(" ", "").replace("|", "")
        if not pattern or set(pattern) - set("DUdux-"):
            raise MusicError("strum pattern uses D U d u x - (e.g. 'D-DU-UDU')")
        if pattern[0] == "-":
            raise MusicError("a strum pattern starts with a stroke (D, U, d, u or x), not -")
        shape = _voicing(name, self._probe.spec or "")
        base = DYNAMICS[loud] if isinstance(loud, str) and loud in DYNAMICS else int(loud) if loud else \
            self._probe.velocity
        step = float(beats) / len(pattern)
        toks = []
        for _ in range(int(times)):
            for i, ch in enumerate(pattern):
                if ch == "-":
                    toks.append(f"~/{_beats(step)}")
                    continue
                ring = step
                j = i + 1
                while j < len(pattern) and pattern[j] == "-":
                    ring += step
                    j += 1
                if ch in "Dd":
                    notes, v, d = shape, base + (0 if ch == "D" else -18), "!down"
                elif ch in "Uu":
                    notes, v, d = shape[-4:] if len(shape) > 4 else shape, base - (12 if ch == "U" else 28), "!up"
                else:
                    notes, v, d, ring = shape, max(30, base - 40), "!down", min(ring, 0.1)
                v = max(1, min(127, v))
                toks.append(f"[{' '.join(notes)}]/{_beats(step)}!{v}{d}!l{_ring(ring)}")
        return self._add(toks)

    def pick(self, name, pattern: str = "p i m a m i", beats: float = 4, *, times: int = 1, loud=None):
        """Fingerpick a chord shape. Fingers: p thumb (bass string), i index (3rd string), m middle (2nd),
        a ring (1st). Or string numbers 1-6 (1 = high E). Each pluck rings until that string is played again.
        guitar.pick("C major", pattern="p i m a m i p i")"""
        shape = _voicing(name, self._probe.spec or "")
        fingers = pattern.replace(",", " ").split()
        if not fingers:
            raise MusicError("pick pattern is fingers like 'p i m a' or string numbers like '6 3 2 1'")
        strings = {"p": 0, "i": len(shape) - 3, "m": len(shape) - 2, "a": len(shape) - 1}
        idx = []
        for f in fingers:
            if f in strings:
                idx.append(max(0, strings[f]))
            elif f.isdigit() and 1 <= int(f) <= 6:
                idx.append(max(0, len(shape) - int(f)))
            elif f in ("-", "~"):
                idx.append(None)
            else:
                raise MusicError(f"unknown finger {f!r}: use p i m a, string numbers 1-6, or - for a rest")
        step = float(beats) / len(idx)
        mods = _loud_mod(loud)
        seq = idx * int(times)
        toks = []
        for i, k in enumerate(seq):
            if k is None:
                toks.append(f"~/{_beats(step)}")
                continue
            nxt = next((j for j in range(i + 1, len(seq)) if seq[j] == k), len(seq))
            toks.append(f"{shape[k]}/{_beats(step)}{mods}!l{_ring((nxt - i) * step)}")
        return self._add(toks)

    # ----- bass
    def bassline(self, chords, pattern: str = "root", beats: float = 4, *, octave: int = 2, loud=None,
                 style=None):
        """A bass part from chord names, `beats` per chord.
        bass.bassline(["C", "Am", "F", "G"], pattern="walking")
        patterns: root (one note per beat), half (two per chord), root-fifth, octave, eighths,
                  walking (jazz), reggae, disco, pedal (one long note)"""
        names = chords.split() if isinstance(chords, str) else list(chords)
        if not names:
            raise MusicError("bassline needs chord names, e.g. ['C', 'Am', 'F', 'G']")
        pats = ("root", "half", "root-fifth", "octave", "eighths", "walking", "reggae", "disco", "pedal")
        if pattern not in pats:
            raise MusicError(f"bassline pattern is one of {', '.join(pats)}.{_hint(pattern, pats)}")
        b = float(beats)
        for i, nm in enumerate(names):
            tones = [T.parse_pitch(n) for n in chord(nm, octave)]
            r, third, fifth = tones[0], tones[1], tones[2] if len(tones) > 2 else tones[0] + 7
            nxt = T.parse_pitch(chord(names[(i + 1) % len(names)], octave)[0])
            N = _name
            if pattern == "pedal":
                self.play(N(r), b, loud=loud, style=style or "legato")
            elif pattern == "root":
                self.play([N(r)] * max(1, round(b)), b / max(1, round(b)), loud=loud, style=style)
            elif pattern == "half":
                self.play([N(r), N(r)], b / 2, loud=loud, style=style)
            elif pattern == "root-fifth":
                self.play([N(r), N(fifth - 12 if fifth - 12 >= 28 else fifth)], b / 2, loud=loud, style=style)
            elif pattern == "octave":
                self.play([N(r), N(r + 12)] * max(1, round(b)), b / (2 * max(1, round(b))), loud=loud, style=style)
            elif pattern == "eighths":
                self.play([N(r)] * max(1, round(b * 2)), b / max(1, round(b * 2)), loud=loud, style=style)
            elif pattern == "disco":
                self.play([N(r), N(r + 12)] * max(1, round(b)), b / (2 * max(1, round(b))), loud=loud,
                          style=style or "staccato")
            elif pattern == "walking":
                approach = nxt - 1 if nxt > r else nxt + 1
                line = [r, third, fifth, approach][:max(1, round(b))]
                self.play([N(k) for k in line], b / len(line), loud=loud, style=style)
            elif pattern == "reggae":
                self.rest(b / 4).play([N(r), N(r)], b / 8, loud=loud).play(N(fifth), b / 4, loud=loud) \
                    .play(N(r), b / 4, loud=loud)
        return self

    # ----- drums
    def _grid(self, drum: str, pat: str, step: float, offset: float):
        if not self._probe.synth_tabla and drum.lower() not in DRUMS:
            raise MusicError(f"unknown drum {drum!r}.{_hint(drum, DRUMS)} Names: kick, snare, hihat, "
                             "open_hat, clap, crash, ride, tom_hi, tom_lo, rim, shaker, cowbell ...")
        spec = drum + ("" if step == 0.25 else f"/{_beats(step)}") + (f"@{_beats(offset)}" if offset else "")
        try:
            T.parse_grid(self._probe, spec, pat, None)
        except TonicError as e:
            raise _clean(e) from None
        return spec

    def _need_drums(self, what):
        if not self._probe.drums:
            raise MusicError(f"{what}() needs a drum kit (song.drums()) or tabla, {self.name} is melodic")

    def beat(self, step: float = 0.25, repeat: int = 1, **patterns: str):
        """Step patterns, one character per step (16th notes by default):
          x hit   X accent   o ghost (soft)   - or . silence
        drums.beat(kick="x---x---x---x---", snare="----x-------x---", hihat="x-x-x-x-x-x-x-x-", repeat=4)
        All patterns start together, where this part is now; the next call starts after the longest."""
        self._need_drums("beat")
        if not patterns:
            raise MusicError("give at least one pattern, e.g. kick='x---x---'")
        sec = self.song._sec()
        at = sec.cursor.get(self.name, 0.0)
        longest = 0.0
        for drum, pat in patterns.items():
            pat = str(pat).replace(" ", "").replace("|", "") * int(repeat)
            sec.grids.append((self.name, self._grid(drum, pat, float(step), at), pat))
            longest = max(longest, len(pat) * float(step))
        sec.cursor[self.name] = at + longest
        return self

    def groove(self, style: str = "rock", bars: int | None = None, *, fill: str | None = None):
        """A ready-made one-bar drum groove, repeated. bars=None fills the whole section.
        drums.groove("rock", bars=4, fill="toms")   3 bars of rock + 1 bar tom fill
        drums.groove("rock", bars=3).fill("snare", beats=4)
        Styles: see GROOVES (rock, pop, funk, disco, house, hiphop, trap, lofi, reggae, bossa_nova, jazz ...)."""
        self._need_drums("groove")
        if style not in GROOVES:
            raise MusicError(f"unknown groove {style!r}.{_hint(style, GROOVES)} Styles: {', '.join(GROOVES)}")
        step, pats = GROOVES[style][0], GROOVES[style][1]
        sec = self.song._sec()
        at = sec.cursor.get(self.name, 0.0)
        if bars is None:
            if fill:
                raise MusicError("groove(fill=...) needs bars=, so Tonic knows where the fill goes")
            for drum, pat in pats.items():
                self._grid(drum, pat, step, at)
                sec.auto.append((self.name, drum, step, pat, at))
            sec.cursor[self.name] = at
            return self
        n = int(bars) - (1 if fill else 0)
        if n > 0:
            self.beat(step=step, repeat=n, **pats)
        if fill:
            self.fill(fill, beats=self.song._bar)
        return self

    def fill(self, kind: str = "toms", beats: float = 1):
        """A drum fill at this point, `beats` long: toms (rolling down the toms), snare (16ths getting louder),
        rock (snare then toms), build (8ths then 16ths, rising), crash (one crash + kick, then space).
        Start the next section with drums.fill("crash", beats=0.25) or a groove to land the fill."""
        self._need_drums("fill")
        n = max(1, round(float(beats) * 4))
        toms = ["tom_hi", "tom_himid", "tom_lomid", "tom_lo", "tom_floor_hi", "tom_floor_lo"]
        pats: dict[str, list[str]] = {}

        def put(d, i, c):
            pats.setdefault(d, ["-"] * n)[i] = c

        for i in range(n):
            level = "o" if i < n / 3 else "x" if i < 2 * n / 3 else "X"
            if kind == "toms":
                put(toms[min(len(toms) - 1, i * len(toms) // n)], i, "x" if i < n - 1 else "X")
            elif kind == "snare":
                put("snare", i, level)
            elif kind == "rock":
                put("snare" if i < n / 2 else toms[min(5, (i - n // 2) * 6 // max(1, n - n // 2))], i, "x")
            elif kind == "build":
                if i < n / 2 and i % 2:
                    continue
                put("snare", i, level)
            elif kind == "crash":
                if i == 0:
                    put("crash", 0, "X")
                    put("kick", 0, "X")
            else:
                raise MusicError(f"fill is one of toms, snare, rock, build, crash.{_hint(kind, ['toms', 'snare', 'rock', 'build', 'crash'])}")
        sec = self.song._sec()
        at = sec.cursor.get(self.name, 0.0)
        self.beat(step=float(beats) / n, **{d: "".join(p) for d, p in pats.items()})
        sec.cursor[self.name] = at + float(beats)
        return self

    def roll(self, drum: str = "snare", beats: float = 2, *, start="p", end="f", speed: float = 0.125):
        """A drum roll that grows from `start` to `end` loudness: drums.roll("snare", beats=4)."""
        self._need_drums("roll")
        n = max(2, round(float(beats) / speed))
        a, z = int(_loud_mod(start)[1:]), int(_loud_mod(end)[1:])
        step = _beats(float(beats) / n)
        return self._add([f"{drum}/{step}!{round(a + (z - a) * i / (n - 1))}" for i in range(n)])

    def fade(self, start: float, end: float):
        """Inside a section: fade this instrument from start to end (0..1)."""
        self.song._sec().cues.append(f"cue {self.name} fade {float(start):g} -> {float(end):g}")
        return self

    # ----- riyaz generators (need taal / raga on the Song)
    def _gen(self, kind: str, cycles, opt: str | None = None):
        sec = self.song._sec()
        if self.name in sec.lines:
            raise MusicError(f"{self.name} already plays notes in section {sec.name!r}; "
                             f"put the generated {kind} in its own section or instrument")
        head = "\n".join(self.song._head)
        if kind in ("theka", "tihai", "lehra", "strum") and "\ntaal " not in head:
            raise MusicError(f"{kind}() needs a taal: Song(..., taal='teental')")
        if kind in ("lehra", "strum") and "\nraga " not in head:
            raise MusicError(f"{kind}() needs a raga: Song(..., raga='yaman')")
        is_drum_gen = kind in ("theka", "tihai")
        if is_drum_gen != bool(self._probe.drums):
            raise MusicError(f"{kind}() belongs on a {'tabla/drums' if is_drum_gen else 'melodic'} instrument")
        item = kind + (f":{opt}" if opt else "") + (f"*{int(cycles)}" if cycles else "")
        sec.gens.setdefault(self.name, []).append(item)
        return self

    def theka(self, cycles: int | None = None, speed: str = "thah"):
        """The taal's theka; speed is thah, dugun, tigun or chaugun. No cycles = fill the section."""
        if speed not in R.LAYAKARI:
            raise MusicError(f"speed must be one of {', '.join(R.LAYAKARI)}")
        return self._gen("theka", cycles, None if speed == "thah" else speed)

    def tihai(self):
        """One avart ending in a tihai whose last dha lands on the next sam."""
        return self._gen("tihai", None)

    def drone(self, cycles: int | None = None):
        """Tanpura drone (Pa/Ma/Ni - Sa - Sa - low Sa)."""
        return self._gen("drone", cycles)

    def lehra(self, cycles: int | None = None):
        """A repeating lehra/nagma from the raga, fitted to the taal."""
        return self._gen("lehra", cycles)



# --------------------------------------------------------------------------- CLI hook

def run_script(path: str, args) -> int:
    """`tonic render song.py` / `tonic check song.py`: run the script, render if it did not."""
    Song._cli = {k: getattr(args, k, None) for k in ("out", "master", "section", "video", "stems",
                                                       "no_mp3", "midi_only", "rate", "bits", "flac")}
    Song._cli["check"] = args.cmd == "check"
    Song._rendered = False
    Song._last = None
    sys.path.insert(0, os.path.dirname(path))
    try:
        runpy.run_path(path, run_name="__main__")
        if not Song._rendered:
            if Song._last is None:
                raise MusicError("the script made no Song")
            Song._last.render()
    except MusicError as e:
        line = next((f.lineno for f in reversed(traceback.extract_tb(e.__traceback__))
                     if os.path.abspath(f.filename) == os.path.abspath(path)), None)
        where = f" ({os.path.basename(path)} line {line})" if line else ""
        print(f"tonic: {e}{where}", file=sys.stderr)
        return 1
    return 0
