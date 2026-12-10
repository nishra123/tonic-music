"""Starter songs: turn a few choices (style, mood, tempo, length, instruments) into a Tonic script.

    from tonicmusic.compose import make
    print(make(style="lofi", mood="sad", seconds=30))

The result is ordinary Tonic code with comments, meant to be read and edited. It is used by the playground's
wizard and prompt box, by `tonic new`, and to make checked examples for training the playground's AI.
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass, field

from . import riyaz as R

NAMES = "C C# D D# E F F# G G# A A# B".split()
STYLES = ["pop", "rock", "lofi", "edm", "hiphop", "jazz", "cinematic", "ambient", "folk", "indian"]
MOODS = ["happy", "sad", "calm", "energetic", "dark", "romantic"]

STYLE_LABEL = {"pop": "Pop", "rock": "Rock", "lofi": "Lo-fi", "edm": "EDM / house", "hiphop": "Hip-hop",
               "jazz": "Jazz", "cinematic": "Cinematic / orchestral", "ambient": "Ambient",
               "folk": "Folk / acoustic", "indian": "Indian classical"}

MINOR_MOODS = {"sad", "dark"}
DEFAULT_KEY = {"happy": "C", "sad": "A", "calm": "F", "energetic": "E", "dark": "D", "romantic": "G"}

# degree (semitones above the key) and quality; "maj"/"min" triads, or 7th chords for jazz / lo-fi
MAJOR = {"I": (0, "maj"), "ii": (2, "min"), "iii": (4, "min"), "IV": (5, "maj"), "V": (7, "maj"),
         "vi": (9, "min")}
MINOR = {"i": (0, "min"), "III": (3, "maj"), "iv": (5, "min"), "v": (7, "min"), "V": (7, "maj"),
         "VI": (8, "maj"), "VII": (10, "maj")}
PROGRESSIONS = {
    "happy": [["I", "V", "vi", "IV"], ["I", "IV", "V", "IV"]],
    "energetic": [["I", "V", "vi", "IV"], ["vi", "IV", "I", "V"]],
    "calm": [["I", "vi", "IV", "V"], ["I", "IV", "I", "V"]],
    "romantic": [["I", "vi", "IV", "V"], ["vi", "IV", "I", "V"]],
    "sad": [["i", "VI", "III", "VII"], ["i", "iv", "VI", "V"]],
    "dark": [["i", "VII", "VI", "V"], ["i", "iv", "i", "V"]],
}
SEVENTH = {"maj": "maj7", "min": "m7"}

# Each style: tempo by mood, drums, sounds by role, how each role plays, mastering
STYLE = {
    "pop": dict(tempo={"happy": 112, "sad": 84, "calm": 92, "energetic": 124, "dark": 100, "romantic": 88},
                kit="standard", groove=("pop", "pop"), fill="toms", master="warm",
                chords="acoustic_grand", chord_play="block", bass="fingered_bass", bassline="root-fifth",
                lead={"happy": "square_lead", "energetic": "saw_lead", "dark": "synth_voice"}, lead_default="flute",
                pad="warm_pad"),
    "rock": dict(tempo={"happy": 140, "sad": 96, "calm": 104, "energetic": 136, "dark": 120, "romantic": 100},
                 kit="power", groove=("rock", "punk"), fill="rock", master="loud",
                 chords="distortion_guitar", chord_play="power", bass="picked_bass", bassline="eighths",
                 lead={}, lead_default="overdrive_guitar", pad=None),
    "lofi": dict(tempo={"happy": 86, "sad": 72, "calm": 76, "energetic": 90, "dark": 74, "romantic": 78},
                 kit="standard", groove=("lofi", "lofi"), fill="snare", master="lofi", swing=0.18, humanize=0.3,
                 chords="electric_piano_1", chord_play="seventh", bass="fingered_bass", bassline="half",
                 lead={"sad": "music_box", "dark": "music_box"}, lead_default="vibraphone", pad=None,
                 ambience="rain"),
    "edm": dict(tempo={"happy": 124, "sad": 120, "calm": 118, "energetic": 128, "dark": 126, "romantic": 120},
                kit="dance", groove=("house", "house"), fill="build", master="loud",
                chords="polysynth_pad", chord_play="block", bass="synth_bass_1", bassline="octave",
                lead={"dark": "square_lead"}, lead_default="saw_lead", pad=None, arp="square_lead"),
    "hiphop": dict(tempo={"happy": 92, "sad": 80, "calm": 84, "energetic": 140, "dark": 140, "romantic": 86},
                   kit="808", groove=("hiphop", "hiphop"), groove_fast=("trap", "trap"), fill="snare",
                   master="loud", chords="electric_piano_1", chord_play="seventh", bass="synth_bass_2",
                   bassline="root", lead={"dark": "strings", "sad": "music_box"}, lead_default="bell_piano",
                   pad=None),
    "jazz": dict(tempo={"happy": 140, "sad": 76, "calm": 92, "energetic": 168, "dark": 100, "romantic": 84},
                 kit="brush", groove=("jazz", "jazz"), fill="snare", master="warm",
                 chords="acoustic_grand", chord_play="seventh", bass="acoustic_bass", bassline="walking",
                 lead={"calm": "muted_trumpet", "romantic": "tenor_sax"}, lead_default="alto_sax", pad=None),
    "cinematic": dict(tempo={"happy": 100, "sad": 66, "calm": 72, "energetic": 120, "dark": 84, "romantic": 70},
                      kit=None, master="cinematic", chords="strings", chord_play="block", bass="contrabass",
                      bassline="half", lead={"energetic": "french_horn", "dark": "french_horn", "sad": "oboe"},
                      lead_default="flute", pad="choir_aahs", perc="timpani"),
    "ambient": dict(tempo={"happy": 76, "sad": 62, "calm": 64, "energetic": 84, "dark": 60, "romantic": 66},
                    kit=None, master="warm", chords="halo_pad", chord_play="block", bass=None,
                    lead={"dark": "celesta", "sad": "music_box"}, lead_default="kalimba", pad="warm_pad",
                    ambience="seashore", sparse=True),
    "folk": dict(tempo={"happy": 112, "sad": 80, "calm": 90, "energetic": 128, "dark": 96, "romantic": 86},
                 kit="brush", groove=("country", "country"), fill="snare", master="warm",
                 chords="steel_guitar", chord_play="strum", bass="acoustic_bass", bassline="root-fifth",
                 lead={"sad": "harmonica", "calm": "nylon_guitar", "romantic": "harmonica"}, lead_default="fiddle",
                 pad=None),
}
LEAD_OCTAVE = {"flute": 5, "fiddle": 5, "music_box": 5, "kalimba": 5, "celesta": 5, "bell_piano": 5,
               "vibraphone": 4, "alto_sax": 4, "tenor_sax": 4, "muted_trumpet": 4, "french_horn": 4,
               "oboe": 4, "harmonica": 5, "strings": 4, "nylon_guitar": 4, "overdrive_guitar": 4,
               "square_lead": 5, "saw_lead": 5, "synth_voice": 4}

# Indian classical: raga and laya by mood
RAGA_FOR = {"happy": "bhupali", "sad": "bhairavi", "calm": "yaman", "energetic": "hamsadhwani",
            "dark": "malkauns", "romantic": "yaman"}
INDIAN_TEMPO = {"happy": 120, "sad": 80, "calm": 90, "energetic": 140, "dark": 84, "romantic": 96}

# Ambience sounds the prompt reader knows
AMBIENCE = {"rain": "rain", "seashore": "seashore", "wind": "wind", "birds": "bird_tweet", "thunder": "thunder",
            "stream": "stream"}

# Bar rhythms for melodies: lists of note lengths (beats) that fill one 4/4 bar; None = rest
RHYTHMS = {
    "even": [[1, 1, 1, 1], [1, 1, 2], [2, 1, 1], [0.5, 0.5, 1, 2]],
    "busy": [[0.5, 0.5, 0.5, 0.5, 1, 1], [0.5, 0.5, 1, 0.5, 0.5, 1], [1, 0.5, 0.5, 2], [0.75, 0.75, 0.5, 2]],
    "sparse": [[2, 2], [3, 1], [None, 1, 2], [4], [1, None, 2]],
}


assert all(sum(1 if d is None else d for d in r) == 4 for rs in RHYTHMS.values() for r in rs), "a rhythm is not one bar"


@dataclass
class Choices:
    """Everything a starter song is made from (all optional)."""
    style: str = "pop"
    mood: str = "happy"
    seconds: float = 30
    tempo: int | None = None
    key: str | None = None                  # "A minor", "D", "F# major"
    lead: str | None = None                 # instrument names (catalog), or "none"
    chords: str | None = None
    bass: str | None = None
    drums: bool = True
    ambience: str | None = None             # rain, seashore, wind, birds, thunder, stream
    raga: str | None = None                 # Indian style
    taal: str | None = None
    title: str | None = None
    seed: int = 1
    groove: str | None = None               # a drum groove by name (march, reggae, bossa_nova, ...)
    extra: list = field(default_factory=list)   # more instruments; they hold the chords softly
    notes: list = field(default_factory=list)   # what the prompt reader understood (for the comment header)


def _name(midi: int) -> str:
    return f"{NAMES[midi % 12]}{midi // 12 - 1}"


def _key(choices: Choices) -> tuple[int, bool]:
    """(root pitch class, minor?) from the key text or the mood."""
    minor = choices.mood in MINOR_MOODS
    text = (choices.key or DEFAULT_KEY.get(choices.mood, "C")).strip()
    root = text.split()[0].replace("b", "")
    flat = text.split()[0].endswith("b") and len(text.split()[0]) == 2
    pc = NAMES.index(root.upper()[0] + ("#" if "#" in root else "")) - (1 if flat else 0)
    if "minor" in text.lower() or text.split()[0].endswith("m"):
        minor = True
    elif "major" in text.lower():
        minor = False
    return pc % 12, minor


def _chords(choices: Choices, pc: int, minor: bool, rng: random.Random, sevenths: bool):
    """Four chords: [(root name, quality, chord name for Tonic)]."""
    mood = choices.mood if (choices.mood in MINOR_MOODS) == minor else ("sad" if minor else "happy")
    prog = rng.choice(PROGRESSIONS[mood])
    table = MINOR if minor else MAJOR
    out = []
    for deg in prog:
        off, q = table[deg]
        root = NAMES[(pc + off) % 12]
        if sevenths:
            name = f"{root}{'7' if deg in ('V', 'VII') else SEVENTH[q]}"
        else:
            name = f"{root} {'major' if q == 'maj' else 'minor'}"
        out.append((root, q, name))
    return out


def _scale(pc: int, minor: bool) -> list[int]:
    steps = [0, 2, 3, 5, 7, 8, 10] if minor else [0, 2, 4, 5, 7, 9, 11]
    return [p for p in range(36, 96) if (p - pc) % 12 in steps]


def _melody(chords, pc, minor, octave, rng, rhythms, bars_per_chord=1, lift=0) -> list[str]:
    """Code lines for a 4-chord melody (one bar per chord): chord tones on strong beats, steps between."""
    scale = _scale(pc, minor)
    centre = 12 * (octave + 1) + pc + lift
    lo, hi = centre - 7, centre + 12
    pool = [p for p in scale if lo <= p <= hi]
    motif = rng.choice(rhythms)
    lines = []
    cur = min(pool, key=lambda p: abs(p - centre))
    for i, (root, q, _) in enumerate(chords):
        rpc = NAMES.index(root)
        tones = {rpc, (rpc + (3 if q == "min" else 4)) % 12, (rpc + 7) % 12}
        rhythm = motif if i in (0, 2) else rng.choice(rhythms)
        if i == len(chords) - 1:
            rhythm = rng.choice([[2, 2], [1, 3], [1, 1, 2]])
        notes, beat = [], 0.0
        for j, d in enumerate(rhythm):
            if d is None:
                notes.append(("rest", 1.0))
                beat += 1
                continue
            strong = beat in (0, 2)
            last = i == len(chords) - 1 and j == len(rhythm) - 1
            if last:
                cands = [p for p in pool if p % 12 == rpc]
            elif strong:
                cands = [p for p in pool if p % 12 in tones]
            else:
                idx = pool.index(cur) if cur in pool else 0
                cands = [pool[k] for k in (idx - 2, idx - 1, idx + 1, idx + 2) if 0 <= k < len(pool)]
            cur = min(cands, key=lambda p: abs(p - cur) + rng.random() * 3) if cands else cur
            notes.append((_name(cur), float(d)))
            beat += d
        lines.append(_play_line(notes))
    return lines


def _play_line(notes) -> str:
    """[(note or 'rest', beats)] -> 'lead.play("E5 D5", beats=0.5).play("C5", beats=1)' (grouping equal lengths)."""
    parts, i = [], 0
    while i < len(notes):
        n, d = notes[i]
        if n == "rest":
            parts.append(f".rest({_num(d)})")
            i += 1
            continue
        group = [n]
        while i + 1 < len(notes) and notes[i + 1][1] == d and notes[i + 1][0] != "rest":
            i += 1
            group.append(notes[i][0])
        parts.append(f'.play("{" ".join(group)}", beats={_num(d)})')
        i += 1
    return "".join(parts)


def _num(x: float) -> str:
    return str(int(x)) if float(x).is_integer() else str(x)


def _plan(seconds: float, bpm: float, beats_per_bar: int = 4):
    """Bars for intro / verse / chorus / outro so the song lasts about `seconds`."""
    bars = max(8, round(seconds * bpm / 60 / beats_per_bar))
    blocks = max(1, round((bars - 4) / 4))
    verse = math.ceil(blocks / 2)
    chorus = blocks - verse
    return verse, chorus


def make(choices: Choices | None = None, **kw) -> str:
    """A complete, commented Tonic script for these choices."""
    c = choices or Choices(**kw)
    if c.style not in STYLES:
        raise ValueError(f"style must be one of {', '.join(STYLES)}")
    if c.mood not in MOODS:
        raise ValueError(f"mood must be one of {', '.join(MOODS)}")
    c.seconds = max(10, min(180, float(c.seconds)))
    if c.style == "indian":
        return _indian(c)
    return _western(c)


def _header(c: Choices, extra: str) -> list[str]:
    lines = [f"# {c.title or _title(c)}",
             f"# Starter song: {STYLE_LABEL[c.style]}, {c.mood}, about {int(c.seconds)} seconds. {extra}",
             "# Change anything: notes, instruments, tempo, sections. Press Run to hear it."]
    if c.notes:
        lines.append("# From your words: " + "; ".join(c.notes))
    return lines + ["from tonicmusic import *", ""]


def _title(c: Choices) -> str:
    return f"{c.mood.title()} {STYLE_LABEL[c.style].split(' /')[0]}"


def _western(c: Choices) -> str:
    st = STYLE[c.style]
    rng = random.Random(c.seed * 7919 + STYLES.index(c.style) * 31 + MOODS.index(c.mood))
    bpm = int(c.tempo or st["tempo"][c.mood])
    pc, minor = _key(c)
    sevenths = st["chord_play"] == "seventh"
    prog = _chords(c, pc, minor, rng, sevenths)
    prog_b = _chords(c, pc, minor, random.Random(rng.random()), sevenths)
    if [x[2] for x in prog_b] == [x[2] for x in prog]:
        prog_b = prog[2:] + prog[:2]
    verse_n, chorus_n = _plan(c.seconds, bpm)
    fast = bpm >= 130 and "groove_fast" in st
    groove_a, groove_b = st.get("groove_fast" if fast else "groove", (None, None))
    if c.groove:
        groove_a = groove_b = c.groove
    lead = c.lead or st["lead"].get(c.mood, st["lead_default"])
    chords_inst = c.chords or st["chords"]
    bass_inst = c.bass if c.bass is not None else st["bass"]
    has_drums = c.drums and (st["kit"] is not None or c.groove is not None)
    kit = st["kit"] or ("orchestra" if c.groove == "march" else "standard")
    extras = [x for x in c.extra if x not in (chords_inst, lead, bass_inst)][:2]
    ambience = c.ambience if c.ambience is not None else st.get("ambience")
    key_text = f"{NAMES[pc]} {'minor' if minor else 'major'}"

    L = _header(c, f"Key {key_text}, {bpm} BPM.")
    opts = [f'tempo={bpm}', f'master="{st["master"]}"']
    if st.get("swing"):
        opts.append(f"swing={st['swing']}")
    if st.get("humanize"):
        opts.append(f"humanize={st['humanize']}")
    L.append(f'song = Song("{c.title or _title(c)}", {", ".join(opts)})')
    L.append("")
    L.append("# ---- the band")
    L.append(f'chords = song.instrument("{chords_inst}", volume=0.6, pan=-0.2)')
    if lead != "none":
        L.append(f'lead   = song.instrument("{lead}", volume=0.7, pan=0.2, reverb=0.35)')
    if bass_inst and bass_inst != "none":
        L.append(f'bass   = song.instrument("{bass_inst}", volume=0.8)')
    if st.get("pad"):
        L.append(f'pad    = song.instrument("{st["pad"]}", volume=0.35, reverb=0.6)')
    for i, x in enumerate(extras):
        L.append(f'extra{i + 1} = song.instrument("{x}", volume=0.45, pan={0.35 if i == 0 else -0.35})')
    if st.get("arp"):
        L.append(f'arp    = song.instrument("{st["arp"]}", volume=0.4, pan=0.3)')
    if st.get("perc") and c.drums:
        L.append(f'perc   = song.instrument("{st["perc"]}", volume=0.7)')
    if has_drums:
        L.append(f'drums  = song.drums("{kit}")')
    if ambience:
        L.append(f'ambience = song.instrument("{AMBIENCE.get(ambience, ambience)}", volume=0.35)')
    L.append("")
    L.append("# ---- chords: one per bar")
    L.append(f"verse_chords  = {[x[2] for x in prog]}")
    L.append(f"chorus_chords = {[x[2] for x in prog_b]}")
    L.append("")

    def chord_lines(var: str, octave_shift: int = 0) -> list[str]:
        play = st["chord_play"]
        if play == "power":
            return [f"for name in {var}:",
                    "    root = name.split()[0]",
                    "    octave = 2 if root in ('E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B') else 3",
                    "    for _ in range(8):                          # chugging eighth notes",
                    "        chords.chord(root + '5', beats=0.5, octave=octave)"]
        if play == "strum":
            pattern = "D-DU-UDU" if c.mood in ("happy", "energetic") else "D-D-D-D-"
            return [f"for name in {var}:", f'    chords.strum(name, pattern="{pattern}")']
        if c.style == "ambient" or (c.mood == "calm" and c.style in ("pop", "cinematic")):
            return [f"for name in {var}:", f"    chords.arpeggio(name, beats=0.5, octave={3 + octave_shift}, "
                                           "times=2, pattern=\"updown\", pedal=True)"]
        return [f"for name in {var}:", f"    chords.chord(name, beats=4, octave={3 + octave_shift})"]

    def bass_lines(var: str) -> list[str]:
        if not bass_inst or bass_inst == "none":
            return []
        if sevenths:                                   # "Am7" -> "Am", "Cmaj7" -> "C", "G7" -> "G"
            roots = f"[n.replace('maj7', '').replace('m7', 'm').replace('7', '') for n in {var}]"
        else:                                          # "A minor" -> "A"
            roots = f"[n.split()[0] for n in {var}]"
        return [f'bass.bassline({roots}, pattern="{st.get("bassline", "root")}")']

    def drum_lines(groove: str, fill: str) -> list[str]:
        if not has_drums:
            return []
        return [f'drums.groove("{groove}", bars=3).fill("{fill}", beats=4)']

    oct_ = LEAD_OCTAVE.get(lead, 4)
    rhythms = RHYTHMS["sparse" if st.get("sparse") or c.mood == "calm" else
                      "busy" if c.mood == "energetic" or c.style in ("jazz", "edm") else "even"]

    # intro
    L.append("with song.section(\"intro\"):")
    intro = ["for name in verse_chords[:2]:",
             "    chords.chord(name, beats=4, octave=3)" if st["chord_play"] != "power" else
             "    chords.chord(name.split()[0] + '5', beats=4, octave=2 if name[0] in 'EFGAB' else 3)"]
    if st.get("pad"):
        intro += ['pad.chord(verse_chords[0], beats=8, octave=3, loud="p")']
    if has_drums:
        intro += [f'drums.rest(4).fill("{"build" if st.get("fill") == "build" else "toms"}", beats=4)']
    if ambience:
        intro += ['ambience.play("C4", beats=8)']
    L += ["    " + x for x in intro] + [""]

    def section(name: str, var: str, repeat: int, groove: str, lift: int):
        body = chord_lines(var)
        body += bass_lines(var)
        if lead != "none":
            mel = _melody(prog if var == "verse_chords" else prog_b, pc, minor, oct_, rng, RHYTHMS[
                "sparse"] if st.get("sparse") else rhythms, lift=lift)
            body += ["# melody: one line per bar"] + [f"lead{m}" for m in mel]
        if st.get("pad") and c.style != "ambient":
            body += [f"for name in {var}:", "    pad.chord(name, beats=4, octave=4, loud=\"p\")"]
        elif st.get("pad"):
            body += [f"pad.chord({var}[0], beats=8, octave=3)", f"pad.chord({var}[2], beats=8, octave=3)"]
        for i in range(len(extras)):
            body += [f"for name in {var}:", f'    extra{i + 1}.chord(name, beats=4, octave=4, loud="p")']
        if st.get("arp"):
            body += [f"for name in {var}:", "    arp.arpeggio(name, beats=0.25, octave=5, times=4)"]
        if st.get("perc") and c.drums:
            body += [f'perc.play("{NAMES[pc]}2", beats=4, loud="f").rest(8).play("{NAMES[(pc + 7) % 12]}2 '
                     f'{NAMES[pc]}2", beats=0.5).rest(3)']
        body += drum_lines(groove, st.get("fill", "toms"))
        if ambience:
            body += ['ambience.play("C4", beats=16)']
        rep = f", repeat={repeat}" if repeat > 1 else ""
        L.append(f'with song.section("{name}"{rep}):')
        L.extend("    " + x for x in body)
        L.append("")

    section("verse", "verse_chords", verse_n, groove_a, 0)
    if chorus_n:
        section("chorus", "chorus_chords", chorus_n, groove_b, 3)

    L.append("with song.section(\"outro\"):")
    outro = (["chords.chord(verse_chords[0], beats=8, octave=3)"] if st["chord_play"] != "power" else
             ["chords.chord(verse_chords[0].split()[0] + '5', beats=8, octave=2 if verse_chords[0][0] in 'EFGAB' else 3)"])
    if bass_inst and bass_inst != "none":
        outro += [f'bass.play("{NAMES[pc]}2", beats=8)']
    if lead != "none":
        outro += [f'lead.play("{_name(12 * (oct_ + 1) + pc)}", beats=8, loud="mp")']
    if has_drums:
        outro += ['drums.fill("crash", beats=4).rest(4)']
    if ambience:
        outro += ['ambience.play("C4", beats=8, loud="p")']
    L += ["    " + x for x in outro] + ["", "song.render()", ""]
    return "\n".join(L)


def _sargam_phrases(raga: str, rng: random.Random, beats: int, low: bool = False) -> list[str]:
    """Melody in sargam from the raga's aaroh / avroh, `beats` long, as play-call chains (4 beats per line)."""
    up = R.RAGAS[raga][1].split()
    down = R.RAGAS[raga][2].split()
    lines, cur = [], []
    total = 0.0
    walk = up + down[1:]
    pos = 0
    while total < beats:
        d = rng.choice([1, 1, 0.5, 2]) if not low else rng.choice([2, 2, 1])
        d = min(d, beats - total)
        # wander through aaroh then avroh, sometimes stepping back
        pos = max(0, min(len(walk) - 1, pos + rng.choice([1, 1, 1, -1, 2])))
        if pos == len(walk) - 1:
            pos = 0
        cur.append((walk[pos], d))
        total += d
        if sum(x[1] for x in cur) >= 4:
            lines.append(_play_line(cur))
            cur = []
    if cur:
        lines.append(_play_line(cur))
    return lines


