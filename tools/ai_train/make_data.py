"""Make training examples for the playground's AI: a request in plain words, a working song, the changed song.

Every answer is produced by code (compose.make for new songs, exact text edits for changes) and kept only when
Tonic builds it and the request's own check passes on it. Nothing is scraped or written by another model.
Requests in tools/ai_eval/cases.py are excluded, and the "unseen" test phrasings are not used as templates.

    python make_data.py --n 3000 -o data/train.jsonl [--seed 1]
"""
from __future__ import annotations

import argparse
import dataclasses
import json
import os
import random
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "src"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "ai_eval"))

from tonicmusic import ai  # noqa: E402
from tonicmusic.compose import MOODS, STYLES, Choices, make  # noqa: E402
from tonicmusic.prompt import read  # noqa: E402

# instrument: words people use for it
WORDS = {
    "acoustic_grand": ["piano", "grand piano"], "electric_piano_1": ["electric piano", "rhodes", "keys"],
    "harpsichord": ["harpsichord"], "drawbar_organ": ["organ"], "vibraphone": ["vibraphone", "vibes"],
    "marimba": ["marimba"], "music_box": ["music box"], "celesta": ["celesta"], "kalimba": ["kalimba"],
    "steel_drums": ["steel drums"], "nylon_guitar": ["nylon guitar", "classical guitar"],
    "steel_guitar": ["acoustic guitar"], "jazz_guitar": ["jazz guitar"], "clean_guitar": ["clean electric guitar"],
    "overdrive_guitar": ["electric guitar", "overdriven guitar"], "distortion_guitar": ["distorted guitar"],
    "ukulele": ["ukulele", "uke"], "banjo": ["banjo"], "mandolin": ["mandolin"],
    "fingered_bass": ["bass guitar", "electric bass"], "acoustic_bass": ["upright bass", "double bass"],
    "slap_bass_1": ["slap bass"], "synth_bass_1": ["synth bass"], "violin": ["violin"], "viola": ["viola"],
    "cello": ["cello"], "strings": ["strings", "string section"], "pizzicato_strings": ["pizzicato strings"],
    "harp": ["harp"], "trumpet": ["trumpet"], "muted_trumpet": ["muted trumpet"], "trombone": ["trombone"],
    "tuba": ["tuba"], "french_horn": ["french horn", "horn"], "brass_section": ["brass section", "brass"],
    "flute": ["flute"], "piccolo": ["piccolo"], "recorder": ["recorder"], "pan_flute": ["pan flute", "pan pipes"],
    "clarinet": ["clarinet"], "oboe": ["oboe"], "bassoon": ["bassoon"],
    "alto_sax": ["sax", "saxophone", "alto sax"], "tenor_sax": ["tenor sax"], "harmonica": ["harmonica"],
    "accordion": ["accordion"], "choir_aahs": ["choir"], "voice_oohs": ["voices", "ooh vocals"],
    "square_lead": ["square lead", "chiptune lead"], "saw_lead": ["saw lead", "synth lead"],
    "warm_pad": ["warm pad", "synth pad"], "halo_pad": ["halo pad"], "sitar": ["sitar"], "santoor": ["santoor"],
    "sarangi": ["sarangi"], "shehnai": ["shehnai"], "bansuri": ["bansuri", "bamboo flute"], "koto": ["koto"],
    "erhu": ["erhu"], "bagpipe": ["bagpipes", "bagpipe"], "fiddle": ["fiddle"],
    "tubular_bells": ["tubular bells"], "xylophone": ["xylophone"],
}
MELODIC = [k for k in WORDS if k not in ("fingered_bass", "acoustic_bass", "slap_bass_1", "synth_bass_1",
                                         "warm_pad", "halo_pad")]
BASSES = ["fingered_bass", "acoustic_bass", "slap_bass_1", "synth_bass_1", "picked_bass"]
GROOVE_WORDS = {"rock": ["rock"], "pop": ["pop"], "funk": ["funk", "funky"], "disco": ["disco"], "house": ["house"],
                "techno": ["techno"], "hiphop": ["hip-hop", "hip hop"], "trap": ["trap"], "reggae": ["reggae"],
                "ska": ["ska"], "reggaeton": ["reggaeton"], "bossa_nova": ["bossa nova"], "samba": ["samba"],
                "country": ["country"], "punk": ["punk"], "metal": ["metal"], "dnb": ["drum and bass", "dnb"],
                "march": ["march", "marching"], "shuffle": ["shuffle"], "ballad": ["ballad"], "rnb": ["r&b", "rnb"]}
