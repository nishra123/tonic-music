"""
Riyaz layer for Tonic: Hindustani practice accompaniment in code (in the spirit of iShala-style apps).

    sa C# +12            tonic pitch (+ fine tune in cents)
    raga yaman           allowed swaras, aaroh / avroh (drives lehra + swarmandal, warns on stray notes)
    taal teental         cycle length (avart), vibhags, theka bols
    tempo madhya         laya names or BPM (1 beat = 1 matra)

    tabla:      theka            theka*4   theka:dugun*2   theka*3 tihai
    tanpura:    drone            (instrument option:  tuning pa|ma|ni|komal_ni   pluck 1.1)
    harmonium:  lehra            lehra*8
    swarmandal: strum            strum*4
    accelerate 4 max 180         (in a section: +4 BPM every avart, capped)
"""
from __future__ import annotations

import re

# --------------------------------------------------------------------------- laya

LAYA = {"ati_vilambit": 30, "vilambit": 45, "madhya_vilambit": 65, "madhya": 90,
        "madhya_drut": 120, "drut": 160, "ati_drut": 260}

# --------------------------------------------------------------------------- sargam

# S r R g G m M P d D n N  (lower case = komal; M = tivra Ma)  ^ = upper octave, , = lower octave
SWARA = {"S": 0, "r": 1, "R": 2, "g": 3, "G": 4, "m": 5, "M": 6, "P": 7, "d": 8, "D": 9, "n": 10, "N": 11}
SWARA_NAME = {0: "Sa", 1: "komal Re", 2: "Re", 3: "komal Ga", 4: "Ga", 5: "Ma", 6: "tivra Ma",
              7: "Pa", 8: "komal Dha", 9: "Dha", 10: "komal Ni", 11: "Ni"}
SARGAM_RE = re.compile(r"^([SrRgGmMPdDnN])([\^,]*)$")


def sargam(tok: str) -> int | None:
    """Semitones from Sa (madhya saptak), or None if the token is not a swara."""
    m = SARGAM_RE.match(tok)
    if not m:
        return None
    marks = m.group(2)
    return SWARA[m.group(1)] + 12 * (marks.count("^") - marks.count(","))


def swaras(text: str) -> list[int]:
    out = []
    for t in text.split():
        v = sargam(t)
        if v is None:
            raise ValueError(f"'{t}' is not a swara")
        out.append(v)
    return out


# --------------------------------------------------------------------------- ragas

RAGAS = {
    # name: (thaat, aaroh, avroh)
    "yaman": ("kalyan", "N, R G M D N S^", "S^ N D P M G R S"),
    "bhupali": ("kalyan", "S R G P D S^", "S^ D P G R S"),
    "hamsadhwani": ("bilawal", "S R G P N S^", "S^ N P G R S"),
    "bilawal": ("bilawal", "S R G m P D N S^", "S^ N D P m G R S"),
    "durga": ("bilawal", "S R m P D S^", "S^ D P m R S"),
    "bihag": ("bilawal", "N, S G m P N S^", "S^ N D P M G m G R S"),
    "khamaj": ("khamaj", "S G m P D N S^", "S^ n D P m G R S"),
    "desh": ("khamaj", "S R m P N S^", "S^ n D P m G R S"),
    "kafi": ("kafi", "S R g m P D n S^", "S^ n D P m g R S"),
    "bageshri": ("kafi", "n, S g m D n S^", "S^ n D m g R S"),
    "malkauns": ("bhairavi", "S g m d n S^", "S^ n d m g S"),
    "bhairav": ("bhairav", "S r G m P d N S^", "S^ N d P m G r S"),
    "ahir_bhairav": ("bhairav", "S r G m P D n S^", "S^ n D P m G r S"),
    "bhairavi": ("bhairavi", "S r g m P d n S^", "S^ n d P m g r S"),
    "todi": ("todi", "S r g M d N S^", "S^ N d M g r S"),
    "marwa": ("marwa", "N, r G M D N S^", "S^ N D M G r S"),
    "puriya_dhanashri": ("poorvi", "N, r G M d N S^", "S^ N d P M G r S"),
    "darbari": ("asavari", "S R g m P d n S^", "S^ d n P m P g m R S"),
    "kirwani": ("-", "S R g m P d N S^", "S^ N d P m g R S"),
    "charukeshi": ("-", "S R G m P d n S^", "S^ n d P m G R S"),
}
RAGA_ALIASES = {"kalyan": "yaman", "yaman_kalyan": "yaman", "bhoopali": "bhupali", "bhopali": "bhupali",
                "hansadhwani": "hamsadhwani", "malkaush": "malkauns", "darbari_kanada": "darbari",
                "miyan_ki_todi": "todi", "bhairavi_thaat": "bhairavi", "puriya": "puriya_dhanashri",
                "kirvani": "kirwani"}


