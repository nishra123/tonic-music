#!/usr/bin/env python3
"""
Tonic - a small programming language for music.

    .ton source  ->  parser  ->  events  ->  Standard MIDI file
                 ->  FluidSynth + SoundFont (any instrument the font has)
                 ->  ffmpeg mastering chain  ->  24-bit WAV + 320k MP3 (+ optional MP4)

Usage:
    tonic render song.ton|song.py [-o out] [--master cinematic] [--video] [--no-mp3]
    tonic check  song.ton|song.py      # parse + print a timing summary
    tonic instruments [filter]         # built-in instrument names
    tonic setup [--orchestra|--all]    # download the sound libraries
    tonic doctor                       # check FluidSynth, ffmpeg and the sounds
"""
from __future__ import annotations

import argparse
import glob
import json
import math
import os
import random
import re
import shutil
import struct
import subprocess
import sys
import tempfile
from dataclasses import dataclass, field

from . import paths
from . import riyaz as R
from . import tabla_synth

try:
    import mido
except ImportError:  # pragma: no cover
    sys.exit("Tonic needs the 'mido' package:  pip install mido")

PPQ = 480

# --------------------------------------------------------------------------- instruments

GM = """acoustic_grand bright_piano electric_grand honky_tonk electric_piano_1 electric_piano_2
harpsichord clavinet celesta glockenspiel music_box vibraphone marimba xylophone tubular_bells
dulcimer drawbar_organ percussive_organ rock_organ church_organ reed_organ accordion harmonica
bandoneon nylon_guitar steel_guitar jazz_guitar clean_guitar muted_guitar overdrive_guitar
distortion_guitar guitar_harmonics acoustic_bass fingered_bass picked_bass fretless_bass
slap_bass_1 slap_bass_2 synth_bass_1 synth_bass_2 violin viola cello contrabass tremolo_strings
pizzicato_strings harp timpani strings slow_strings synth_strings_1 synth_strings_2 choir_aahs
voice_oohs synth_voice orchestra_hit trumpet trombone tuba muted_trumpet french_horn
brass_section synth_brass_1 synth_brass_2 soprano_sax alto_sax tenor_sax baritone_sax oboe
english_horn bassoon clarinet piccolo flute recorder pan_flute blown_bottle shakuhachi whistle
ocarina square_lead saw_lead calliope_lead chiff_lead charang_lead voice_lead fifths_lead
bass_lead new_age_pad warm_pad polysynth_pad choir_pad bowed_pad metallic_pad halo_pad
sweep_pad rain_fx soundtrack_fx crystal_fx atmosphere_fx brightness_fx goblins_fx echoes_fx
scifi_fx sitar banjo shamisen koto kalimba bagpipe fiddle shanai tinkle_bell agogo steel_drums
woodblock taiko melodic_tom synth_drum reverse_cymbal fret_noise breath_noise seashore
bird_tweet telephone helicopter applause gunshot""".split()
assert len(GM) == 128

# name -> (bank, program).  Friendly / world-music aliases on top of the 128 GM names.
INSTRUMENTS: dict[str, tuple[int, int]] = {n: (0, i) for i, n in enumerate(GM)}
ALIASES = {
    "piano": "acoustic_grand", "grand_piano": "acoustic_grand", "rhodes": "electric_piano_1",
    "epiano": "electric_piano_1", "organ": "drawbar_organ", "harmonium": "reed_organ",
    "santoor": "dulcimer", "santur": "dulcimer", "cimbalom": "dulcimer", "yangqin": "dulcimer",
    "guitar": "nylon_guitar", "acoustic_guitar": "steel_guitar", "electric_guitar": "clean_guitar",
    "bass": "fingered_bass", "upright_bass": "acoustic_bass", "double_bass": "contrabass",
    "string_ensemble": "strings", "orchestra": "strings", "choir": "choir_aahs", "voice": "voice_oohs",
    "horn": "french_horn", "brass": "brass_section", "sax": "alto_sax", "mbira": "kalimba",
    "thumb_piano": "kalimba", "shehnai": "shanai", "nadaswaram": "shanai", "suona": "shanai",
    "zurna": "shanai", "erhu": "fiddle", "sarangi": "fiddle", "bansuri": "flute", "dizi": "flute",
    "ney": "shakuhachi", "quena": "pan_flute", "duduk": "english_horn", "steelpan": "steel_drums",
    "gamelan": "tinkle_bell", "bells": "tubular_bells", "chimes": "tubular_bells",
    "sarod": "sitar", "veena": "sitar", "oud": "nylon_guitar", "bouzouki": "steel_guitar",
    "guzheng": "koto", "gayageum": "koto", "pipa": "shamisen",
    "balalaika": "shamisen", "accordion_tango": "bandoneon", "uilleann_pipes": "bagpipe",
    "didgeridoo": "bass_lead", "pad": "warm_pad", "synth_lead": "saw_lead", "bell": "tubular_bells",
}

# bank variations found in GeneralUser GS (other fonts may differ: see `tonic presets`)
INSTRUMENTS.update({
    "ukulele": (8, 24), "twelve_string": (8, 25), "hawaiian_guitar": (8, 26), "funk_guitar": (8, 28),
    "mandolin": (16, 25), "taisho_koto": (8, 107), "tin_whistle": (24, 75), "church_bells": (8, 14),
    "carillon": (9, 14), "full_orchestra": (12, 48), "woodwind_choir": (13, 48),
    "orchestra_pad": (8, 48), "solo_horn": (1, 60), "italian_accordion": (8, 21),
    "concert_bass_drum": (8, 116), "castanets_tone": (8, 115), "acid_bass": (8, 38),
    "sine_wave": (8, 80), "piano_strings": (11, 1), "bell_piano": (12, 0), "solar_wind": (11, 89),
    "windchime": (5, 124), "rain": (1, 122), "thunder": (2, 122), "wind": (3, 122),
    "stream": (4, 122), "heartbeat": (4, 126), "bubbles": (5, 122), "trumpet_2": (1, 56),
})
ALIASES.update({"vibes": "vibraphone", "uke": "ukulele", "banjo_uke": "ukulele", "bulbul_tarang": "taisho_koto",
                "irish_whistle": "tin_whistle", "penny_whistle": "tin_whistle"})

# GS drum kits (program numbers on the percussion bank)
DRUM_KITS = {"standard": 0, "room": 8, "power": 16, "electronic": 24, "808": 25, "tr808": 25, "dance": 26,
             "jazz": 32, "brush": 40, "orchestra": 48, "sfx": 56}

DRUMS = {
    "kick": 36, "bd": 36, "kick2": 35, "rim": 37, "sidestick": 37, "snare": 38, "sd": 38,
    "clap": 39, "snare2": 40, "tom_floor_lo": 41, "hat": 42, "hh": 42, "chh": 42,
    "tom_floor_hi": 43, "tom3": 43, "phat": 44, "pedal_hat": 44, "tom_lo": 45, "ohat": 46,
    "oh": 46, "tom2": 47, "tom_lomid": 47, "tom_himid": 48, "crash": 49, "tom1": 50, "tom_hi": 50,
    "ride": 51, "china": 52, "ride_bell": 53, "tamb": 54, "tambourine": 54, "splash": 55,
    "cowbell": 56, "crash2": 57, "vibraslap": 58, "ride2": 59, "bongo_hi": 60, "bongo_lo": 61,
    "conga_mute": 62, "conga_hi": 63, "conga_lo": 64, "timbale_hi": 65, "timbale_lo": 66,
    "agogo_hi": 67, "agogo_lo": 68, "cabasa": 69, "maracas": 70, "whistle_short": 71,
    "whistle_long": 72, "guiro_short": 73, "guiro_long": 74, "claves": 75, "block_hi": 76,
    "block_lo": 77, "cuica_mute": 78, "cuica_open": 79, "triangle_mute": 80, "triangle": 81,
    "shaker": 82, "jingle": 83, "bell_tree": 84, "castanets": 85, "surdo_mute": 86, "surdo": 87,
    # tabla-ish / dhol-ish mappings onto GM percussion
    "dha": 64, "dhin": 62, "na": 63, "tin": 63, "ta": 37, "ge": 61, "ke": 75, "dholak": 61,
    # plain-English names
    "hihat": 42, "closed_hat": 42, "open_hat": 46, "open_hihat": 46, "pedal_hihat": 44, "bass_drum": 36,
    "snare_drum": 38, "rimshot": 37, "handclap": 39, "cymbal": 49, "crash_cymbal": 49, "ride_cymbal": 51,
}

DYNAMICS = {"ppp": 28, "pp": 40, "p": 55, "mp": 70, "mf": 85, "f": 100, "ff": 112, "fff": 124}

CHORDS = {
    "": (0, 4, 7), "maj": (0, 4, 7), "M": (0, 4, 7), "m": (0, 3, 7), "min": (0, 3, 7),
    "5": (0, 7, 12), "6": (0, 4, 7, 9), "m6": (0, 3, 7, 9), "7": (0, 4, 7, 10),
    "maj7": (0, 4, 7, 11), "M7": (0, 4, 7, 11), "m7": (0, 3, 7, 10), "min7": (0, 3, 7, 10),
    "mmaj7": (0, 3, 7, 11), "dim": (0, 3, 6), "dim7": (0, 3, 6, 9), "m7b5": (0, 3, 6, 10),
    "aug": (0, 4, 8), "+": (0, 4, 8), "sus2": (0, 2, 7), "sus4": (0, 5, 7), "sus": (0, 5, 7),
    "7sus4": (0, 5, 7, 10), "9": (0, 4, 7, 10, 14), "maj9": (0, 4, 7, 11, 14),
    "m9": (0, 3, 7, 10, 14), "add9": (0, 4, 7, 14), "madd9": (0, 3, 7, 14), "11": (0, 4, 7, 10, 14, 17),
    "m11": (0, 3, 7, 10, 14, 17), "13": (0, 4, 7, 10, 14, 21),
}

PITCH = {"c": 0, "d": 2, "e": 4, "f": 5, "g": 7, "a": 9, "b": 11}
ACC = {"": 0, "#": 1, "x": 2, "##": 2, "b": -1, "bb": -2}

DUR_LETTERS = {"w": 4.0, "h": 2.0, "q": 1.0, "e": 0.5, "s": 0.25, "t": 0.125}