KITS = ["standard", "room", "power", "electronic", "808", "dance", "jazz", "brush", "orchestra"]
RAGAS = "yaman bhupali bhairavi malkauns hamsadhwani kafi bilawal durga bihag khamaj desh bageshri darbari".split()
TAALS = "teental keherwa dadra rupak jhaptaal ektaal".split()
STYLE_WORDS = {"pop": ["pop", "pop song"], "rock": ["rock", "rock song"], "lofi": ["lo-fi", "lofi", "lo-fi hip hop"],
               "edm": ["edm", "house track", "dance track"], "hiphop": ["hip hop beat", "hip-hop"],
               "jazz": ["jazz", "jazz tune"], "cinematic": ["cinematic", "orchestral", "film score"],
               "ambient": ["ambient", "ambient soundscape"], "folk": ["folk", "acoustic folk song"],
               "indian": ["indian classical", "raga"]}
MOOD_WORDS = {"happy": ["happy", "cheerful", "bright"], "sad": ["sad", "melancholy"], "calm": ["calm", "peaceful"],
              "energetic": ["energetic", "upbeat", "driving"], "dark": ["dark", "ominous"],
              "romantic": ["romantic", "tender"]}
AMB_WORDS = {"rain": ["rain", "rain sounds"], "seashore": ["ocean waves", "the sea"], "wind": ["wind"],
             "birds": ["birdsong", "birds"], "thunder": ["thunder"], "stream": ["a stream"]}
AMB_SOUNDS = ("rain", "seashore", "wind", "bird_tweet", "thunder", "stream")


# Scenes people describe instead of a style (kept clear of the test set's scenes: sleep, cooking, halloween,
# victory, chill beats, country, synthwave, waltz, trap)
SCENES = [
    ("music for a car chase", "rock", "energetic"), ("a tense heist scene", "cinematic", "dark"),
    ("a rainy afternoon reading a book", "lofi", "calm"), ("music to study to", "lofi", "calm"),
    ("a late night drive through the city", "edm", "dark"), ("a sunrise over the mountains", "cinematic", "happy"),
    ("a wedding first dance", "pop", "romantic"), ("a candlelit dinner", "jazz", "romantic"),
    ("a smoky bar at midnight", "jazz", "dark"), ("a summer beach party", "edm", "happy"),
    ("a workout playlist track", "edm", "energetic"), ("a meditation session", "ambient", "calm"),
    ("a spaceship drifting through stars", "ambient", "dark"), ("a goodbye at the train station", "pop", "sad"),
    ("a campfire with friends", "folk", "happy"), ("a lonely walk in the snow", "ambient", "sad"),
    ("a morning puja", "indian", "calm"), ("an evening by the Ganges", "indian", "romantic"),
    ("a festival celebration in India", "indian", "happy"), ("a knight riding into battle", "cinematic", "energetic"),
    ("the end credits of a sad film", "cinematic", "sad"), ("a coffee shop on Sunday morning", "jazz", "calm"),
    ("a road trip with the windows down", "rock", "happy"), ("a skate video", "hiphop", "energetic"),
    ("a street basketball game", "hiphop", "energetic"), ("a rooftop at sunset", "hiphop", "calm"),
    ("a video game boss fight", "rock", "dark"), ("a kids' birthday party", "pop", "happy"),
    ("a heartbreak song", "pop", "sad"), ("a quiet farm at dawn", "folk", "calm"),
    ("an old western saloon", "folk", "energetic"), ("a love letter", "folk", "romantic"),
    ("a fashion show runway", "edm", "energetic"), ("a mysterious forest", "ambient", "dark"),
    ("a slow dance at prom", "pop", "romantic"), ("a rainy night in Tokyo", "lofi", "sad"),
    ("a detective walking through fog", "jazz", "dark"), ("a product launch video", "pop", "energetic"),
    ("a nature documentary about whales", "ambient", "calm"), ("a stadium anthem", "rock", "energetic"),
    ("a mournful raga for the night", "indian", "sad"), ("a dramatic temple scene", "indian", "dark"),
]


def w(rng, inst):
    return rng.choice(WORDS.get(inst, [inst.replace("_", " ")]))


# ---------------------------------------------------------------- reading songs

