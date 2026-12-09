"""
Tuned tabla, synthesized in code (modal synthesis, no recorded audio).

Dayan (right drum): the syahi makes its modes nearly harmonic (1, 2, 3, 4, 5 x f0), so it is tuned to Sa.
Bayan (left bass drum): a low membrane whose pitch glides up under palm pressure (the 'ghe' gamak).

Each stroke = a few exponentially decaying resonances + a filtered noise transient. Strokes are rendered at two
dynamics with two round-robin variations each, written as 24-bit WAVs, and mapped in an .sfz instrument that
sfizz plays. One new dayan stroke chokes the previous one (as on the real drum); same for the bayan.

    python tabla_synth.py 277.18 out_dir      # build a set for a dayan tuned to 277.18 Hz
"""
from __future__ import annotations

import cmath
import math
import os
import random
import struct
import sys
import wave
import zlib

SR = 48000
RECIPE_VERSION = 4

# Key layout (shared with riyaz.STROKES; tun and ra get keys of their own here)
KEYS = {"na": 60, "ka": 61, "ti": 62, "tin": 63, "ge": 64, "tun": 65, "ra": 66}
SYNTH_OVERRIDES = {"tun": [65], "tu": [65], "ra": [66], "ri": [66]}

# Ideal-membrane mode ratios (Bessel zeros / first zero): the inharmonic 'skin' of the drum
MEMBRANE = [1.594, 2.136, 2.296, 2.653, 2.918, 3.156, 3.501]

# Each stroke:
#   harm:   [(amp, decay s)] for harmonics 1..n of the drum's f0 (each split into a beating pair)
#   skin:   (amp, decay s) for the inharmonic membrane modes
#   noise:  (amp, decay s, low Hz, high Hz)  finger / palm contact
#   drop:   pitch drop at the strike (relative), glide: (rise, time s) palm glide (bayan)
#   length, peak
STROKES = {
    "na":  dict(drum="dayan", harm=[(.18, .16), (1.0, .32), (.62, .24), (.40, .17), (.24, .11), (.12, .07)],
                skin=(.30, .035), noise=(.85, .010, 1500, 7500), drop=.030, length=.9, peak=.80),
    "tin": dict(drum="dayan", harm=[(.45, .32), (.80, .38), (.45, .26), (.25, .18), (.12, .11)],
                skin=(.28, .045), noise=(.55, .008, 900, 5500), drop=.025, length=1.1, peak=.72),
    "tun": dict(drum="dayan", harm=[(1.0, .65), (.35, .32), (.12, .18), (.05, .11)],
                skin=(.25, .060), noise=(.40, .012, 200, 2500), drop=.020, length=1.4, peak=.72),
    "ti":  dict(drum="dayan", harm=[(.40, .035), (.30, .028), (.15, .020), (.08, .015)],
                skin=(.55, .030), noise=(.95, .015, 300, 3200), drop=.010, length=.22, peak=.60),
    "ra":  dict(drum="dayan", harm=[(.35, .030), (.32, .024), (.18, .018), (.10, .013)],
                skin=(.50, .026), noise=(.90, .012, 500, 4200), drop=.010, length=.2, peak=.50),
    "ge":  dict(drum="bayan", harm=[(1.0, .55), (.28, .22), (.12, .12)], skin=(.45, .16),
                noise=(.45, .012, 70, 1200), drop=0.0, glide=(.08, .10), length=1.3, peak=.90),
    "ka":  dict(drum="bayan", harm=[(.50, .045)], skin=(.55, .035),
                noise=(1.0, .030, 100, 1600), drop=.010, length=.22, peak=.66),
}
LAYERS = [(0, 79, .55, .55), (80, 127, 1.0, 1.0)]   # (lovel, hivel, gain, brightness)
ROUND_ROBIN = 2


def _onepole(fc: float) -> float:
    return 1 - math.exp(-2 * math.pi * fc / SR)