NOTE_RE = re.compile(r"^([A-Ga-g])(##|#|x|bb|b)?(-?\d)$")
CHORD_RE = re.compile(r"^([A-G])(#|b)?([A-Za-z0-9+#]*)@(-?\d)$")
MODS = r"!\d+|!down|!up|!l\d+(?:\.\d+)?|>|'|="      # velocity, strum down/up, let-ring length, accent, short, legato
SUFFIX_RE = re.compile(r"^(?P<body>[^/!>'=]+)(?:/(?P<dur>[^!>'=]+))?(?P<mods>(?:" + MODS + r")*)$")
DUR_RE = re.compile(r"^(?:(?P<let>[whqest])|(?P<num>32|16|8|4|2|1)|(?P<beats>\d+(?:\.\d+)?)b)"
                    r"(?P<dots>\.{0,2})(?P<trip>3)?$")

MASTERS = {
    # name: (ffmpeg colour filters, loudness LUFS)
    "clean": ("highpass=f=25", -14),
    "warm": ("highpass=f=30,equalizer=f=120:t=q:w=0.9:g=1.5,equalizer=f=3200:t=q:w=1.2:g=-1.2,"
             "acompressor=threshold=0.125:ratio=2:attack=25:release=250:knee=4", -14),
    "cinematic": ("highpass=f=28,equalizer=f=300:t=q:w=1.0:g=-2,equalizer=f=4500:t=q:w=1.0:g=1.2,"
                  "treble=g=2:f=10000,acompressor=threshold=0.15:ratio=1.8:attack=30:release=300:knee=6,"
                  "extrastereo=m=1.15", -14),
    "loud": ("highpass=f=32,equalizer=f=250:t=q:w=1.0:g=-1.5,treble=g=1.5:f=9000,"
             "acompressor=threshold=0.1:ratio=3.5:attack=10:release=150:knee=3", -10),
    "lofi": ("highpass=f=60,lowpass=f=9000,equalizer=f=900:t=q:w=1.0:g=1.5,"
             "acompressor=threshold=0.12:ratio=3:attack=15:release=200", -14),
}


class TonicError(Exception):
    def __init__(self, msg: str, line: int | None = None):
        super().__init__(f"line {line}: {msg}" if line else msg)


# --------------------------------------------------------------------------- data model

@dataclass
class Instrument:
    name: str
    bank: int = 0
    program: int = 0
    drums: bool = False
    vol: float = 0.8
    pan: float = 0.0
    reverb: float = 0.25
    chorus: float = 0.0
    transpose: int = 0
    gate: float = 0.92
    velocity: int = 85
    channel: int = 0
    uses_slide: bool = False
    spec: str | None = None        # what the user wrote, resolved later against libraries
    lib_hint: str | None = None    # 'lib NAME' option
    lib: str = ""                  # resolved library name
    file: str = ""                 # resolved .sf2/.sf3 or .sfz path
    kind: str = "sf2"              # 'sf2' | 'sfz'
    note: str = ""                 # resolution remark (e.g. stand-in used)
    key_range: tuple | None = None # playable notes of an .sfz instrument
    tuning: str = "pa"             # tanpura first string
    pluck: float = 1.05            # tanpura seconds per pluck
    synth_tabla: bool = False      # 'tabla' preset: synthesized, tuned to Sa
    bol_overrides: dict | None = None


@dataclass
class Note:
    start: float          # beats, relative to its line
    dur: float            # beats
    key: int
    vel: int
    gate: float
    slide_to: int | None = None


@dataclass
class Section:
    name: str
    lines: list = field(default_factory=list)      # (lineno, track, drum_or_None, text)
    cues: list = field(default_factory=list)       # (lineno, target, kind, a, b)
    tempo: float | None = None
    accelerate: tuple | None = None                # (bpm per avart, max bpm)
    cycles: int | None = None


@dataclass
class Score:
    title: str = "Untitled"
    tempo: float = 100.0
    time_num: int = 4
    time_den: int = 4
    swing: float = 0.0
    swing_unit: float = 0.5
    lets: dict = field(default_factory=dict)
    humanize: float = 0.0
    seed: int = 7
    master: str = "cinematic"
    loudness: float | None = None
    soundfont: str | None = None
    instruments: dict = field(default_factory=dict)
    sections: dict = field(default_factory=dict)
    arrange: list = field(default_factory=list)
    sa: int = 60                                   # MIDI pitch of Sa
    sa_cents: float = 0.0
    raga: str | None = None
    taal: str | None = None

    @property
    def bar(self) -> float:
        if self.taal:
            return float(R.taal(self.taal)[1])
        return self.time_num * 4.0 / self.time_den


# --------------------------------------------------------------------------- parsing

def parse_source(src: str) -> Score:
    song = Score()
    current: Section | None = None
    loose = Section("main")
    for lineno, raw in enumerate(src.splitlines(), 1):
        line = _strip_comment(raw)
        if not line:
            continue
        words = line.split()
        head = words[0].lower()

        if current is not None and line == "}":
            current = None
            continue
        if head == "section":
            m = re.match(r"^section\s+(\w+)\s*\{\s*$", line)
            if not m:
                raise TonicError("expected:  section NAME {", lineno)
            current = Section(m.group(1))
            if current.name in song.sections:
                raise TonicError(f"section '{current.name}' defined twice", lineno)
            song.sections[current.name] = current
            continue

        if head == "let":
            m = re.match(r"^let\s+(\w+)\s*=\s*(.+)$", line)
            if not m or current is not None:
                raise TonicError("expected (outside sections):  let NAME = notes...", lineno)
            song.lets[m.group(1)] = m.group(2)
            continue
        target = current if current is not None else loose
        if head == "cue":
            target.cues.append(_parse_cue(words, lineno))
            continue
        if head == "tempo" and current is not None:
            current.tempo = _tempo(words, lineno)
            continue
        if head == "accelerate" and current is not None:
            m = re.match(r"^accelerate\s+\+?(\d+(?:\.\d+)?)(?:\s+max\s+(\d+(?:\.\d+)?))?$", line)
            if not m:
                raise TonicError("expected:  accelerate 4 max 180   (BPM added every avart)", lineno)
            current.accelerate = (float(m.group(1)), float(m.group(2) or 999))
            continue
        if head == "cycles" and current is not None:
            current.cycles = int(_num(words, 1, lineno))
            continue

        if ":" in line and head not in ("title", "instrument", "soundfont"):
            left, right = line.split(":", 1)
            lw = left.split()
            if len(lw) == 1:
                target.lines.append((lineno, lw[0], None, right.strip()))
                continue
            if len(lw) == 2:  # drum grid:  drums kick: x---x---
                target.lines.append((lineno, lw[0], lw[1], right.strip()))
                continue
            raise TonicError(f"cannot read '{left}:'", lineno)

        if current is not None:
            raise TonicError(f"unexpected '{line}' inside section {current.name}", lineno)

        if head == "title":
            m = re.match(r'^title\s+"(.*)"\s*$', line)
            song.title = m.group(1) if m else " ".join(words[1:])
        elif head == "tempo":
            song.tempo = _tempo(words, lineno)
        elif head == "sa":
            m = re.match(r"^sa\s+([A-Ga-g](?:#|b)?)(-?\d)?(?:\s+([+-]\d+(?:\.\d+)?))?$", line)
            if not m:
                raise TonicError("expected:  sa C#   or  sa C#3 +12   (cents optional)", lineno)
            song.sa = parse_pitch(m.group(1) + (m.group(2) or "4"))
            song.sa_cents = float(m.group(3) or 0)
            if abs(song.sa_cents) > 100:
                raise TonicError("sa fine tuning is limited to +-100 cents", lineno)
        elif head == "raga":
            try:
                song.raga = R.raga(words[1])[0]
            except (KeyError, IndexError):
                raise TonicError(f"unknown raga. Known: {', '.join(R.RAGAS)}", lineno)
        elif head == "taal":
            try:
                song.taal = R.taal(words[1])[0]
            except (KeyError, IndexError):
                raise TonicError(f"unknown taal. Known: {', '.join(R.TAALS)}", lineno)
            song.time_num, song.time_den = R.taal(song.taal)[1], 4
        elif head == "time":
            m = re.match(r"^(\d+)/(\d+)$", words[1] if len(words) > 1 else "")
            if not m:
                raise TonicError("expected:  time 4/4", lineno)
            song.time_num, song.time_den = int(m.group(1)), int(m.group(2))
        elif head == "swing":
            song.swing = _num(words, 1, lineno)
            if len(words) > 2:
                if words[2] not in ("8", "16"):
                    raise TonicError("swing unit must be 8 or 16", lineno)
                song.swing_unit = 4.0 / int(words[2])
        elif head == "humanize":
            song.humanize = _num(words, 1, lineno)
        elif head == "seed":
            song.seed = int(_num(words, 1, lineno))
        elif head == "master":
            if len(words) < 2 or words[1] not in MASTERS:
                raise TonicError(f"master must be one of: {', '.join(MASTERS)}", lineno)
            song.master = words[1]
        elif head == "loudness":
            song.loudness = _num(words, 1, lineno)
        elif head == "soundfont":
            m = re.match(r'^soundfont\s+"(.*)"\s*$', line)
            song.soundfont = m.group(1) if m else words[1]
        elif head == "instrument":
            inst = _parse_instrument(words, lineno)
            song.instruments[inst.name] = inst
        elif head == "arrange":
            for w in words[1:]:
                m = re.match(r"^(\w+)(?:\*(\d+))?$", w)
                if not m:
                    raise TonicError(f"bad arrange item '{w}'", lineno)
                song.arrange += [(lineno, m.group(1))] * int(m.group(2) or 1)
        elif head == "key":
            pass  # informational
        else:
            raise TonicError(f"unknown statement '{words[0]}'", lineno)

    if current is not None:
        raise TonicError(f"section '{current.name}' is missing its closing }}")
    if loose.lines or loose.cues:
        if song.sections:
            raise TonicError("track lines outside a section are only allowed when there are no sections")
        song.sections["main"] = loose
    if not song.arrange:
        song.arrange = [(None, n) for n in song.sections]
    for ln, name in song.arrange:
        if name not in song.sections:
            raise TonicError(f"arrange uses unknown section '{name}'", ln)
    if not song.instruments:
        raise TonicError("no instruments declared (e.g.  instrument lead flute)")
    return song


def _strip_comment(raw: str) -> str:
    # '#' starts a comment only when it is at line start or follows whitespace
    out = re.split(r"(?:^|\s)#", raw, maxsplit=1)[0]
    return out.strip()