def decls(code):
    """var -> (line index, instrument name) for song.instrument(...) declarations."""
    out = {}
    for i, line in enumerate(code.split("\n")):
        m = re.match(r'(\w+)\s*=\s*song\.instrument\("([\w:]+)"', line)
        if m:
            out[m.group(1)] = (i, m.group(2))
    return out


def section_blocks(lines):
    """[(name, start, end)] line ranges of `with song.section(...)` blocks (end exclusive, no trailing blanks)."""
    out = []
    for i, line in enumerate(lines):
        m = re.match(r'with song\.section\("(\w+)"', line)
        if m:
            j = i + 1
            while j < len(lines) and (lines[j].startswith(" ") or not lines[j].strip()):
                j += 1
            while lines[j - 1].strip() == "":
                j -= 1
            out.append((m.group(1), i, j))
    return out


def statements(lines, start, end):
    """Top-level statements inside a section: [(first, last+1)] (a for loop with its body is one)."""
    out, i = [], start + 1
    while i < end:
        if not lines[i].strip():
            i += 1
            continue
        ind = len(lines[i]) - len(lines[i].lstrip())
        j = i + 1
        while j < end and (not lines[j].strip() or len(lines[j]) - len(lines[j].lstrip()) > ind):
            j += 1
        out.append((i, j))
        i = j
    return out


CALL = re.compile(r"\b(\w+)\.(?:play|chord|strum|pick|arpeggio|bassline|groove|beat|hit|rest|fill|trill|slide|"
                  r"theka|tihai|drone|tremolo)\(")


def uses(lines, a, b, var):
    return any(re.search(rf"\b{var}\.", t.split("#")[0]) for t in lines[a:b])


def only_var(lines, a, b, var):
    """A statement whose music is played only by `var`."""
    calls = CALL.findall("\n".join(lines[a:b]))
    return bool(calls) and set(calls) == {var}


def set_kw(line, key, value):
    """Set key=value inside the first call's parentheses on this line."""
    if re.search(rf"\b{key}\s*=", line):
        return re.sub(rf"\b{key}\s*=\s*[^,)]+", f"{key}={value}", line, count=1)
    i = line.rfind(")")
    return line[:i] + f", {key}={value}" + line[i:]


def get_kw(line, key, default=None):
    m = re.search(rf"\b{key}\s*=\s*([^,)]+)", line)
    return m.group(1) if m else default


def song_line(lines):
    return next(i for i, line in enumerate(lines) if line.startswith("song = Song("))


# ---------------------------------------------------------------- edits: each returns (request, new_code, check)

def e_tempo(rng, code):
    lines = code.split("\n")
    i = song_line(lines)
    old = int(get_kw(lines[i], "tempo", 100))
    kind = rng.random()
    if kind < 0.5:
        new = rng.choice([x for x in range(60, 181, 2) if abs(x - old) >= 8])
        req = rng.choice(["make it {n} bpm", "set the tempo to {n}", "change the tempo to {n} bpm", "tempo {n} please",
                          "I want it at {n} bpm", "{n} bpm"]).format(n=new)
        check = f"tempo == {new}"
    elif kind < 0.75:
        new = min(200, old + rng.choice([10, 15, 20, 24]))
        req = rng.choice(["make it faster", "a bit faster please", "more tempo", "faster", "pick up the pace",
                          "it drags, make it quicker"])
        check = f"tempo > {old}"
    else:
        new = max(50, old - rng.choice([10, 15, 20, 24]))
        req = rng.choice(["make it slower", "slow it down", "a bit slower please", "slower", "take it down a notch",
                          "make it more relaxed and slower"])
        check = f"tempo < {old}"
    lines[i] = set_kw(lines[i], "tempo", new)
    for j in range(min(4, len(lines))):
        if lines[j].startswith("# Starter song") and "BPM" in lines[j]:
            lines[j] = re.sub(r"\d+ BPM", f"{new} BPM", lines[j])
    return req, "\n".join(lines), check


ROLE_WORDS = {"lead": ["the lead", "the melody"], "chords": ["the chords"], "bass": ["the bass", "the bass line"],
              "pad": ["the pad"]}