def raga(name: str):
    key = name.lower().replace("-", "_")
    key = RAGA_ALIASES.get(key, key)
    if key not in RAGAS:
        raise KeyError(name)
    thaat, up, down = RAGAS[key]
    a, b = swaras(up), swaras(down)
    return key, a, b, {v % 12 for v in a + b}


# --------------------------------------------------------------------------- taals

# theka: one token per matra; '.' splits a matra into equal strokes; '-' is a rest
TAALS = {
    "teental": (16, [4, 4, 4, 4], ["X", "2", "0", "3"],
                "dha dhin dhin dha  dha dhin dhin dha  dha tin tin ta  ta dhin dhin dha"),
    "tilwada": (16, [4, 4, 4, 4], ["X", "2", "0", "3"],
                "dha ti.ra.ki.ta dhin dhin  dha dha tin tin  ta ti.ra.ki.ta dhin dhin  dha dha dhin dhin"),
    "jhoomra": (14, [3, 4, 3, 4], ["X", "2", "0", "3"],
                "dhin -.dha ti.ra.ki.ta  dhin dhin dha.ge ti.ra.ki.ta  tin -.ta ti.ra.ki.ta  "
                "dhin dhin dha.ge ti.ra.ki.ta"),
    "deepchandi": (14, [3, 4, 3, 4], ["X", "2", "0", "3"],
                   "dha dhin -  dha dha tin -  ta tin -  dha dha dhin -"),
    "ada_chautaal": (14, [2, 2, 2, 2, 2, 2, 2], ["X", "2", "0", "3", "0", "4", "0"],
                     "dhin ti.ra.ki.ta  dhi na  tu na  kat ta  ti.ra.ki.ta dhi  na dhi  dhi na"),
    "dhamar": (14, [5, 2, 3, 4], ["X", "2", "0", "3"], "ka dhi ta dhi ta  dha -  ga ti ta  ti ta ta -"),
    "ektaal": (12, [2, 2, 2, 2, 2, 2], ["X", "0", "2", "0", "3", "4"],
               "dhin dhin  dha.ge ti.ra.ki.ta  tu na  kat ta  dha.ge ti.ra.ki.ta  dhi na"),
    "chautaal": (12, [2, 2, 2, 2, 2, 2], ["X", "0", "2", "0", "3", "4"],
                 "dha dha  din ta  ki.ta dha  din ta  ti.ta ka.ta  ga.di ga.na"),
    "jhaptaal": (10, [2, 3, 2, 3], ["X", "2", "0", "3"], "dhi na  dhi dhi na  ti na  dhi dhi na"),
    "sooltaal": (10, [2, 2, 2, 2, 2], ["X", "0", "2", "3", "0"],
                 "dha dha  din ta  ki.ta dha  ti.ta ka.ta  ga.di ga.na"),
    "keherwa": (8, [4, 4], ["X", "0"], "dha ge na ti  na ka dhi na"),
    "rupak": (7, [3, 2, 2], ["0", "1", "2"], "tin tin na  dhi na  dhi na"),
    "teevra": (7, [3, 2, 2], ["X", "2", "3"], "dha din ta  ti.ta ka.ta  ga.di ga.na"),
    "dadra": (6, [3, 3], ["X", "0"], "dha dhi na  dha ti na"),
}
TAAL_ALIASES = {"tintal": "teental", "teentaal": "teental", "trital": "teental", "tintaal": "teental",
                "ektal": "ektaal", "jhaptal": "jhaptaal", "jhap": "jhaptaal", "roopak": "rupak",
                "rupaktaal": "rupak", "kaharwa": "keherwa", "keharwa": "keherwa", "kehrwa": "keherwa",
                "dipchandi": "deepchandi", "chartal": "chautaal", "chautal": "chautaal",
                "adachautal": "ada_chautaal", "ada_chautal": "ada_chautaal", "jhumra": "jhoomra",
                "tilwara": "tilwada", "sultaal": "sooltaal", "sultal": "sooltaal", "tivra": "teevra"}