def _indian(c: Choices) -> str:
    rng = random.Random(c.seed * 7919 + MOODS.index(c.mood))
    raga = c.raga or RAGA_FOR[c.mood]
    taal = c.taal or ("keherwa" if c.mood in ("happy", "energetic") else "teental")
    matras = R.TAALS[taal][0]
    bpm = int(c.tempo or INDIAN_TEMPO[c.mood])
    slow = max(50, int(bpm * 0.6))
    avart_fast = matras * 60 / bpm
    alaap_secs = matras * 60 / slow
    gat_cycles = max(1, round((c.seconds - alaap_secs) / avart_fast))
    lead = c.lead or {"sad": "sarangi", "calm": "sitar", "romantic": "santoor"}.get(c.mood, "sitar")
    sa = (c.key or "C#").split()[0]
    up = R.RAGAS[raga][1]

    L = _header(c, f"Raga {raga}, {taal} ({matras} beats), Sa = {sa}.")
    L.append(f'song = Song("{c.title or _title(c)}", sa="{sa}", raga="{raga}", taal="{taal}", '
             f'humanize=0.2, master="warm")')
    L += ["", "# ---- the ensemble",
          'tanpura = song.tanpura(tuning="pa", volume=0.5)              # the drone',
          f'lead    = song.instrument("{lead}", volume=0.85, pan=-0.15, reverb=0.4)']
    if c.drums:
        L.append("tabla   = song.tabla()                                       # tuned to Sa")
    L += ["", f"# Notes are sargam: S R G M P D N (raga {raga} goes up as: {up})",
          "# N, = lower octave, S^ = upper octave", ""]
    L.append(f'with song.section("alaap", tempo={slow}, cycles=1):          # slow and free, no tabla')
    L.append("    tanpura.drone()")
    L += ["    lead" + x.replace('beats=', 'loud="mp", beats=') for x in _sargam_phrases(raga, rng, matras, low=True)]
    L.append("")
    L.append(f'with song.section("gat", tempo={bpm}, cycles={gat_cycles}):')
    L.append("    tanpura.drone()")
    if c.drums:
        L.append(f"    tabla.theka(cycles={max(1, gat_cycles - 1)}).tihai()" if gat_cycles > 1 else
                 "    tabla.tihai()")
    L += ["    lead" + x for x in _sargam_phrases(raga, rng, matras * gat_cycles)]
    L += ["", "song.render()", ""]
    return "\n".join(L)