def _tempo(words, lineno) -> float:
    if len(words) > 1 and words[1].lower() in R.LAYA:
        return float(R.LAYA[words[1].lower()])
    try:
        return float(words[1])
    except (IndexError, ValueError):
        raise TonicError(f"tempo needs a BPM or a laya ({', '.join(R.LAYA)})", lineno)


def _num(words, i, lineno) -> float:
    try:
        return float(words[i])
    except (IndexError, ValueError):
        raise TonicError(f"'{words[0]}' needs a number", lineno)


def _parse_cue(words, lineno):
    # cue tempo 90 -> 110 | cue <track|all> fade 0.2 -> 1
    if len(words) >= 5 and words[1] == "tempo" and words[3] == "->":
        return (lineno, "tempo", "tempo", float(words[2]), float(words[4]))
    if len(words) >= 6 and words[2] == "fade" and words[4] == "->":
        return (lineno, words[1], "fade", float(words[3]), float(words[5]))
    raise TonicError("cue must be  'cue tempo A -> B'  or  'cue TRACK fade A -> B'", lineno)


def resolve_preset(word: str) -> tuple[int, int] | None:
    w = word.lower()
    w = ALIASES.get(w, w)
    return INSTRUMENTS.get(w)


def _parse_instrument(words, lineno) -> Instrument:
    if len(words) < 3:
        raise TonicError("expected:  instrument NAME PRESET [options]", lineno)
    inst = Instrument(words[1])
    rest = words[2:]
    preset = rest[0].lower()
    i = 1
    if preset.startswith("drums") or preset == "tabla":
        inst.drums = True
        inst.synth_tabla = preset == "tabla"
        kit = preset.split(":", 1)[1] if ":" in preset else "standard"
        if kit not in DRUM_KITS:
            raise TonicError(f"unknown drum kit '{kit}'. Kits: {', '.join(DRUM_KITS)}", lineno)
        inst.bank, inst.program = 128, DRUM_KITS[kit]
        inst.reverb = 0.15
    elif preset in ("program", "bank"):
        i = 0
    else:
        inst.spec = preset
    opts = rest[i:]
    if len(opts) % 2:
        raise TonicError("instrument options come in pairs, e.g.  vol 0.7 pan -0.2", lineno)
    for k, v in zip(opts[::2], opts[1::2]):
        k = k.lower()
        try:
            if k == "program":
                inst.program = int(v)
            elif k == "bank":
                inst.bank = int(v)
            elif k in ("vol", "volume"):
                inst.vol = float(v)
            elif k == "pan":
                inst.pan = float(v)
            elif k == "reverb":
                inst.reverb = float(v)
            elif k == "chorus":
                inst.chorus = float(v)
            elif k == "octave":
                inst.transpose += 12 * int(v)
            elif k == "transpose":
                inst.transpose += int(v)
            elif k == "gate":
                inst.gate = float(v)
            elif k in ("velocity", "vel"):
                inst.velocity = DYNAMICS.get(v, None) or int(v)
            elif k in ("lib", "from"):
                inst.lib_hint = v.lower()
            elif k == "tuning":
                if v.lower() not in R.TANPURA_TUNING:
                    raise TonicError(f"tuning must be one of {', '.join(R.TANPURA_TUNING)}", lineno)
                inst.tuning = v.lower()
            elif k == "pluck":
                inst.pluck = float(v)
            else:
                raise TonicError(f"unknown instrument option '{k}'", lineno)
        except ValueError:
            raise TonicError(f"bad value '{v}' for {k}", lineno)
    return inst


def _assign_channels(song: Score):
    melodic = [ins for ins in song.instruments.values() if not ins.drums]
    drums = [ins for ins in song.instruments.values() if ins.drums]
    chans = [c for c in range(16) if c != 9]
    if len(melodic) > len(chans):
        raise TonicError(f"{len(melodic)} melodic instruments declared; MIDI allows 15 (+ drums)")
    for ins, ch in zip(melodic, chans):
        ins.channel = ch
    kits = {d.program for d in drums}
    if len(kits) > 1:
        raise TonicError("all drum instruments must use the same kit (they share MIDI channel 10)")
    for d in drums:
        d.channel = 9


# --------------------------------------------------------------------------- line -> notes

TOKEN_RE = re.compile(r"\(|\)\*\d+|\)|\[|\][^\s()\[\]]*|\||[^\s()\[\]|]+")


def parse_duration(s: str, lineno) -> float:
    m = DUR_RE.match(s)
    if not m:
        raise TonicError(f"bad duration '/{s}' (use w h q e s t, 1 2 4 8 16 32, or 1.5b)", lineno)
    if m.group("let"):
        d = DUR_LETTERS[m.group("let")]
    elif m.group("num"):
        d = 4.0 / int(m.group("num"))
    else:
        d = float(m.group("beats"))
    dots = len(m.group("dots"))
    d *= (1.0, 1.5, 1.75)[dots]
    if m.group("trip"):
        d *= 2.0 / 3.0
    return d


def parse_pitch(s: str) -> int | None:
    m = NOTE_RE.match(s)
    if not m:
        return None
    return 12 * (int(m.group(3)) + 1) + PITCH[m.group(1).lower()] + ACC[m.group(2) or ""]


class LineParser:
    """Turns one track line like  'D4/e F4 (A4 G4)*2 [D3 A3]/h !100'  into Notes."""

    def __init__(self, inst: Instrument, lineno: int, sa: int = 60):
        self.inst = inst
        self.sa = sa
        self.lineno = lineno
        self.dur = 1.0
        self.vel = inst.velocity
        self.notes: list[Note] = []
        self.pos = 0.0

    def run(self, text: str) -> float:
        toks = TOKEN_RE.findall(text)
        items, i = self._seq(toks, 0, top=True)
        self._emit(items)
        return self.pos

    # build a tree:  ("atom", tok) | ("group", items, n) | ("chord", [tok...], suffix)
    def _seq(self, toks, i, top=False):
        items = []
        while i < len(toks):
            t = toks[i]
            if t == "|":
                i += 1
            elif t == "(":
                sub, i = self._seq(toks, i + 1)
                if i >= len(toks) or not toks[i].startswith(")"):
                    raise TonicError("missing ')'", self.lineno)
                n = int(toks[i][2:]) if toks[i].startswith(")*") else 1
                items.append(("group", sub, n))
                i += 1
            elif t.startswith(")"):
                if top:
                    raise TonicError("unexpected ')'", self.lineno)
                return items, i
            elif t == "[":
                j = i + 1
                body = []
                while j < len(toks) and not toks[j].startswith("]"):
                    if toks[j] in ("[", "(") or toks[j].startswith(")"):
                        raise TonicError("only notes may go inside [ ]", self.lineno)
                    body.append(toks[j])
                    j += 1
                if j >= len(toks):
                    raise TonicError("missing ']'", self.lineno)
                items.append(("chord", body, toks[j][1:]))
                i = j + 1
            elif t.startswith("]"):
                raise TonicError("unexpected ']'", self.lineno)
            else:
                items.append(("atom", t))
                i += 1
        if not top:
            raise TonicError("missing ')'", self.lineno)
        return items, i

    def _emit(self, items):
        for it in items:
            if it[0] == "group":
                saved = self.dur                  # every repeat starts with the same length
                for _ in range(it[2]):
                    self.dur = saved
                    self._emit(it[1])
            elif it[0] == "chord":
                keys = []
                for tok in it[1]:
                    k = self._pitch(tok)
                    if k is None:
                        raise TonicError(f"'{tok}' is not a note (inside [ ])", self.lineno)
                    keys.append(k)
                self._play(keys, it[2], None)
            else:
                self._atom(it[1])

    def _atom(self, tok: str):
        low = tok.lower()
        if tok in DYNAMICS:                 # lowercase only: capital P is the swara Pa
            self.vel = DYNAMICS[tok]
            return
        m = SUFFIX_RE.match(tok)
        if not m:
            raise TonicError(f"cannot read '{tok}'", self.lineno)
        body = m.group("body")
        if body == "~":
            if m.group("dur"):
                self.dur = parse_duration(m.group("dur"), self.lineno)
            self.pos += self.dur
            return
        slide = None
        if "~" in body:
            a, b = body.split("~", 1)
            ka, kb = self._pitch(a), self._pitch(b)
            if ka is None or kb is None:
                raise TonicError(f"slide '{body}' must join two notes, e.g. D4~F4 or G~M", self.lineno)
            if abs(kb - ka) > 12:
                raise TonicError("slides are limited to 12 semitones", self.lineno)
            keys, slide = [ka], kb
            self.inst.uses_slide = True
        elif self.inst.drums and R.is_bol(body):
            keys = R.bol_keys(body, self.inst.bol_overrides)
        elif self.inst.drums and body.lower() in DRUMS:
            keys = [DRUMS[body.lower()]]
        elif re.match(r"^n\d+$", body):
            keys = [int(body[1:])]
        elif (k := self._pitch(body)) is not None:
            keys = [k]
        elif (cm := CHORD_RE.match(body)):
            root = 12 * (int(cm.group(4)) + 1) + PITCH[cm.group(1).lower()] + ACC[cm.group(2) or ""]
            qual = cm.group(3)
            if qual not in CHORDS:
                raise TonicError(f"unknown chord quality '{qual}' in '{body}'", self.lineno)
            keys = [root + iv for iv in CHORDS[qual]]
        else:
            hint = " (drum names only work on drum instruments)" if low in DRUMS else ""
            raise TonicError(f"'{body}' is not a note, swara, rest, chord or drum{hint}", self.lineno)
        self._play(keys, tok[len(body):], slide)

    def _pitch(self, tok: str) -> int | None:
        k = parse_pitch(tok)
        if k is not None:
            return k
        sv = R.sargam(tok)
        return None if sv is None else self.sa + sv

    def _play(self, keys, suffix: str, slide):
        m = re.match(r"^(?:/(?P<dur>[^!>'=]+))?(?P<mods>(?:" + MODS + r")*)$", suffix)
        if not m:
            raise TonicError(f"cannot read suffix '{suffix}'", self.lineno)
        if m.group("dur"):
            self.dur = parse_duration(m.group("dur"), self.lineno)
        vel, gate = self.vel, self.inst.gate
        roll, ring = 0, None
        for mod in re.findall(MODS, m.group("mods")):
            if mod in ("!down", "!up"):
                roll = 1 if mod == "!down" else -1
            elif mod.startswith("!l"):
                ring = float(mod[2:])
            elif mod == ">":
                vel += 20
            elif mod == "'":
                gate = 0.45
            elif mod == "=":
                gate = 1.0
            else:
                vel = int(mod[1:])
        vel = max(1, min(127, vel))
        tr = 0 if self.inst.drums else self.inst.transpose
        order = sorted(keys, reverse=roll < 0)
        length = ring if ring else self.dur
        for k in keys:
            if not 0 <= k + tr <= 127:
                raise TonicError(f"note out of MIDI range ({k + tr})", self.lineno)
            off = order.index(k) * 0.022 if roll else 0.0       # strum: ~13 ms per string at 100 bpm
            self.notes.append(Note(self.pos + off, max(0.05, length - off), k + tr, vel, gate,
                                   None if slide is None else slide + tr))
        self.pos += self.dur