def taal(name: str):
    key = name.lower().replace("-", "_")
    key = TAAL_ALIASES.get(key, key)
    if key not in TAALS:
        raise KeyError(name)
    matras, vibhags, marks, theka = TAALS[key]
    toks = theka.split()
    assert len(toks) == matras, key
    assert sum(vibhags) == matras, key
    return key, matras, vibhags, marks, toks


# --------------------------------------------------------------------------- tabla strokes (GM kit mapping)

# Single strokes -> GM percussion keys (dayan = right drum, bayan = left bass drum)
STROKES = {
    "na": 60, "ta": 60,                       # dayan rim, bright
    "tin": 63, "tun": 63, "tu": 63,           # dayan open, ringing
    "ti": 62, "te": 62, "ra": 62, "ri": 62, "di": 62,   # dayan closed, dead
    "ge": 64, "ga": 64, "ghe": 64,            # bayan open bass
    "ka": 61, "ke": 61, "ki": 61, "kat": 61, "kit": 61,  # bayan slap, dead
}
COMPOSITE = {"dha": ["na", "ge"], "dhin": ["tin", "ge"], "dhi": ["tin", "ge"], "din": ["tin", "ge"],
             "dhe": ["te", "ge"]}


def bol_keys(bol: str, overrides: dict | None = None) -> list[int] | None:
    b = bol.lower()
    if overrides and b in overrides:
        return list(overrides[b])
    if b in COMPOSITE:
        return [STROKES[s] if not overrides or s not in overrides else overrides[s][0] for s in COMPOSITE[b]]
    if b in STROKES:
        return [STROKES[b]]
    return None


def is_bol(tok: str) -> bool:
    return tok.lower() in STROKES or tok.lower() in COMPOSITE


# --------------------------------------------------------------------------- generators
# Each returns (events, length_in_matras); an event is (start, dur, [keys], velocity, gate)

def theka(taal_name: str, cycles: int, layakari: int = 1, overrides=None, base_vel: int = 88):
    key, matras, vibhags, marks, toks = taal(taal_name)
    sam_vibhag_starts = []
    pos = 0
    for v in vibhags:
        sam_vibhag_starts.append(pos)
        pos += v
    ev = []
    step = 1.0 / layakari
    for c in range(cycles):
        for rep in range(layakari):
            for i, tok in enumerate(toks):
                t0 = c * matras + (rep * matras + i) * step
                subs = tok.split(".")
                for j, s in enumerate(subs):
                    if s == "-":
                        continue
                    keys = bol_keys(s, overrides)
                    if keys is None:
                        raise ValueError(f"unknown bol '{s}' in {key}")
                    vel = base_vel
                    if i == 0 and rep == 0:
                        vel += 18                       # sam
                    elif i in sam_vibhag_starts:
                        vel += 8                        # tali / khali
                    if len(subs) > 1:
                        vel -= 12 if j else 4           # light filler strokes
                    d = step / len(subs)
                    ev.append((t0 + j * d, d, keys, min(127, vel), 0.9))
    return ev, cycles * matras


def tihai(taal_name: str, overrides=None, base_vel: int = 92):
    """One avart: theka until the tihai starts, then 'dha tirakita dha' x3 whose last dha lands on the next sam."""
    key, matras, vibhags, marks, toks = taal(taal_name)
    phrase = [("dha", 1.0), ("ti", .25), ("ra", .25), ("ki", .25), ("ta", .25), ("dha", 1.0)]
    plen = sum(d for _, d in phrase)                    # 3 matras
    gap = 1.0 if matras >= 10 else 0.0
    span = 3 * plen + 2 * gap - 1.0                     # first stroke -> final dha onset
    scale = min(1.0, matras / span)
    start = matras - span * scale
    ev, _ = theka(taal_name, 1, 1, overrides, base_vel - 6)
    ev = [e for e in ev if e[0] < start - 1e-6]
    t = start
    for r in range(3):
        for i, (b, d) in enumerate(phrase):
            last = r == 2 and i == len(phrase) - 1
            vel = base_vel + (22 if last else 10 if i == 0 else 0)
            ev.append((t, d * scale, bol_keys(b, overrides), min(127, vel), 0.9))
            t += d * scale
        t += gap * scale
    return ev, matras