def render_stroke(name: str, dayan_hz: float, bayan_hz: float, gain: float, bright: float, seed: int):
    st = STROKES[name]
    rng = random.Random(seed)
    f0 = dayan_hz if st["drum"] == "dayan" else bayan_hz
    n = int(st["length"] * SR)
    var = lambda x, r: x * (1 + rng.uniform(-r, r))
    parts = []                                   # [freq ratio, amp, decay multiplier, phasor]
    for h, (amp, dec) in enumerate(st["harm"], 1):
        a = var(amp, .06) * (bright ** ((h - 1) * .5))
        d = var(dec, .08)
        split = var(.0035, .3) * (1 if st["drum"] == "dayan" else .5)
        for sgn in (-1, 1):                      # degenerate mode pair -> slow beating
            parts.append([h * (1 + sgn * split), a / 2, math.exp(-1 / (d * SR)), complex(0, 1)])
    s_amp, s_dec = st["skin"]
    for k, r in enumerate(MEMBRANE):
        a = var(s_amp, .15) / (1 + k * .55) * (bright ** (k * .3))
        d = var(s_dec, .1) / (1 + k * .15)
        parts.append([r * var(1, .01), a, math.exp(-1 / (d * SR)), complex(0, 1)])
    n_amp, n_dec, lo, hi = st["noise"]
    c_lo, c_hi = _onepole(hi * (0.6 + 0.4 * bright)), _onepole(lo)
    n_mul, n_env = math.exp(-1 / (n_dec * SR)), n_amp * (0.55 + 0.45 * bright)
    rise, rise_t = st.get("glide", (0, 1))
    drop = st["drop"]
    out = [0.0] * n
    lp = lp2 = 0.0
    step = 32
    for i0 in range(0, n, step):
        t = i0 / SR
        bend = (1 + drop * math.exp(-t / 0.035)) * (1 + rise * (1 - math.exp(-t / rise_t)))
        rots = [cmath.exp(complex(0, 2 * math.pi * f0 * p[0] * bend / SR)) * p[2] for p in parts]
        for i in range(i0, min(n, i0 + step)):
            s = 0.0
            for p, r in zip(parts, rots):
                p[3] *= r
                s += p[1] * p[3].real
            x = rng.uniform(-1, 1) * n_env
            n_env *= n_mul
            lp += c_lo * (x - lp)                # low-pass at 'high'
            lp2 += c_hi * (lp - lp2)             # subtract a low-pass at 'low' -> band-pass
            out[i] = s + (lp - lp2) * 2.2
    # skin buzz: contact noise riding on the drum's own vibration
    buzz = st.get("buzz", .10 if st["drum"] == "dayan" else .14)
    u = 0.0
    c_b = _onepole(3500)
    for i in range(n):
        u += c_b * (rng.uniform(-1, 1) - u)
        out[i] *= 1 + buzz * u
    # gentle saturation of the attack (skin + finger are not linear)
    m = max(abs(v) for v in out) or 1.0
    drive = 1.5
    out = [math.tanh(drive * v / m) / math.tanh(drive) for v in out]
    # small computed room: early reflections + a short diffuse tail
    tail = int(0.18 * SR)
    out += [0.0] * tail
    dry = out[:]
    for ms, g in ((2.9, .30), (5.3, -.24), (7.7, .19), (11.3, -.14), (13.9, .10)):
        d = int(ms * SR / 1000)
        for i in range(d, len(out)):
            out[i] += g * dry[i - d]
    for ms, fb in ((29.7, .5), (37.1, .45)):
        d = int(ms * SR / 1000)
        buf = [0.0] * len(out)
        for i in range(len(out)):
            buf[i] = dry[i] + (fb * buf[i - d] if i >= d else 0.0)
        for i in range(len(out)):
            out[i] += .06 * buf[i]
    # microphone noise floor (~ -66 dBFS)
    nz = 0.0
    c_n = _onepole(6000)
    m = max(abs(v) for v in out) or 1.0
    for i in range(len(out)):
        nz += c_n * (rng.uniform(-1, 1) - nz)
        out[i] = out[i] / m + nz * 0.0012
    n = len(out)
    a_n, f_n = int(0.0003 * SR), int(0.02 * SR)
    for i in range(a_n):
        out[i] *= i / a_n
    for i in range(f_n):
        out[n - 1 - i] *= i / f_n
    m = max(abs(v) for v in out) or 1.0
    k = st["peak"] * gain / m
    return [v * k for v in out]


def write_wav(path: str, data):
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(3)
        w.setframerate(SR)
        buf = bytearray()
        for v in data:
            iv = int(max(-1.0, min(1.0, v)) * 8388607)
            buf += struct.pack("<i", iv)[:3]
        w.writeframes(bytes(buf))


def bayan_for(dayan_hz: float) -> float:
    b = dayan_hz / 2.75
    while b < 85:
        b *= 2 ** (1 / 12)
    while b > 125:
        b /= 2 ** (1 / 12)
    return b


def dayan_for_sa(sa_hz: float) -> float:
    """Put Sa in the range a dayan is usually tuned to (about 240-370 Hz)."""
    f = sa_hz
    while f < 240:
        f *= 2
    while f >= 370:
        f /= 2
    return f


def build(dayan_hz: float, out_dir: str) -> str:
    """Render every stroke for this tuning and write tabla.sfz; returns the .sfz path (cached)."""
    sfz = os.path.join(out_dir, "tabla.sfz")
    stamp = os.path.join(out_dir, "VERSION")
    if os.path.exists(sfz) and os.path.exists(stamp) and open(stamp).read().strip() == str(RECIPE_VERSION):
        return sfz
    os.makedirs(out_dir, exist_ok=True)
    bayan_hz = bayan_for(dayan_hz)
    lines = ["// Synthesized tuned tabla (tonic/tabla_synth.py)",
             f"// dayan {dayan_hz:.2f} Hz, bayan {bayan_hz:.2f} Hz", "",
             "<global> loop_mode=one_shot ampeg_attack=0 ampeg_release=0.06", ""]
    for name, spec in STROKES.items():
        drum = spec["drum"]
        grp = 1 if drum == "dayan" else 2
        lines.append(f"<group> key={KEYS[name]} group={grp} off_by={grp} off_mode=normal "
                     f"seq_length={ROUND_ROBIN}")
        for li, (lo, hi, gain, bright) in enumerate(LAYERS):
            for rr in range(ROUND_ROBIN):
                fn = f"{name}_v{li + 1}_rr{rr + 1}.wav"
                seed = zlib.crc32(f"{name}{li}{rr}{RECIPE_VERSION}".encode())
                write_wav(os.path.join(out_dir, fn),
                          render_stroke(name, dayan_hz, bayan_hz, gain, bright, seed))
                lines.append(f"<region> lovel={lo} hivel={hi} seq_position={rr + 1} sample={fn}")
        lines.append("")
    with open(sfz, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    with open(stamp, "w") as f:
        f.write(str(RECIPE_VERSION))
    return sfz


if __name__ == "__main__":
    hz = float(sys.argv[1]) if len(sys.argv) > 1 else 277.18
    print(build(hz, sys.argv[2] if len(sys.argv) > 2 else os.path.join("cache", "tabla", f"{hz:.2f}")))