def parse_grid(inst: Instrument, drum: str, text: str, lineno: int) -> tuple[list[Note], float]:
    step, offset = 0.25, 0.0
    if "@" in drum:                                   # kick@8b: the pattern starts 8 beats into the section
        drum, at = drum.split("@", 1)
        offset = parse_duration(at, lineno)
    if "/" in drum:
        drum, d = drum.split("/", 1)
        step = parse_duration(d, lineno)
    if drum.lower() not in DRUMS and not re.match(r"^n\d+$", drum):
        raise TonicError(f"unknown drum '{drum}'", lineno)
    key = DRUMS.get(drum.lower()) or int(drum[1:])
    notes, pos = [], offset
    for ch in text:
        if ch in " |":
            continue
        if ch in "xXo":
            vel = {"x": inst.velocity + 5, "X": 120, "o": 50}[ch]
            notes.append(Note(pos, step, key, min(127, vel), 0.9))
        elif ch not in "-.":
            raise TonicError(f"grid uses x X o - . only (found '{ch}')", lineno)
        pos += step
    return notes, pos


# --------------------------------------------------------------------------- compile -> MIDI

def compile_song(song: Score, only_section: str | None = None):
    """Returns (MidiFile, timeline summary, total seconds)."""
    rng = random.Random(song.seed)
    per_inst: dict[str, list] = {n: [] for n in song.instruments}     # (beat, msg-kind, data)
    tempo_events: list[tuple[float, float]] = [(0.0, song.tempo)]
    fades: dict[str, list] = {n: [] for n in song.instruments}
    summary = []
    cursor = 0.0
    tempo_now = song.tempo

    order = [n for _, n in song.arrange]
    if only_section:
        if only_section not in song.sections:
            raise TonicError(f"no section '{only_section}'")
        order = [only_section]

    for name in order:
        sec = song.sections[name]
        built: dict[str, list[Note]] = {}
        lengths = []
        track_pos: dict[str, float] = {}
        gen_lines = []
        for lineno, track, drum, text in sec.lines:
            text = _expand(text, song.lets, lineno)
            if track not in song.instruments:
                raise TonicError(f"unknown instrument '{track}'", lineno)
            inst = song.instruments[track]
            if drum is None and R.is_generator_line(text):
                gen_lines.append((lineno, track, text))
                continue
            if drum is not None:
                if not inst.drums:
                    raise TonicError(f"'{track} {drum}:' grids need a drums instrument", lineno)
                notes, ln = parse_grid(inst, drum, text, lineno)
                built.setdefault(track, []).extend(notes)
                lengths.append(ln)
            else:
                lp = LineParser(inst, lineno, song.sa)
                ln = lp.run(text)
                off = track_pos.get(track, 0.0)          # repeated lines of a track continue
                for n in lp.notes:
                    n.start += off
                built.setdefault(track, []).extend(lp.notes)
                track_pos[track] = off + ln
                lengths.append(off + ln)
        sec_bpm = sec.tempo if sec.tempo is not None else tempo_now
        if gen_lines:
            lengths += _generate(song, sec, gen_lines, lengths, built, sec_bpm)
        length = max(lengths, default=0.0)
        if length > 0:
            length = math.ceil(length / song.bar - 1e-9) * song.bar

        if sec.tempo is not None:
            tempo_now = sec.tempo
            tempo_events.append((cursor, tempo_now))
        if sec.accelerate:
            inc, top = sec.accelerate
            for k in range(1, int(round(length / song.bar))):
                tempo_now = min(top, tempo_now + inc)
                tempo_events.append((cursor + k * song.bar, tempo_now))
        for lineno, target, kind, a, b in sec.cues:
            if kind == "tempo":
                steps = max(1, int(length))
                for s in range(steps + 1):
                    tempo_events.append((cursor + length * s / steps, a + (b - a) * s / steps))
                tempo_now = b
            else:
                targets = list(song.instruments) if target == "all" else [target]
                for t in targets:
                    if t not in song.instruments:
                        raise TonicError(f"cue targets unknown instrument '{t}'", lineno)
                    fades[t].append((cursor, cursor + length, a, b))

        for track, notes in built.items():
            for n in notes:
                start = n.start
                if song.swing:
                    q = start / song.swing_unit
                    if abs(q - round(q)) < 1e-6 and round(q) % 2 == 1:
                        start += song.swing * song.swing_unit / 3.0
                vel = n.vel
                if song.humanize:
                    start += rng.uniform(-1, 1) * song.humanize * 0.02
                    vel = int(max(1, min(127, vel + rng.uniform(-1, 1) * song.humanize * 14)))
                start = max(0.0, start)
                per_inst[track].append((cursor + start, n.dur * n.gate, n.key, vel, n.slide_to, n.dur))
        summary.append((name, cursor, length, tempo_now))
        cursor += length

    end_beat = cursor
    tail_beats = 3.0 * tempo_now / 60.0
    if song.raga:
        _, _, _, allowed = R.raga(song.raga)
        for name, inst in song.instruments.items():
            if inst.drums:
                continue
            stray = sorted({(k - inst.transpose - song.sa) % 12 for _, _, k, *_ in per_inst[name]} - allowed)
            if stray:
                print(f"  note: {name} uses swaras outside raga {song.raga}: "
                      f"{', '.join(R.SWARA_NAME[x] for x in stray)}", file=sys.stderr)
    for name, inst in song.instruments.items():
        if inst.key_range:
            lo, hi = inst.key_range
            bad = sorted({k for _, _, k, *_ in per_inst[name] if not lo <= k <= hi})
            if bad:
                nm = lambda k: "C C# D D# E F F# G G# A A# B".split()[k % 12] + str(k // 12 - 1)
                print(f"  warning: {name} has notes outside its samples ({nm(lo)}-{nm(hi)}): "
                      f"{', '.join(nm(k) for k in bad[:8])} - they will be silent", file=sys.stderr)

    mid = mido.MidiFile(type=1, ticks_per_beat=PPQ)
    cond = mido.MidiTrack()
    mid.tracks.append(cond)
    cond_events = [(0, mido.MetaMessage("track_name", name=song.title)),
                   (0, mido.MetaMessage("time_signature", numerator=song.time_num,
                                        denominator=song.time_den))]
    seen = {}
    for beat, bpm in tempo_events:
        seen[round(beat * PPQ)] = bpm
    for tick, bpm in sorted(seen.items()):
        cond_events.append((tick, mido.MetaMessage("set_tempo", tempo=mido.bpm2tempo(bpm))))
    _write_track(cond, cond_events, round((end_beat + tail_beats) * PPQ))

    for name, inst in song.instruments.items():
        tr = mido.MidiTrack()
        mid.tracks.append(tr)
        ch = inst.channel
        ev = [(0, mido.MetaMessage("track_name", name=name))]
        cc = lambda c, v, t=0: ev.append((t, mido.Message("control_change", channel=ch, control=c,
                                                          value=int(max(0, min(127, v))))))
        if inst.drums:
            cc(0, 0)  # drum bank handled by channel 10; program picks the GS kit
        else:
            cc(0, inst.bank)
            cc(32, 0)
        ev.append((0, mido.Message("program_change", channel=ch, program=inst.program)))
        cc(7, round(inst.vol * 127))
        cc(10, round(64 + inst.pan * 63))
        cc(91, round(inst.reverb * 127))
        cc(93, round(inst.chorus * 127))
        cc(11, 127)
        if inst.uses_slide:
            for c, v in ((101, 0), (100, 0), (6, 12), (38, 0), (101, 127), (100, 127)):
                cc(c, v)
        if song.sa_cents and not inst.drums:     # RPN 1: channel fine tuning
            v = max(0, min(16383, 8192 + round(song.sa_cents / 100.0 * 8192)))
            for c, val in ((101, 0), (100, 1), (6, v >> 7), (38, v & 127), (101, 127), (100, 127)):
                cc(c, val)
        for (b0, b1, a, b) in fades[name]:
            steps = max(2, int((b1 - b0) * 8))
            for s in range(steps + 1):
                cc(11, round((a + (b - a) * s / steps) * 127), round((b0 + (b1 - b0) * s / steps) * PPQ))
        for beat, sounding, key, vel, slide_to, full in per_inst[name]:
            t_on = round(beat * PPQ)
            t_off = max(t_on + 1, round((beat + sounding) * PPQ))
            ev.append((t_on, mido.Message("note_on", channel=ch, note=key, velocity=vel)))
            ev.append((t_off, mido.Message("note_off", channel=ch, note=key, velocity=0)))
            if slide_to is not None:
                semis = slide_to - key
                s0, s1 = beat + full * 0.25, beat + full * 0.7
                steps = max(4, int((s1 - s0) * 32))
                for s in range(steps + 1):
                    f = s / steps
                    f = f * f * (3 - 2 * f)  # smooth glide
                    val = int(max(-8192, min(8191, semis / 12.0 * 8191 * f)))
                    ev.append((round((s0 + (s1 - s0) * s / steps) * PPQ),
                               mido.Message("pitchwheel", channel=ch, pitch=val)))
                ev.append((t_off + 1, mido.Message("pitchwheel", channel=ch, pitch=0)))
        _write_track(tr, ev, round((end_beat + tail_beats) * PPQ))

    seconds = _beats_to_seconds(sorted(seen.items()), end_beat + tail_beats)
    return mid, summary, seconds


def _generate(song: Score, sec: Section, gen_lines, lengths, built, bpm) -> list[float]:
    """Expand riyaz generator lines (theka, tihai, drone, lehra, strum) into notes; returns their lengths."""
    avart = song.bar
    parsed = []
    fixed = 0.0
    for lineno, track, text in gen_lines:
        items, pos = [], 0.0
        for tok in text.split():
            m = R.GEN_ITEM.match(tok)
            kind, opt, n = m.group(1), m.group(2), m.group(3)
            needs_taal = kind in ("theka", "tihai", "lehra", "strum")
            if needs_taal and not song.taal:
                raise TonicError(f"'{kind}' needs a taal (e.g.  taal teental)", lineno)
            if kind in ("lehra", "strum") and not song.raga:
                raise TonicError(f"'{kind}' needs a raga (e.g.  raga yaman)", lineno)
            if kind == "tihai" and n:
                raise TonicError("tihai is one avart; write it once", lineno)
            count = 1 if kind == "tihai" else (int(n) if n else None)
            items.append((kind, opt, count))
            if count is not None:
                pos += count * avart
        parsed.append((lineno, track, items))
        fixed = max(fixed, pos)
    target = max(max(lengths, default=0.0), fixed, (sec.cycles or 0) * avart)
    if target <= 0:
        target = 4 * avart
    out = []
    for lineno, track, items in parsed:
        inst = song.instruments[track]
        pos = 0.0
        n_fill = sum(1 for _, _, c in items if c is None)
        rest = max(0.0, target - sum(c * avart for _, _, c in items if c is not None))
        for kind, opt, count in items:
            if count is None:
                cycles = rest / n_fill / avart
                count = max(0, int(cycles + 1e-9)) if kind != "drone" else cycles
            try:
                if kind == "theka":
                    lk = R.LAYAKARI.get(opt or "thah")
                    if lk is None:
                        raise TonicError(f"layakari must be one of {', '.join(R.LAYAKARI)}", lineno)
                    ev, ln = R.theka(song.taal, int(count), lk, inst.bol_overrides, base_vel=inst.velocity)
                elif kind == "tihai":
                    ev, ln = R.tihai(song.taal, inst.bol_overrides, base_vel=inst.velocity + 4)
                elif kind == "drone":
                    ev, ln = R.tanpura(count * avart, bpm, inst.tuning, inst.pluck, inst.velocity - 7)
                elif kind == "lehra":
                    ev, ln = R.lehra(song.raga, song.taal, int(count), inst.velocity - 5)
                else:
                    ev, ln = R.strum(song.raga, song.taal, int(count), bpm, inst.velocity - 23)
            except ValueError as e:
                raise TonicError(str(e), lineno)
            if (kind in ("theka", "tihai")) != inst.drums:
                raise TonicError(f"'{kind}' belongs on a "
                                 f"{'drums/tabla' if kind in ('theka', 'tihai') else 'melodic'} instrument", lineno)
            for start, dur, keys, vel, gate in ev:
                for k in keys:
                    key = k if inst.drums else song.sa + k + inst.transpose
                    if not 0 <= key <= 127:
                        raise TonicError(f"{kind} note out of MIDI range ({key})", lineno)
                    built.setdefault(track, []).append(Note(pos + start, dur, key, vel, gate))
            pos += ln
        out.append(pos)
    return out


def _expand(text, lets, lineno, depth=0):
    if depth > 8:
        raise TonicError("let variables nest too deeply", lineno)
    def sub(m):
        if m.group(1) not in lets:
            raise TonicError(f"unknown variable ${m.group(1)}", lineno)
        return "(" + _expand(lets[m.group(1)], lets, lineno, depth + 1) + ")"
    return re.sub(r"\$(\w+)", sub, text)


def _write_track(track, events, end_tick):
    # note_off before note_on on the same tick; stable otherwise
    prio = lambda m: 0 if m.type == "note_off" else (2 if m.type == "note_on" else 1)
    events = sorted(events, key=lambda e: (e[0], prio(e[1])))
    last = 0
    for tick, msg in events:
        track.append(msg.copy(time=tick - last))
        last = tick
    track.append(mido.MetaMessage("end_of_track", time=max(0, end_tick - last)))


def _beats_to_seconds(tempo_map, beats):
    total, prev_tick, bpm = 0.0, 0, tempo_map[0][1]
    end_tick = beats * PPQ
    for tick, b in tempo_map:
        if tick > end_tick:
            break
        total += (tick - prev_tick) / PPQ * 60.0 / bpm
        prev_tick, bpm = tick, b
    total += (end_tick - prev_tick) / PPQ * 60.0 / bpm
    return total


# --------------------------------------------------------------------------- sound libraries

# Friendly names for the VSCO 2 CE orchestral SFZ instruments
VSCO_NAMES = {
    "violins": "ViolinEnsSusVib", "violin": "ViolinEnsSusVib", "violin_section": "ViolinEnsSusVib",
    "violas": "ViolaEnsSusVib", "viola": "ViolaEnsSusVib", "celli": "CelloEnsSusVib",
    "cello": "CelloEnsSusVib", "cellos": "CelloEnsSusVib", "violins_pizz": "ViolinEnsPizz",
    "pizzicato": "ViolinEnsPizz", "horn": "FHornSus", "french_horn": "FHornSus", "horns": "FHornSus",
    "trumpet": "TrumpetSus", "trombone": "TromboneSus", "tuba": "TubaSus", "flute": "FluteSusVib",
    "oboe": "OboeSusVib", "bassoon": "BassoonSus", "timpani": "Timpani", "harp": "Harp",
    "clarinet": "ClarinetSus", "contrabass": "ContrabassSusVB", "double_bass": "ContrabassSusVB",
}
# GM names that are only stand-ins: prefer a real preset from any installed library if one exists
STAND_INS = {
    "oud": ["oud"], "erhu": ["erhu", "er_hu"], "sarangi": ["sarangi", "erhu", "er_hu"],
    "santoor": ["santoor", "santur"], "santur": ["santur", "santoor"], "cimbalom": ["cimbalon", "cimbalom"],
    "shehnai": ["shehnai", "shenai"], "bansuri": ["bansuri", "suling", "ney_flute"],
    "ney": ["ney_flute", "ney"], "duduk": ["duduk", "mizmars"], "didgeridoo": ["didjeridu_1", "didjeridu"],
    "tanpura": ["tamburas", "tanpura"], "tambura": ["tamburas"], "mbira": ["mbira"],
    "gamelan": ["gamelan", "bonang"], "sitar": ["sitar", "mod_sitars"],
    "suling": ["suling"], "psaltery": ["psaltry"], "jews_harp": ["jews_harp_a"],
    "irish_harp": ["irish_harp"], "singing_bowl": ["tibetn_bowl"], "log_drum": ["log_drum"],
}
ALIASES.update({"tanpura": "sitar", "tambura": "sitar", "swarmandal": "harp", "suling": "flute",
                "psaltery": "dulcimer", "jews_harp": "fiddle", "irish_harp": "harp",
                "singing_bowl": "tubular_bells", "log_drum": "woodblock"})
GENERALUSER_ONLY = {n for n, (b, _) in INSTRUMENTS.items() if b != 0}

# Per-instrument library choice from an earshot shoot-out (2026-12-09): the same phrase rendered in
# GeneralUser GS and MuseScore General, scored by CLAP match z + 3 x p_real. GeneralUser won or tied
# on most solo instruments; MuseScore won clearly on these GM programs.
BEST_LIB = {48: "musescore", 52: "musescore", 60: "musescore", 65: "musescore",
            108: "musescore", 15: "musescore"}


def norm(s: str) -> str:
    return re.sub(r"[^a-z0-9]", "", s.lower())


@dataclass
class Library:
    name: str
    kind: str                                   # 'sf2' | 'sfz'
    files: list = field(default_factory=list)
    presets: dict = field(default_factory=dict) # norm(name) -> (file, bank, prog, display) | (sfz, display)


def discover_libraries(song: Score | None, src_dir: str = "."):
    libs: dict[str, Library] = {}

    def add_sf(name, path):
        lib = libs.setdefault(name, Library(name, "sf2"))
        lib.files.append(path)
        for bank, prog, disp in sf2_presets(path):
            lib.presets.setdefault(norm(disp), (path, bank, prog, disp))

    if song and song.soundfont:
        p = song.soundfont if os.path.isabs(song.soundfont) else os.path.join(src_dir, song.soundfont)
        if not os.path.exists(p):
            raise TonicError(f"soundfont not found: {p}")
        add_sf("song", p)
    if os.environ.get("TONIC_SOUNDFONT") and os.path.exists(os.environ["TONIC_SOUNDFONT"]):
        add_sf("env", os.environ["TONIC_SOUNDFONT"])
    found = set()                              # a library found in an earlier folder wins
    for root in paths.soundfont_dirs():
        _scan_root(root, libs, found, add_sf)
    if not any(l.kind == "sf2" for l in libs.values()):
        raise TonicError("No sounds installed yet. Run:  tonic setup   (or set TONIC_SOUNDFONT to an .sf2 file)")
    for pref in ("song", "env", "generaluser", "musescore"):
        if pref in libs:
            return libs, pref
    return libs, next(n for n, l in libs.items() if l.kind == "sf2")


def _scan_root(root, libs, found, add_sf):
    for d in sorted(glob.glob(os.path.join(root, "*"))):
        if not os.path.isdir(d):
            continue
        name = os.path.basename(d).lower()
        sfz = sorted(glob.glob(os.path.join(d, "*.sfz")))
        sf2 = glob.glob(os.path.join(d, "*.sf[23]"))
        if name in found or not (sfz or sf2):
            continue
        found.add(name)
        if sfz:
            lib = libs.setdefault(name, Library(name, "sfz", files=sfz))
            for f in sfz:
                stem = os.path.splitext(os.path.basename(f))[0]
                lib.presets[norm(stem)] = (f, stem)
            if name == "vsco":
                for k, stem in VSCO_NAMES.items():
                    f = os.path.join(d, stem + ".sfz")
                    if os.path.exists(f):
                        lib.presets.setdefault(norm(k), (f, stem))
        # playable 'Presets' files before raw 'Instruments' files
        for f in sorted(sf2, key=lambda x: ("preset" not in x.lower(), x)):
            add_sf(name, f)
    for f in sorted(glob.glob(os.path.join(root, "*.sf[23]"))):   # loose SoundFont files
        n = norm(os.path.splitext(os.path.basename(f))[0])
        n = "generaluser" if n.startswith("generaluser") else n
        if n not in found:
            found.add(n)
            add_sf(n, f)


def resolve_instruments(song: Score, libs: dict, default: str):
    dflt = libs[default]
    for inst in song.instruments.values():
        hint = inst.lib_hint
        if hint and hint not in libs:
            raise TonicError(f"{inst.name}: no library '{hint}' (have: {', '.join(libs)})")
        if inst.synth_tabla:
            sa_hz = 440.0 * 2 ** ((song.sa - 69) / 12 + song.sa_cents / 1200)
            dayan = tabla_synth.dayan_for_sa(sa_hz)
            inst.file = tabla_synth.build(dayan, os.path.join(paths.cache_dir(), "tabla", f"{dayan:.2f}"))
            inst.lib, inst.kind, inst.bank, inst.program = "synth", "sfz", 0, 0
            inst.key_range = sfz_range(inst.file)
            inst.bol_overrides = tabla_synth.SYNTH_OVERRIDES
            inst.note = f"dayan tuned to Sa = {dayan:.1f} Hz"
            continue
        if inst.drums or inst.spec is None:            # drums or explicit program/bank
            lib = libs[hint] if hint else dflt
            if lib.kind != "sf2":
                raise TonicError(f"{inst.name}: program numbers need a SoundFont library, not '{lib.name}'")
            inst.lib, inst.kind, inst.file = lib.name, "sf2", lib.files[0]
            if hint:
                for path, b, pr, _ in lib.presets.values():
                    if (b, pr) == (inst.bank, inst.program):
                        inst.file = path
                        break
            continue
        spec = inst.spec
        if ":" in spec:
            lname, name = spec.split(":", 1)
            if lname not in libs:
                raise TonicError(f"{inst.name}: no library '{lname}' (have: {', '.join(libs)})")
            if not _bind(inst, libs[lname], name):
                raise TonicError(f"{inst.name}: '{name}' not found in library '{lname}' "
                                 f"(run: tonic libraries {lname})")
            continue
        if hint:
            if not _bind(inst, libs[hint], spec):
                raise TonicError(f"{inst.name}: '{spec}' not found in library '{hint}'")
            continue
        # a GeneralUser-only variation
        if spec in GENERALUSER_ONLY or ALIASES.get(spec) in GENERALUSER_ONLY:
            key = ALIASES.get(spec, spec)
            if "generaluser" in libs:
                b, pr = INSTRUMENTS[key]
                inst.lib, inst.kind, inst.file, inst.bank, inst.program = (
                    "generaluser", "sf2", libs["generaluser"].files[0], b, pr)
                continue
        # a stand-in name: look for the real instrument in another library first
        if spec in STAND_INS:
            hit = None
            for lib in libs.values():
                if lib.name in (default, "generaluser", "musescore") or lib.kind != "sf2":
                    continue
                for cand in STAND_INS[spec]:
                    if norm(cand) in lib.presets:
                        hit = (lib, cand)
                        break
                if hit:
                    break
            if hit:
                _bind(inst, hit[0], hit[1])
                continue
        bp = resolve_preset(spec)
        if bp is not None:
            b, pr = bp if bp[0] == 0 else (0, bp[1])
            inst.lib, inst.kind, inst.file, inst.bank, inst.program = default, "sf2", dflt.files[0], b, pr
            best = BEST_LIB.get(pr)
            if default not in ("song", "env") and best in libs and b == 0:
                inst.lib, inst.file = best, libs[best].files[0]
            if spec in STAND_INS and ALIASES.get(spec, spec) != spec:
                inst.note = f"stand-in {ALIASES[spec]} (no real {spec} in your libraries)"
            continue
        # any preset name in any library
        for lib in [dflt] + [l for l in libs.values() if l is not dflt]:
            if _bind(inst, lib, spec):
                break
        else:
            raise TonicError(f"unknown instrument '{spec}' (run: tonic instruments  or  tonic libraries)")
    _assign_channels(song)


def sfz_range(path: str):
    try:
        txt = open(path, encoding="utf-8", errors="replace").read()
    except OSError:
        return None
    def k(v):
        v = v.strip()
        if v.lstrip("-").isdigit():
            return int(v)
        return parse_pitch(v)
    lo = [k(x) for x in re.findall(r"(?<![a-z])lokey=(\S+)", txt) + re.findall(r"(?<![a-z])key=(\S+)", txt)]
    hi = [k(x) for x in re.findall(r"(?<![a-z])hikey=(\S+)", txt) + re.findall(r"(?<![a-z])key=(\S+)", txt)]
    lo, hi = [x for x in lo if x is not None], [x for x in hi if x is not None]
    return (min(lo), max(hi)) if lo and hi else None


def _bind(inst: Instrument, lib: Library, name: str) -> bool:
    key = norm(name)
    if lib.kind == "sfz":
        if key in lib.presets:
            inst.lib, inst.kind, inst.file = lib.name, "sfz", lib.presets[key][0]
            inst.bank, inst.program = 0, 0
            inst.key_range = sfz_range(inst.file)
            return True
        return False
    if key in lib.presets:
        path, b, pr, _ = lib.presets[key]
    else:
        bp = resolve_preset(name)
        if bp is None or bp[0] != 0:
            return False
        path, (b, pr) = lib.files[0], bp
    inst.lib, inst.kind, inst.file, inst.bank, inst.program = lib.name, "sf2", path, b, pr
    return True


# --------------------------------------------------------------------------- rendering

def find_fluidsynth() -> str:
    env = os.environ.get("TONIC_FLUIDSYNTH")
    if env and os.path.exists(env):
        return env
    p = shutil.which(paths.exe("fluidsynth"))
    if p:
        return p
    for base in [os.path.join(d, "fluidsynth") for d in paths.tool_dirs()] + [os.path.expanduser("~/tools/fluidsynth")]:
        hits = glob.glob(os.path.join(base, "**", paths.exe("fluidsynth")), recursive=True)
        if hits:
            return os.path.normpath(hits[0])
    raise TonicError("FluidSynth not found. Run  tonic doctor  for the install command, "
                     "or set TONIC_FLUIDSYNTH to the program's path")


def find_sfizz() -> str:
    env = os.environ.get("TONIC_SFIZZ")
    if env and os.path.exists(env):
        return env
    cands = [os.path.join(d, "sfizz", paths.exe("sfizz_render")) for d in paths.tool_dirs()]
    cands += [shutil.which("sfizz_render") or "", shutil.which("sfizz-render") or ""]
    for c in cands:
        if c and os.path.exists(c):
            return c
    raise TonicError("sfizz_render not found (needed for .sfz instruments such as vsco:). "
                     "Windows: tonic setup --orchestra. Others: build sfizz (sfz.tools/sfizz) or set TONIC_SFIZZ")


def run(cmd, what):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    except FileNotFoundError:
        raise TonicError(f"{os.path.basename(cmd[0])} not found (needed for {what}). "
                         "Run  tonic doctor  for the install command") from None
    if r.returncode != 0:
        raise TonicError(f"{what} failed:\n{r.stderr[-2000:]}")
    return r


SFZ_GAIN = 10 ** (-2.0 / 20)      # VSCO renders ~2 dB hotter than FluidSynth at -g 0.45
WET_K = 46.0                      # reverb 1.0 -> tail ~6 dB under the dry signal


def subset_midi(mid, song: Score, names):
    order = list(song.instruments)
    out = mido.MidiFile(type=1, ticks_per_beat=mid.ticks_per_beat)
    out.tracks.append(mido.MidiTrack(m.copy() for m in mid.tracks[0]))
    for n in names:
        out.tracks.append(mido.MidiTrack(m.copy() for m in mid.tracks[1 + order.index(n)]))
    return out


SAMPLE_RATES = (44100, 48000, 88200, 96000)
BIT_DEPTHS = {16: "pcm_s16le", 24: "pcm_s24le", 32: "pcm_f32le"}


def render(song: Score, mid, out_base: str, master: str, mp3: bool = True, video: bool = False,
           stems: bool = False, log=print, rate: int = 48000, bits: int = 24, flac: bool = False,
           keep_wav: bool = True):
    """Synthesize every stem at `rate`, mix in 32-bit float, master, then write lossless WAV (16/24-bit PCM
    with TPDF dither at 16, or 32-bit float), optional FLAC (lossless, ~half the size) and 320 kb/s MP3."""
    if rate not in SAMPLE_RATES:
        raise TonicError(f"sample rate must be one of {', '.join(map(str, SAMPLE_RATES))}")
    if bits not in BIT_DEPTHS:
        raise TonicError("bit depth must be 16, 24 or 32 (float)")
    tmpdir = tempfile.mkdtemp(prefix="tonic_")
    groups: dict = {}
    for name, inst in song.instruments.items():
        key = ("sf2", inst.file) if inst.kind == "sf2" else ("sfz", inst.file, name)
        groups.setdefault(key, []).append(name)

    ir = None
    stem_files = []
    for gi, (key, names) in enumerate(groups.items()):
        sub = os.path.join(tmpdir, f"g{gi}.mid")
        subset_midi(mid, song, names).save(sub)
        wav = os.path.join(tmpdir, f"g{gi}.wav")
        if key[0] == "sf2":
            label = song.instruments[names[0]].lib
            log(f"  synth   FluidSynth  {os.path.basename(key[1]):<26} {', '.join(names)}")
            run([find_fluidsynth(), "-ni", "-q", "-g", "0.45", "-r", str(rate), "-O", "float", "-T", "wav",
                 "-R", "1", "-C", "1",
                 "-o", "synth.polyphony=1024", "-o", "synth.reverb.room-size=0.62",
                 "-o", "synth.reverb.damp=0.35", "-o", "synth.reverb.width=0.9",
                 "-o", "synth.reverb.level=0.75", "-F", wav, key[1], sub], "FluidSynth")
        else:
            inst = song.instruments[names[0]]
            label = names[0]
            log(f"  synth   sfizz       {os.path.basename(key[1]):<26} {names[0]}")
            dry = os.path.join(tmpdir, f"g{gi}_dry.wav")
            run([find_sfizz(), "--sfz", key[1], "--midi", sub, "--wav", dry, "-s", str(rate),
                 "-p", "256", "--use-eot"], "sfizz")
            if ir is None:
                ir = os.path.join(tmpdir, "hall_ir.wav")
                run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i",
                     f"aevalsrc=exprs='(random(0)*2-1)*exp(-3.2*t)|(random(1)*2-1)*exp(-3.2*t)':s={rate}:d=2.6",
                     "-af", "highpass=f=180,lowpass=f=6500", "-c:a", "pcm_f32le", ir], "reverb IR")
            wet = inst.reverb * WET_K
            fc = (f"[0:a]volume={SFZ_GAIN:.4f},asplit=2[d][w];[w][1:a]afir[r];"
                  f"[r]adelay=22|22,volume={wet:.3f}[wet];[d][wet]amix=inputs=2:normalize=0:duration=first")
            run(["ffmpeg", "-y", "-v", "error", "-i", dry, "-i", ir, "-filter_complex", fc,
                 "-c:a", "pcm_f32le", wav], "SFZ reverb")
        stem_files.append((label, wav))

    raw = os.path.join(tmpdir, "raw.wav")
    if len(stem_files) == 1:
        shutil.copy(stem_files[0][1], raw)
    else:
        log(f"  mix     {len(stem_files)} stems")
        cmd = ["ffmpeg", "-y", "-v", "error"]
        for _, w in stem_files:
            cmd += ["-i", w]
        cmd += ["-filter_complex", f"amix=inputs={len(stem_files)}:normalize=0:duration=longest",
                "-c:a", "pcm_f32le", raw]
        run(cmd, "stem mix")
    outs = []
    if stems:
        sdir = out_base + "_stems"
        os.makedirs(sdir, exist_ok=True)
        used = {}
        for label, w in stem_files:
            used[label] = used.get(label, 0) + 1
            fn = os.path.join(sdir, f"{label}{'' if used[label] == 1 else used[label]}.wav")
            run(["ffmpeg", "-y", "-v", "error", "-i", w, "-c:a", "pcm_s24le", fn], "stem export")
        outs.append(sdir + os.sep)

    colour, lufs = MASTERS[master]
    if song.loudness is not None:
        lufs = song.loudness
    stage = os.path.join(tmpdir, "stage.wav")
    log(f"  master  '{master}' chain -> {lufs:g} LUFS, -1 dBTP")
    # 1) trim silence at both ends, tone shaping + glue compression
    pre = ("silenceremove=start_periods=1:start_threshold=-75dB,"
           "areverse,silenceremove=start_periods=1:start_threshold=-70dB,areverse,"
           f"{colour}")
    run(["ffmpeg", "-y", "-v", "error", "-i", raw, "-af", pre, "-c:a", "pcm_f32le", stage], "ffmpeg EQ")
    dur = float(run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of",
                     "default=nw=1:nk=1", stage], "ffprobe").stdout.strip() or 0)
    # 2) measure loudness
    meas = run(["ffmpeg", "-hide_banner", "-i", stage, "-af",
                f"loudnorm=I={lufs}:TP=-1:LRA=11:print_format=json", "-f", "null", "-"],
               "loudness scan").stderr
    j = json.loads(meas[meas.rindex("{"):meas.rindex("}") + 1])
    # 3) normalise (linear when possible), true-peak limit, fades, 24-bit
    fade = min(2.0, max(0.3, dur * 0.04))
    final_af = (f"loudnorm=I={lufs}:TP=-1:LRA=11:measured_I={j['input_i']}:measured_TP={j['input_tp']}"
                f":measured_LRA={j['input_lra']}:measured_thresh={j['input_thresh']}"
                f":offset={j['target_offset']}:linear=true,"
                f"alimiter=limit=0.87:attack=5:release=60:level=disabled,"
                f"afade=t=in:d=0.01,afade=t=out:st={max(0, dur - fade):.3f}:d={fade:.3f}")
    # the master is kept as 32-bit float; every delivery format is made from it
    hi = os.path.join(tmpdir, "master.wav")
    run(["ffmpeg", "-y", "-v", "error", "-i", stage, "-af", final_af, "-ar", str(rate),
         "-c:a", "pcm_f32le", hi], "ffmpeg master")
    meta = ["-metadata", f"title={song.title}", "-metadata", "encoder=Tonic"]
    dither = ["-af", "aresample=osf=s16:dither_method=triangular_hp"] if bits == 16 else []
    wav_out = out_base + ".wav"
    run(["ffmpeg", "-y", "-v", "error", "-i", hi, *dither, "-c:a", BIT_DEPTHS[bits], *meta, wav_out],
        "WAV export")
    outs.insert(0, wav_out)
    log(f"  format  {rate / 1000:g} kHz, {bits}-bit{' float' if bits == 32 else ''} WAV"
        f"{' + FLAC' if flac else ''}{' + MP3 320k' if mp3 else ''}")
    if flac:
        fl = out_base + ".flac"
        fbits = min(bits, 24)
        run(["ffmpeg", "-y", "-v", "error", "-i", hi,
             *(dither if fbits == 16 else []), "-c:a", "flac", "-compression_level", "8",
             "-sample_fmt", "s16" if fbits == 16 else "s32", "-bits_per_raw_sample", str(fbits), *meta, fl],
            "FLAC export")
        outs.append(fl)
    wav = wav_out
    if mp3:
        mp3p = out_base + ".mp3"
        run(["ffmpeg", "-y", "-v", "error", "-i", hi, "-ar", "48000" if rate > 48000 else str(rate),
             "-c:a", "libmp3lame", "-b:a", "320k", "-compression_level", "0",
             "-id3v2_version", "3", "-metadata", f"title={song.title}", mp3p], "MP3 encode")
        outs.append(mp3p)
    if video:
        mp4 = out_base + ".mp4"
        vf = ("[0:a]showspectrum=s=1920x1080:mode=combined:color=intensity:scale=cbrt:"
              "slide=scroll:fps=30,format=yuv420p[v]")
        run(["ffmpeg", "-y", "-v", "error", "-i", wav, "-filter_complex", vf, "-map", "[v]",
             "-map", "0:a", "-c:v", "libx264", "-preset", "medium", "-crf", "20",
             "-c:a", "aac", "-b:a", "320k", "-shortest", mp4], "video render")
        outs.append(mp4)
    if not keep_wav:
        os.remove(wav_out)
        outs.remove(wav_out)
    shutil.rmtree(tmpdir, ignore_errors=True)
    return outs, dur