TANPURA_TUNING = {"pa": "P,", "ma": "m,", "ni": "N,", "komal_ni": "n,", "dha": "D,"}


def tanpura(length: float, bpm: float, tuning: str = "pa", pluck_s: float = 1.05, base_vel: int = 78):
    """Four-string tanpura cycle (Pa/Ma/Ni, Sa, Sa, low Sa) independent of the taal, in beats."""
    first = TANPURA_TUNING.get(tuning.lower())
    if first is None:
        raise ValueError(f"tanpura tuning must be one of {', '.join(TANPURA_TUNING)}")
    strings = [sargam(first), 0, 0, -12]
    gaps = [1.0, 1.0, 1.0, 1.55]
    beat = bpm / 60.0 * pluck_s                         # beats per pluck unit
    ev, t, i = [], 0.0, 0
    while t < length - 1e-6:
        s = strings[i % 4]
        nxt = gaps[i % 4] * beat
        # repeated Sa strings retrigger each other; the others ring through the cycle
        dur = nxt if i % 4 == 1 else min(3.6 * beat, length - t + 2 * beat)
        vel = base_vel + (6 if i % 4 in (0, 3) else 0)
        ev.append((t, dur, [s], vel, 1.0))
        t += nxt
        i += 1
    return ev, length


def lehra(raga_name: str, taal_name: str, cycles: int, base_vel: int = 80):
    """A repeating nagma: aaroh up to tar Sa in the first half of the avart, avroh down to Sa by the end."""
    _, up, down, _ = raga(raga_name)
    _, matras, vibhags, marks, _ = taal(taal_name)
    seq = up + [n for n in down[1:]]
    if seq[0] != 0:
        seq = [0] + seq
    if len(seq) > matras:
        idx = [round(i * (len(seq) - 1) / (matras - 1)) for i in range(matras)]
        line = [(seq[k], 1.0) for k in idx]
    else:
        # hold the turning points longer
        extra = matras - len(seq)
        durs = [1.0] * len(seq)
        top = max(range(len(seq)), key=lambda k: seq[k])
        for k in range(extra):
            durs[[0, top, len(seq) - 1][k % 3]] += 1.0
        line = list(zip(seq, durs))
    ev = []
    for c in range(cycles):
        t = c * matras
        for i, (n, d) in enumerate(line):
            vel = base_vel + (10 if i == 0 else 0)
            ev.append((t, d, [n], vel, 0.97))
            t += d
    return ev, cycles * matras


def strum(raga_name: str, taal_name: str, cycles: int, bpm: float, base_vel: int = 62):
    """Swarmandal glissando over the raga's notes (two octaves) on every sam."""
    _, up, _, scale = raga(raga_name)
    _, matras, *_ = taal(taal_name)
    notes = sorted({n % 12 for n in up} | {0})
    strings = [n for n in notes] + [n + 12 for n in notes] + [24]
    gap = bpm / 60.0 * 0.055                            # 55 ms between strings, in beats
    ev = []
    for c in range(cycles):
        t0 = c * matras
        for k, n in enumerate(strings):
            ev.append((t0 + k * gap, min(matras, 6.0), [n], base_vel + k, 1.0))
    return ev, cycles * matras


GENERATORS = ("theka", "tihai", "drone", "lehra", "strum")
GEN_ITEM = re.compile(r"^(theka|tihai|drone|lehra|strum)(?::(\w+))?(?:\*(\d+))?$")
LAYAKARI = {"thah": 1, "barabar": 1, "dugun": 2, "tigun": 3, "chaugun": 4}


def is_generator_line(text: str) -> bool:
    toks = text.split()
    return bool(toks) and all(GEN_ITEM.match(t) for t in toks)