def e_swap(rng, code):
    d = decls(code)
    roles = [v for v in d if v in ("lead", "chords", "bass", "pad", "extra1") and d[v][1] not in AMB_SOUNDS]
    if not roles:
        return None
    var = rng.choice(roles)
    i, old = d[var]
    pool = BASSES if var == "bass" else MELODIC
    new = rng.choice([x for x in pool if x != old and x not in [n for _, n in d.values()]])
    ow, nw = w(rng, old), w(rng, new)
    if var == "lead" and rng.random() < 0.5:
        req = rng.choice(["play the melody on {n}", "change the lead to {n}", "use a {n} for the melody",
                          "the lead should be a {n}", "make the {o} a {n}", "use {n} instead of {o}"])
    else:
        req = rng.choice(["use {n} instead of {o}", "replace the {o} with a {n}", "change the {o} to {n}",
                          "switch {r} to {n}", "I'd rather have a {n} than the {o}", "make the {o} a {n}"])
    req = req.format(n=nw, o=ow, r=rng.choice(ROLE_WORDS.get(var, ["the " + ow])))
    lines = code.split("\n")
    lines[i] = lines[i].replace(f'"{old}"', f'"{new}"', 1)
    return req, "\n".join(lines), f"'{new}' in sounds and '{old}' not in sounds"


def remove_var(code, var):
    lines = code.split("\n")
    d = decls(code)
    drop = set()
    if var in d:
        drop.add(d[var][0])
    elif var == "drums":
        drop |= {i for i, line in enumerate(lines) if re.match(r"drums\s*=\s*song\.drums\(", line)}
    for _, s, e in section_blocks(lines):
        for a, b in statements(lines, s, e):
            if only_var(lines, a, b, var):
                drop |= set(range(a, b))
            elif uses(lines, a, b, var):
                return None
    return "\n".join(line for i, line in enumerate(lines) if i not in drop)


def e_remove(rng, code):
    d = decls(code)
    cands = [v for v in d if v != "chords"] + (["drums"] if "song.drums(" in code else [])
    if not cands:
        return None
    var = rng.choice(cands)
    new = remove_var(code, var)
    if new is None:
        return None
    if var == "drums":
        req = rng.choice(["remove the drums", "no drums", "take out the drums", "drop the drums", "without drums",
                          "I don't want any percussion"])
        return req, new, "'song.drums(' not in code"
    name = d[var][1]
    nw = {"rain": "rain sound", "seashore": "ocean sound", "bird_tweet": "birds", "wind": "wind", "thunder": "thunder",
          "stream": "stream"}.get(name) or w(rng, name)
    req = rng.choice(["remove the {n}", "take out the {n}", "no {n}", "drop the {n}", "without the {n} please",
                      "lose the {n}", "I don't want the {n}"]).format(n=nw)
    return req, new, f"'{name}' not in sounds"


def free_var(code, base):
    var, k = base, 2
    while re.search(rf"\b{var}\b", code):
        var, k = f"{base}{k}", k + 1
    return var


def declare(lines, var, inst, extra=""):
    end = max(i for i, line in enumerate(lines)
              if re.match(r"\w+\s*=\s*song\.(instrument|drums|tabla|tanpura)\(", line))
    lines.insert(end + 1, f'{var} = song.instrument("{inst}", volume=0.6{extra})')


def var_for(inst):
    base = {"acoustic_grand": "piano", "electric_piano_1": "keys", "nylon_guitar": "guitar", "steel_guitar": "guitar",
            "warm_pad": "pad2", "alto_sax": "sax", "tenor_sax": "sax", "choir_aahs": "choir", "voice_oohs": "voices",
            "brass_section": "brass", "pizzicato_strings": "pizz", "drawbar_organ": "organ"}.get(inst)
    return base or re.sub(r"_\d$", "", inst).split("_")[-1]


def e_add(rng, code):
    """Add an instrument that doubles the melody or holds the chords, in one section or everywhere."""
    lines = code.split("\n")
    d = decls(code)
    have = [n for _, n in d.values()]
    inst = rng.choice([x for x in MELODIC if x not in have])
    var = free_var(code, var_for(inst))
    src = "lead" if rng.random() < 0.6 and "lead" in d else ("chords" if "chords" in d else None)
    if src is None:
        return None
    secs = [s for s in section_blocks(lines)
            if any(only_var(lines, a, b, src) for a, b in statements(lines, s[1], s[2]))]
    if not secs:
        return None
    one = rng.random() < 0.6
    chosen = [rng.choice(secs)] if one else secs
    nw = w(rng, inst)
    what = "melody" if src == "lead" else rng.choice(["chords", "harmony"])
    if one:
        req = rng.choice(["add a {n} {w} in the {s}", "add {n} playing the {w} in the {s}", "put a {n} in the {s}",
                          "let a {n} join in the {s}", "I want a {n} {w} during the {s}"])
        req = req.format(n=nw, w=what, s=chosen[0][0])
    else:
        req = rng.choice(["add a {n}", "add a {n} {w}", "bring in a {n} playing the {w}", "can you add some {n}",
                          "add {n} to the song"]).format(n=nw, w=what)
    for _, s, e in sorted(chosen, key=lambda x: -x[1]):
        for a, b in reversed(statements(lines, s, e)):
            if only_var(lines, a, b, src):
                copy = [re.sub(rf"\b{src}\.", f"{var}.", line) for line in lines[a:b]]
                lines[b:b] = [re.sub(r',\s*loud="\w+"', "", line) for line in copy]
                break
    declare(lines, var, inst, rng.choice(["", ", reverb=0.3", ", pan=0.3", ", pan=-0.3, reverb=0.2"]))
    return req, "\n".join(lines), f"'{inst}' in sounds"