# --------------------------------------------------------------------------- soundfont presets

def sf2_presets(path: str):
    with open(path, "rb") as f:
        data = f.read()
    if data[:4] != b"RIFF" or data[8:12] != b"sfbk":
        raise TonicError(f"{path} is not a SoundFont 2 file")
    i = data.find(b"phdr")
    if i < 0:
        raise TonicError("no preset table in soundfont")
    size = struct.unpack("<I", data[i + 4:i + 8])[0]
    out = []
    for off in range(i + 8, i + 8 + size - 38, 38):
        name, prog, bank = struct.unpack("<20sHH", data[off:off + 24])
        out.append((bank, prog, name.split(b"\0")[0].decode("latin-1").strip()))
    return sorted(out)


# --------------------------------------------------------------------------- compile + render driver

def produce(song: Score, src_dir: str, out_dir: str, stem: str, section: str | None = None,
            master: str | None = None, mp3: bool = True, video: bool = False, stems: bool = False,
            midi_only: bool = False, check: bool = False, log=print, rate: int = 48000, bits: int = 24,
            flac: bool = False, keep_wav: bool = True):
    """Resolve instruments, compile to MIDI, print the timeline, and (unless check) render + master.
    Returns the list of written files."""
    libs, default = discover_libraries(song, src_dir)
    resolve_instruments(song, libs, default)
    mid, summary, secs = compile_song(song, section)
    log(f"\n  {song.title}  ({secs:0.1f}s incl. tail, {len(song.instruments)} instruments)")
    if song.taal or song.raga:
        nm = "C C# D D# E F F# G G# A A# B".split()
        log(f"    sa {nm[song.sa % 12]}{song.sa // 12 - 1}{f' {song.sa_cents:+g}c' if song.sa_cents else ''}"
            f"{'  raga ' + song.raga if song.raga else ''}{'  taal ' + song.taal if song.taal else ''}"
            f"{f' ({int(song.bar)} matras)' if song.taal else ''}")
    unit = "avarts" if song.taal else "bars"
    for name, start, length, bpm in summary:
        log(f"    {name:<14} {unit[:-1]} {start / song.bar + 1:>5.1f}  {length / song.bar:>4.1f} {unit}  {bpm:g} bpm")
    for n, ins in song.instruments.items():
        what = (os.path.splitext(os.path.basename(ins.file))[0] if ins.kind == "sfz"
                else f"bank {ins.bank} program {ins.program}")
        log(f"    {n:<14} {ins.lib + ':':<13} {what}{'   ! ' + ins.note if ins.note else ''}")
    if check:
        return []
    os.makedirs(out_dir, exist_ok=True)
    if section:
        stem += "_" + section
    base = os.path.join(out_dir, stem)
    mid.save(base + ".mid")
    log(f"\n  midi    {base}.mid")
    if midi_only:
        return [base + ".mid"]
    outs, dur = render(song, mid, base, master or song.master, mp3=mp3, video=video, stems=stems, log=log,
                       rate=rate, bits=bits, flac=flac, keep_wav=keep_wav)
    for o in outs:
        log(f"  wrote   {o}")
    log(f"  length  {int(dur // 60)}:{dur % 60:04.1f}\n")
    return outs