def e_groove(rng, code):
    lines = code.split("\n")
    idx = [i for i, line in enumerate(lines) if re.search(r'drums\.groove\("\w+"', line)]
    if not idx:
        return None
    new = rng.choice(list(GROOVE_WORDS))
    gw = rng.choice(GROOVE_WORDS[new])
    if rng.random() < 0.5:
        name, s, e = rng.choice([x for x in section_blocks(lines) if any(x[1] < i < x[2] for i in idx)])
        tgt = [i for i in idx if s < i < e]
        req = rng.choice(["make the drums in the {s} a {g} beat", "{g} drums in the {s}", "use a {g} groove in the {s}",
                          "the {s} needs a {g} beat", "change the {s} drums to {g}"]).format(s=name, g=gw)
    else:
        tgt = idx
        req = rng.choice(["make the drums play a {g} beat", "use a {g} groove", "{g} drums please",
                          "change the beat to {g}", "give it a {g} rhythm"]).format(g=gw)
    for i in tgt:
        lines[i] = re.sub(r'groove\("\w+"', f'groove("{new}"', lines[i])
    return req, "\n".join(lines), f"'groove(\"{new}\"' in code"


def e_kit(rng, code):
    lines = code.split("\n")
    i = next((i for i, line in enumerate(lines) if re.match(r'drums\s*=\s*song\.drums\("', line)), None)
    if i is None:
        return None
    new = rng.choice([k for k in KITS if f'"{k}"' not in lines[i]])
    lines[i] = re.sub(r'drums\("\w+"', f'drums("{new}"', lines[i])
    word = {"brush": "brushes", "orchestra": "orchestral", "power": "powerful"}.get(new, new)
    req = rng.choice(["use the {k} drum kit", "switch the drums to a {k} kit", "{k} drums", "change the kit to {k}"])
    return req.format(k=word), "\n".join(lines), f"'drums(\"{new}\"' in code"


def e_level(rng, code):
    d = {v: x for v, x in decls(code).items() if x[1] in WORDS}
    if not d:
        return None
    var = rng.choice(list(d))
    i, name = d[var]
    lines = code.split("\n")
    nw = w(rng, name)
    kind = rng.choice(["louder", "quieter", "left", "right", "reverb", "dry"])
    vol = float(get_kw(lines[i], "volume", 0.8))
    if kind == "louder":
        new = min(1.0, round(vol + 0.25, 2))
        if new == vol:
            return None
        key, req = "volume", rng.choice(["make the {n} louder", "turn up the {n}", "more {n}", "the {n} is too quiet"])
    elif kind == "quieter":
        new = max(0.1, round(vol - 0.25, 2))
        key, req = "volume", rng.choice(["make the {n} quieter", "turn down the {n}", "the {n} is too loud",
                                         "less {n}"])
    elif kind in ("left", "right"):
        new = rng.choice([0.4, 0.5, 0.6, 0.7]) * (-1 if kind == "left" else 1)
        key, req = "pan", rng.choice(["pan the {n} to the {k}", "put the {n} on the {k}", "move the {n} {k}",
                                      "the {n} should come from the {k}"])
    elif kind == "reverb":
        new = rng.choice([0.5, 0.6, 0.7])
        key, req = "reverb", rng.choice(["more reverb on the {n}", "make the {n} sound bigger", "add echo to the {n}",
                                         "put the {n} in a big hall"])
    else:
        new = 0.0
        key, req = "reverb", rng.choice(["no reverb on the {n}", "make the {n} dry", "less echo on the {n}"])
    lines[i] = set_kw(lines[i], key, new)
    check = f"re.search(r'\"{name}\"[^)]*{key}={new}', code) is not None"
    return req.format(n=nw, k=kind), "\n".join(lines), check


def e_remove_section(rng, code):
    lines = code.split("\n")
    secs = section_blocks(lines)
    if len(secs) < 3:
        return None
    name, s, e = rng.choice(secs)
    if sum(1 for x in secs if x[0] == name) > 1:
        return None
    while e < len(lines) and not lines[e].strip():
        e += 1
    del lines[s:e]
    lines = [line for line in lines if line.strip() != f'song.again("{name}")']
    req = rng.choice(["remove the {s}", "cut the {s}", "skip the {s}", "no {s}", "delete the {s} section",
                      "drop the {s} part", "I don't need the {s}"]).format(s=name)
    return req, "\n".join(lines), f"'{name}' not in sections"


def e_repeat(rng, code):
    lines = code.split("\n")
    secs = [x for x in section_blocks(lines) if x[0] not in ("intro", "outro")]
    if not secs:
        return None
    name, s, e = rng.choice(secs)
    if "cycles=" in lines[s] or "repeat=" in lines[s] or sum(1 for x in secs if x[0] == name) > 1:
        return None
    n = rng.choice([2, 2, 3, 4])
    lines[s] = lines[s].replace(f'section("{name}"', f'section("{name}", repeat={n}', 1)
    words = {2: ["twice", "two times"], 3: ["three times", "3 times"], 4: ["four times", "4 times"]}[n]
    req = rng.choice(["repeat the {s} {k}", "the {s} should happen {k}", "loop the {s} {k}",
                      "have the {s} {k}", "I want the {s} {k}"]).format(s=name, k=rng.choice(words))
    return req, "\n".join(lines), f"sections.count('{name}') == {n}"


def e_bridge(rng, code):
    """A new section of chords on one instrument, before or after an existing one."""
    if "verse_chords" not in code:
        return None
    lines = code.split("\n")
    name = rng.choice(["bridge", "breakdown", "interlude", "solo", "break"])
    if any(x[0] == name for x in section_blocks(lines)):
        return None
    d = decls(code)
    inst = rng.choice(["acoustic_grand", "electric_piano_1", "strings", "harp", "nylon_guitar", "warm_pad",
                       "acoustic_grand"])
    have = [v for v, (_, n) in d.items() if n == inst]
    if have:
        var = have[0]
    else:
        var = free_var(code, var_for(inst))
        declare(lines, var, inst)
    secs = section_blocks(lines)
    where, s, e = rng.choice([x for x in secs if x[0] != "intro"])
    before = rng.random() < 0.6 or where == "outro"
    octave = 3 if inst in ("acoustic_grand", "electric_piano_1", "nylon_guitar", "harp") else 4
    block = [f'with song.section("{name}"):', "    for name in verse_chords:",
             f"        {var}.chord(name, beats=4, octave={octave})"]
    if before:
        lines[s:s] = block + [""]
    else:
        lines[e:e] = [""] + block
    nw = w(rng, inst)
    req = rng.choice(["add a {b} with only {n} {p} the {s}", "put a {n} {b} {p} the {s}",
                      "add a quiet {b} {p} the {s}, just {n}", "insert a {b} {p} the {s} with {n} chords"])
    req = req.format(b=name, n=nw, p="before" if before else "after", s=where)
    op = "<" if before else ">"
    return req, "\n".join(lines), f"'{name}' in sections and sections.index('{name}') {op} sections.index('{where}')"


def e_song(rng, code):
    lines = code.split("\n")
    i = song_line(lines)
    kind = rng.choice(["master", "swing", "title"])
    if kind == "master":
        m = rng.choice(["clean", "warm", "cinematic", "loud", "lofi"])
        if f'master="{m}"' in lines[i]:
            return None
        lines[i] = set_kw(lines[i], "master", f'"{m}"')
        word = {"loud": "loud and punchy", "lofi": "lo-fi, like an old tape"}.get(m, m)
        req = rng.choice(["make it sound {m}", "a more {m} sound", "master it {m}"]).format(m=word)
        return req, "\n".join(lines), f"'master=\"{m}\"' in code"
    if kind == "swing":
        if "swing=" in lines[i] or "sa=" in lines[i]:
            return None
        lines[i] = set_kw(lines[i], "swing", rng.choice([0.15, 0.2, 0.25, 0.3]))
        req = rng.choice(["add some swing", "make it swing", "give it a swung feel", "more swing please"])
        return req, "\n".join(lines), "'swing=' in code"
    title = rng.choice(["Night Drive", "Sunday Morning", "Paper Boats", "Blue Hour", "First Light", "Old Town",
                        "Rainy Window", "Long Road Home", "Monsoon", "Glass City"])
    lines[i] = re.sub(r'Song\("[^"]*"', f'Song("{title}"', lines[i])
    if lines[0].startswith("# "):
        lines[0] = f"# {title}"
    req = rng.choice(["call it {t}", "rename the song to {t}", "the title should be {t}", "name it \"{t}\""])
    return req.format(t=title), "\n".join(lines), f"'Song(\"{title}\"' in code"