# --------------------------------------------------------------------------- riyaz quick track

def write_riyaz(a) -> str:
    try:
        rname = R.raga(a.raga)[0]
        tname, matras, *_ = R.taal(a.taal)
    except KeyError as e:
        raise TonicError(f"unknown raga/taal {e}. See: tonic ragas | tonic taals")
    bpm = float(R.LAYA.get(a.tempo.lower(), 0) or a.tempo)
    # how many avarts fill the requested minutes, following the acceleration
    t, cycles, b = 0.0, 0, bpm
    while t < a.minutes * 60 or cycles == 0:
        t += matras * 60.0 / b
        b = min(a.max, b + a.accelerate)
        cycles += 1
    lk = "" if a.layakari == "thah" else f":{a.layakari}"
    tabla = (f"theka{lk}*{cycles - 1} tihai" if a.tihai and cycles > 1 else f"theka{lk}*{cycles}")
    lines = [f'title "Riyaz - {rname.replace("_", " ").title()} in {tname.replace("_", " ").title()}"',
             f"sa {a.sa}{f' {a.cents:+g}' if a.cents else ''}",
             f"raga {rname}", f"taal {tname}", f"tempo {a.tempo}", "humanize 0.2", "master warm", ""]
    parts = []
    if not a.no_tanpura:
        lines.append(f"instrument tanpura    tanpura    vol 0.55 pan -0.25 reverb 0.55 octave -1 tuning {a.tanpura}")
        parts.append("  tanpura:    drone")
    if not a.no_harmonium:
        lines.append("instrument harmonium  harmonium  vol 0.55 pan 0.2   reverb 0.35")
        parts.append("  harmonium:  lehra")
    if not a.no_swarmandal:
        lines.append("instrument swarmandal swarmandal vol 0.4  pan 0.35  reverb 0.6")
        parts.append("  swarmandal: strum")
    if not a.no_tabla:
        lines.append("instrument tabla      tabla      vol 0.9            reverb 0.15")
        parts.append(f"  tabla:      {tabla}")
    if not parts:
        raise TonicError("nothing left to play")
    lines += ["", "section riyaz {", f"  cycles {cycles}"]
    if a.accelerate:
        lines.append(f"  accelerate {a.accelerate:g} max {a.max:g}")
    lines += parts + ["}", ""]
    out = a.out or os.path.join(os.getcwd(), "out")
    os.makedirs(out, exist_ok=True)
    sa_tag = a.sa.replace("#", "s")
    path = os.path.join(out, f"riyaz_{rname}_{tname}_{sa_tag}.ton")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    return path