def e_raga(rng, code):
    lines = code.split("\n")
    i = song_line(lines)
    if "raga=" not in lines[i]:
        return None
    if rng.random() < 0.6:
        new = rng.choice([r for r in RAGAS if f'raga="{r}"' not in lines[i]])
        lines[i] = set_kw(lines[i], "raga", f'"{new}"')
        req = rng.choice(["change the raga to {r}", "use raga {r}", "make it raag {r}", "switch to {r}"]).format(r=new)
        return req, "\n".join(lines), f"'raga=\"{new}\"' in code"
    new = rng.choice([t for t in TAALS if f'taal="{t}"' not in lines[i]])
    lines[i] = set_kw(lines[i], "taal", f'"{new}"')
    req = rng.choice(["change the taal to {t}", "use {t} taal", "play it in {t}"]).format(t=new)
    return req, "\n".join(lines), f"'taal=\"{new}\"' in code"


EDITS = [(e_tempo, 3), (e_swap, 5), (e_remove, 3), (e_add, 5), (e_groove, 3), (e_kit, 1), (e_level, 3),
         (e_remove_section, 2), (e_repeat, 2), (e_bridge, 2), (e_song, 2), (e_raga, 2)]


# ---------------------------------------------------------------- new songs

def new_song(rng):
    """A request for a new song. The answer is the reader's starter song with every stated wish put right, so the
    model learns to fix what the reader missed, not to rewrite melodies at random."""
    c = Choices(style=rng.choice(STYLES), mood=rng.choice(MOODS))
    c.seconds = rng.choice([20, 30, 30, 45, 60])
    adds, check = [], []
    if c.style == "indian":
        if rng.random() < 0.5:
            c.raga = rng.choice(RAGAS)
            adds.append(rng.choice([f"in raga {c.raga}", f"raag {c.raga}"]))
            check.append(f"'raga=\"{c.raga}\"' in code")
        if rng.random() < 0.3:
            c.taal = rng.choice(TAALS)
            adds.append(f"in {c.taal}")
    else:
        if rng.random() < 0.5:
            c.lead = rng.choice(MELODIC)
            adds.append(rng.choice(["with a {n} melody", "with {n}", "featuring {n}", "{n} lead"]).format(n=w(rng, c.lead)))
            check.append(f"'{c.lead}' in sounds")
        if rng.random() < 0.2:
            c.bass = rng.choice(BASSES[:4])
            adds.append(f"with {w(rng, c.bass)}")
            check.append(f"'{c.bass}' in sounds")
        if rng.random() < 0.2:
            c.extra = [rng.choice(MELODIC)]
            adds.append(f"and some {w(rng, c.extra[0])}")
            check.append(f"'{c.extra[0]}' in sounds")
        if rng.random() < 0.15 and c.style not in ("cinematic", "ambient"):
            c.groove = rng.choice(list(GROOVE_WORDS))
            adds.append(f"with a {rng.choice(GROOVE_WORDS[c.groove])} beat")
            check.append(f"'{c.groove}' in code")
        if rng.random() < 0.15:
            c.ambience = rng.choice(list(AMB_WORDS))
            adds.append(f"with {rng.choice(AMB_WORDS[c.ambience])} in the background")
        if rng.random() < 0.1:
            c.drums = False
            adds.append("no drums")
            check.append("'song.drums(' not in code")
    if rng.random() < 0.3:
        c.tempo = rng.randrange(60, 170, 2)
        adds.append(f"at {c.tempo} bpm")
        check.append(f"tempo == {c.tempo}")
    said_seconds = rng.random() < 0.3
    if said_seconds:
        adds.append(f"about {int(c.seconds)} seconds")
    rng.shuffle(adds)
    scene = [x for x in SCENES if x[1] == c.style and x[2] == c.mood]
    if scene and rng.random() < 0.6:
        req, scene_used = rng.choice(scene)[0], True
    else:
        scene_used = False
        req = f"{rng.choice(MOOD_WORDS[c.mood])} {rng.choice(STYLE_WORDS[c.style])}"
    if adds:
        req += (", " if rng.random() < 0.5 else " ") + ", ".join(adds)
    req = (rng.choice(["", "a ", "make a ", "I want a ", "write a ", "compose a "]) + req) if not scene_used else (rng.choice(["", "make ", "I need ", "write ", "something for "]) + req.removeprefix("music for ").removeprefix("a ") if rng.random() < 0.5 else req)
    req = re.sub(r"\ba ([aeiou])", r"an \1", req)
    got = read(req)
    start = make(got)
    fixed = dataclasses.replace(got, style=c.style, mood=c.mood, extra=list(got.extra), notes=list(got.notes))
    if (fixed.style, fixed.mood) != (got.style, got.mood):      # the reader picked another style: drop its defaults
        for f in ("lead", "bass", "groove", "ambience", "tempo", "raga", "taal", "chords"):
            setattr(fixed, f, None)
    for f in ("lead", "bass", "groove", "ambience", "tempo", "raga", "taal"):
        if getattr(c, f) is not None:
            setattr(fixed, f, getattr(c, f))
    if c.extra:
        fixed.extra = list(c.extra)
    if not c.drums:
        fixed.drums = False
    if said_seconds:
        fixed.seconds = c.seconds
    return req, start, make(fixed), " and ".join(check) or "True"


# ---------------------------------------------------------------- main

def random_song(rng):
    c = Choices(style=rng.choice(STYLES), mood=rng.choice(MOODS), seconds=rng.choice([20, 30, 30, 45]),
                seed=rng.randint(1, 10_000))
    if c.style != "indian" and rng.random() < 0.3:
        c.lead = rng.choice(MELODIC)
    if c.style != "indian" and rng.random() < 0.15:
        c.extra = [rng.choice(MELODIC)]
    if rng.random() < 0.15:
        c.ambience = rng.choice(list(AMB_WORDS))
    return make(c)


def one(rng, banned):
    if rng.random() < 0.3:
        req, start, target, check = new_song(rng)
        kind = "new"
        if target == start and rng.random() < 0.7:     # the reader got it all: keep only a few of these
            return None
    else:
        start = random_song(rng)
        fns, weights = zip(*EDITS)
        r = rng.choices(fns, weights)[0](rng, start)
        if r is None:
            return None
        req, target, check = r
        if rng.random() < 0.15:          # two changes in one request
            r2 = rng.choices(fns, weights)[0](rng, target)
            if r2 is None or r2[0].split()[0] == req.split()[0]:
                return None
            req, target, check = f"{req} and {r2[0]}", r2[1], f"({check}) and ({r2[2]})"
        kind = "edit"
    if req.lower().strip() in banned or (kind == "edit" and target.strip() == start.strip()):
        return None
    j = ai.check_reply("```python\n" + target + "\n```", check, start)
    if not (j["ok"] and j["done"]):
        return {"reject": True, "kind": kind, "request": req, "error": j.get("error"), "done": j["done"]}
    return {"kind": kind, "request": req, "start": start, "target": j["code"], "check": check}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=3000)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("-o", "--out", default="data/train.jsonl")
    a = ap.parse_args()
    from cases import cases
    banned = {c["request"].lower().strip() for c in cases()}
    rng = random.Random(a.seed)
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    kept = rejected = 0
    reasons = {}
    with open(a.out, "w", encoding="utf-8") as f:
        while kept < a.n:
            ex = one(rng, banned)
            if ex is None:
                continue
            if ex.get("reject"):
                rejected += 1
                key = (ex["kind"], (ex["error"] or f"check {ex['done']}")[:70], ex["request"][:40])
                reasons[key[:2]] = reasons.get(key[:2], 0) + 1
                continue
            f.write(json.dumps(ex) + "\n")
            kept += 1
            if kept % 250 == 0:
                print(f"{kept} kept, {rejected} refused", flush=True)
    print(f"done: {kept} kept, {rejected} refused by Tonic or their check")
    for k, v in sorted(reasons.items(), key=lambda x: -x[1])[:12]:
        print(f"  {v:4}  {k}")


if __name__ == "__main__":
    main()