# --------------------------------------------------------------------------- CLI

def main(argv=None):
    ap = argparse.ArgumentParser(prog="tonic", description="Tonic music language")
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("render", help="compile + synthesize + master")
    r.add_argument("file")
    r.add_argument("-o", "--out", help="output folder (default: ./out next to the file)")
    r.add_argument("--master", choices=list(MASTERS), help="override the song's master preset")
    r.add_argument("--section", help="render only this section")
    r.add_argument("--video", action="store_true", help="also write an MP4 with a spectrum visual")
    r.add_argument("--no-mp3", action="store_true")
    r.add_argument("--midi-only", action="store_true")
    r.add_argument("--stems", action="store_true", help="also write one WAV per library/SFZ instrument")
    r.add_argument("--rate", type=int, default=48000, choices=SAMPLE_RATES, help="sample rate (default 48000)")
    r.add_argument("--bits", type=int, default=24, choices=sorted(BIT_DEPTHS), help="WAV bit depth: 16, 24, 32 float")
    r.add_argument("--flac", action="store_true", help="also write a lossless FLAC")
    c = sub.add_parser("check", help="parse and show the timeline")
    c.add_argument("file")
    i = sub.add_parser("instruments", help="list built-in instrument names")
    i.add_argument("filter", nargs="?", default="")
    p = sub.add_parser("presets", help="list every preset in the soundfont")
    p.add_argument("filter", nargs="?", default="")
    p.add_argument("--sf")
    rz = sub.add_parser("riyaz", help="quick practice track: raga + taal + Sa + tempo -> .ton + audio")
    rz.add_argument("--raga", default="yaman")
    rz.add_argument("--taal", default="teental")
    rz.add_argument("--sa", default="C#", help="tonic, e.g. C#, A, G#3")
    rz.add_argument("--cents", type=float, default=0.0, help="fine tune Sa (+-100)")
    rz.add_argument("--tempo", default="madhya", help="BPM or laya name")
    rz.add_argument("--minutes", type=float, default=3.0)
    rz.add_argument("--accelerate", type=float, default=0.0, help="BPM added every avart")
    rz.add_argument("--max", type=float, default=999.0, help="BPM ceiling when accelerating")
    rz.add_argument("--layakari", default="thah", choices=list(R.LAYAKARI))
    rz.add_argument("--tanpura", default="pa", choices=list(R.TANPURA_TUNING))
    for part in ("tabla", "tanpura", "harmonium", "swarmandal"):
        rz.add_argument(f"--no-{part}", action="store_true")
    rz.add_argument("--tihai", action="store_true", help="end on a tihai")
    rz.add_argument("-o", "--out")
    rz.add_argument("--no-render", action="store_true", help="only write the .ton file")
    sub.add_parser("taals", help="list taals")
    sub.add_parser("ragas", help="list ragas")
    st = sub.add_parser("setup", help="download sound libraries (checksummed) into your user data folder")
    st.add_argument("--orchestra", action="store_true", help="also VSCO 2 orchestra (+ sfizz on Windows), 510 MB")
    st.add_argument("--musescore", action="store_true", help="also MuseScore General, 216 MB")
    st.add_argument("--all", action="store_true", help="every pack, about 760 MB")
    st.add_argument("--pack", action="append", default=[], help="one pack by name (generaluser, vsco, ...)")
    st.add_argument("--from", dest="from_dir", help="copy matching files from this folder instead of downloading")
    st.add_argument("--list", action="store_true", help="show the packs and exit")
    nw = sub.add_parser("new", help='write a starter song from plain words: tonic new "sad lo-fi with piano"')
    nw.add_argument("words", nargs="+", help="what you want, e.g. calm jazz with saxophone, 30 seconds")
    nw.add_argument("-o", "--out", help="file to write (default: a name from the song's title)")
    nw.add_argument("--seed", type=int, default=1, help="another number gives another melody")
    nw.add_argument("--render", action="store_true", help="also render it")
    dr = sub.add_parser("doctor", help="check FluidSynth, ffmpeg, sfizz and the installed sounds")
    dr.add_argument("--verify", action="store_true", help="also checksum every installed sound file (slower)")
    lb = sub.add_parser("libraries", help="list installed sound libraries, or one library's instruments")
    lb.add_argument("lib", nargs="?")
    lb.add_argument("filter", nargs="?", default="")
    a = ap.parse_args(argv)

    try:
        if a.cmd == "new":
            from .prompt import read
            from .compose import make
            choices = read(" ".join(a.words))
            choices.seed = a.seed
            code = make(choices)
            path = a.out or re.sub(r"\W+", "_", (choices.title or code.splitlines()[0][2:]).lower()).strip("_") + ".py"
            if os.path.exists(path):
                raise TonicError(f"{path} already exists; choose another name with -o")
            with open(path, "w", encoding="utf-8") as f:
                f.write(code)
            print("  understood: " + "; ".join(choices.notes))
            print(f"  wrote   {path}    (edit it, then:  tonic render {path})")
            return main(["render", path]) if a.render else 0
        if a.cmd in ("setup", "doctor"):
            from . import assets
            try:
                if a.cmd == "doctor":
                    return assets.doctor(check_files=a.verify)
                if a.list:
                    m = assets.manifest()
                    for n, pk in m["packs"].items():
                        size = sum(e["size"] for e in pk["files"]) / 1e6
                        print(f"  {n:<12} {size:6.0f} MB  {pk['title']}  [{pk['licence']}]")
                    print("\n  groups: " + "  ".join(f"--{g} = {'+'.join(v)}" for g, v in m["groups"].items()
                                                    if g != "default") + "   (no option: generaluser)")
                    return 0
                groups = ["default"] + [g for g in ("orchestra", "musescore", "all") if getattr(a, g)] + a.pack
                return assets.setup(groups, from_dir=a.from_dir)
            except assets.SetupError as e:
                print(f"\ntonic setup: {e}", file=sys.stderr)
                return 1
        if a.cmd == "taals":
            for k, (m, vib, _marks, th) in R.TAALS.items():
                print(f"  {k:<13} {m:>2} matras  {'+'.join(map(str, vib)):<14} {' '.join(th.split())}")
            return 0
        if a.cmd == "ragas":
            for k, (thaat, up, down) in R.RAGAS.items():
                print(f"  {k:<17} {thaat:<9} {up:<26} | {down}")
            return 0
        if a.cmd == "riyaz":
            path = write_riyaz(a)
            print(f"  wrote   {path}")
            if a.no_render:
                return 0
            argv2 = ["render", path, "-o", os.path.dirname(path)]
            return main(argv2)
        if a.cmd == "instruments":
            names = list(INSTRUMENTS.items()) + [(k, INSTRUMENTS[v]) for k, v in ALIASES.items()]
            for n, (b, pr) in names:
                if a.filter.lower() in n:
                    tag = f"  = {ALIASES[n]}" if n in ALIASES else ""
                    print(f"  {n:<20} bank {b:<3} program {pr:<4}{tag}")
            print("\n  drums kits: " + ", ".join("drums:" + k for k in DRUM_KITS))
            print("  drum names: " + ", ".join(DRUMS))
            return 0
        if a.cmd == "libraries":
            libs, default = discover_libraries(None)
            if not a.lib:
                for n, l in libs.items():
                    files = ", ".join(os.path.basename(f) for f in l.files[:3]) + (" ..." if len(l.files) > 3 else "")
                    print(f"  {n:<14} {l.kind}  {len(l.presets):>4} instruments  {files}"
                          f"{'   (default)' if n == default else ''}")
                print("\n  use:  instrument NAME LIB:INSTRUMENT    e.g.  instrument celli vsco:celli")
                return 0
            if a.lib not in libs:
                raise TonicError(f"no library '{a.lib}' (have: {', '.join(libs)})")
            l = libs[a.lib]
            names = (VSCO_NAMES if a.lib == "vsco" else {})
            for k, v in sorted(l.presets.items()):
                disp = v[-1]
                if a.filter.lower() in k or a.filter.lower() in disp.lower():
                    extra = "" if l.kind == "sfz" else f"bank {v[1]:<4} program {v[2]:<4}"
                    print(f"  {a.lib}:{k:<26} {extra}{disp}")
            return 0
        if a.cmd == "presets":
            sf = a.sf or discover_libraries(None)[0][discover_libraries(None)[1]].files[0]
            print(f"  {sf}")
            for b, pr, n in sf2_presets(sf):
                if a.filter.lower() in n.lower():
                    print(f"  bank {b:<4} program {pr:<4} {n}")
            return 0

        src_path = os.path.abspath(a.file)
        if src_path.lower().endswith(".py"):
            from . import api
            return api.run_script(src_path, a)
        with open(src_path, encoding="utf-8") as f:
            song = parse_source(f.read())
        out_dir = getattr(a, "out", None) or os.path.join(os.path.dirname(src_path), "out")
        produce(song, os.path.dirname(src_path), out_dir, os.path.splitext(os.path.basename(src_path))[0],
                section=getattr(a, "section", None), master=getattr(a, "master", None),
                mp3=not getattr(a, "no_mp3", False), video=getattr(a, "video", False),
                stems=getattr(a, "stems", False), midi_only=getattr(a, "midi_only", False),
                check=a.cmd == "check", rate=getattr(a, "rate", 48000), bits=getattr(a, "bits", 24),
                flac=getattr(a, "flac", False))
        return 0
    except TonicError as e:
        print(f"tonic: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
