"""Read a plain-words request ("sad lo-fi with piano and rain, 45 seconds") into compose.Choices.

No AI: it looks for words it knows (styles, moods, tempo, length, key, instruments, ragas, ambience) and says
what it understood, so the playground can show it. Words it does not know are ignored.

    from tonicmusic.prompt import read
    choices = read("energetic rock with guitar solo, 140 bpm, 30 seconds")
    choices.notes   # ['style rock', 'mood energetic', 'tempo 140 BPM', 'length 30 s', ...]
"""
from __future__ import annotations

import re

from . import api
from . import catalog as C
from . import riyaz as R
from .compose import AMBIENCE, MOODS, NAMES, STYLE_LABEL, STYLES, Choices

STYLE_WORDS = {
    "lofi": ["lo-fi", "lofi", "lo fi", "chillhop", "chill hop", "study beat", "study music", "beats to study"],
    "rock": ["rock", "metal", "punk", "grunge", "guitar band", "garage"],
    "edm": ["edm", "house", "techno", "dance", "club", "electronic", "trance", "rave", "dubstep"],
    "hiphop": ["hip hop", "hip-hop", "hiphop", "rap", "trap", "boom bap", "beat for rapping"],
    "jazz": ["jazz", "swing", "bebop", "smooth jazz", "blues", "lounge"],
    "cinematic": ["march", "marching", "military", "cinematic", "orchestral", "orchestra", "epic", "film", "movie", "trailer", "soundtrack",
                  "score", "symphonic"],
    "ambient": ["ambient", "meditation", "sleep", "relaxing", "relaxation", "spa", "drone", "yoga"],
    "folk": ["folk", "acoustic", "country", "campfire", "bluegrass", "singer songwriter"],
    "indian": ["indian", "raga", "raag", "hindustani", "carnatic", "sitar", "tabla", "bollywood classical",
               "classical indian", "indian classical", "riyaz"],
    "pop": ["pop", "radio", "catchy", "chart", "funk", "funky", "disco", "rnb", "r&b", "soul", "reggae", "ska",
            "latin", "salsa"],
}
MOOD_WORDS = {
    "happy": ["happy", "joyful", "cheerful", "bright", "fun", "playful", "sunny", "uplifting", "positive"],
    "sad": ["sad", "melancholy", "melancholic", "lonely", "heartbreak", "emotional", "nostalgic", "rainy day",
            "crying", "sorrow"],
    "calm": ["calm", "peaceful", "chill", "relaxed", "soft", "gentle", "quiet", "soothing", "dreamy", "slow"],
    "energetic": ["funky", "groovy", "energetic", "upbeat", "powerful", "intense", "driving", "fast", "hype", "workout", "party",
                  "aggressive", "heroic"],
    "dark": ["dark", "scary", "spooky", "horror", "tense", "mysterious", "suspense", "sinister", "ominous"],
    "romantic": ["romantic", "love", "tender", "warm", "wedding", "valentine"],
}
# everyday instrument words -> catalog names
INSTRUMENT_WORDS = {
    "slap bass": "slap_bass_1", "bass guitar": "fingered_bass", "synth bass": "synth_bass_1",
    "brass section": "brass_section", "brass": "brass_section", "horns": "french_horn", "strings section": "strings",
    "double bass": "acoustic_bass", "upright bass": "acoustic_bass",
    "piano": "acoustic_grand", "grand piano": "acoustic_grand", "keys": "electric_piano_1",
    "rhodes": "electric_piano_1", "electric piano": "electric_piano_1", "organ": "drawbar_organ",
    "guitar": None, "acoustic guitar": "steel_guitar", "electric guitar": "overdrive_guitar",
    "distorted guitar": "distortion_guitar", "classical guitar": "nylon_guitar", "ukulele": "ukulele",
    "violin": "violin", "fiddle": "fiddle", "cello": "cello", "strings": "strings", "harp": "harp",
    "flute": "flute", "sax": "alto_sax", "saxophone": "alto_sax", "tenor sax": "tenor_sax",
    "trumpet": "trumpet", "horn": "french_horn", "french horn": "french_horn", "clarinet": "clarinet",
    "oboe": "oboe", "choir": "choir_aahs", "voice": "voice_oohs", "vocals": "voice_oohs",
    "synth": "saw_lead", "synth lead": "saw_lead", "pad": "warm_pad", "bells": "tubular_bells",
    "music box": "music_box", "marimba": "marimba", "vibraphone": "vibraphone", "xylophone": "xylophone",
    "kalimba": "kalimba", "harmonica": "harmonica", "accordion": "accordion", "banjo": "banjo",
    "mandolin": "mandolin", "sitar": "sitar", "bansuri": "bansuri", "santoor": "santoor", "sarangi": "sarangi",
    "shehnai": "shehnai", "koto": "koto", "erhu": "erhu", "bagpipe": "bagpipe", "steel drums": "steel_drums",
}
AMBIENCE_WORDS = {"rain": "rain", "rainy": "rain", "ocean": "seashore", "waves": "seashore", "sea": "seashore",
                  "beach": "seashore", "wind": "wind", "birds": "birds", "forest": "birds", "thunder": "thunder",
                  "storm": "thunder", "river": "stream", "stream": "stream"}
LEAD_STYLES = {"rock": "overdrive_guitar", "folk": "steel_guitar", "jazz": "jazz_guitar", "pop": "clean_guitar"}


def _has(text: str, word: str) -> bool:
    """Whole word or phrase, plural allowed: 'horn' matches 'horns'."""
    return re.search(r"(?<![a-z])" + re.escape(word) + r"(?:s|es)?(?![a-z])", text) is not None


def _first(text: str, table: dict) -> str | None:
    """The key whose words appear earliest in the text (so 'sad ... happy ending' reads as sad)."""
    best, pos = None, len(text) + 1
    for key, words in table.items():
        for w in words:
            m = re.search(r"(?<![a-z])" + re.escape(w) + r"(?![a-z])", text)
            if m and m.start() < pos:
                best, pos = key, m.start()
    return best


def read(prompt: str) -> Choices:
    t = " " + prompt.lower().replace("_", " ") + " "
    c = Choices()
    notes = []

    style = _first(t, STYLE_WORDS)
    raga = next((r for r in R.RAGAS if _has(t, r.replace("_", " ")) or _has(t, r)), None)
    taal = next((x for x in R.TAALS if _has(t, x.replace("_", " ")) or _has(t, x)), None)
    if raga or taal:
        style = "indian"
    if style:
        c.style = style
        notes.append(f"style {STYLE_LABEL[style]}")
    mood = _first(t, MOOD_WORDS)
    if mood:
        c.mood = mood
        notes.append(f"mood {mood}")
    elif "trap" in t or style == "rock":
        c.mood = "energetic"
    if raga:
        c.raga = raga
        notes.append(f"raga {raga}")
    if taal:
        c.taal = taal
        notes.append(f"taal {taal}")

    m = re.search(r"(\d{2,3})\s*(?:bpm|beats per minute)", t)
    if m:
        c.tempo = max(40, min(220, int(m.group(1))))
        notes.append(f"tempo {c.tempo} BPM")
    elif _has(t, "very slow"):
        c.tempo = 60
        notes.append("tempo 60 BPM (very slow)")

    m = re.search(r"(\d+(?:\.\d+)?)\s*(minutes?|mins?|m)(?![a-z])", t)
    s = re.search(r"(\d+)\s*(seconds?|secs?|s)(?![a-z])", t)
    if m and float(m.group(1)) <= 3:
        c.seconds = float(m.group(1)) * 60
    elif s:
        c.seconds = int(s.group(1))
    elif _has(t, "short"):
        c.seconds = 20
    elif _has(t, "long"):
        c.seconds = 90
    c.seconds = max(10, min(180, c.seconds))
    if m or s or _has(t, "short") or _has(t, "long"):
        notes.append(f"length {int(c.seconds)} s")

    m = re.search(r"(?<![a-z])(?:in|key of)\s+([a-g])(#|sharp|b|flat)?\s*(major|minor|maj|min|m)?(?![a-z])", t)
    if m:
        root = m.group(1).upper() + ("#" if m.group(2) in ("#", "sharp") else "")
        if m.group(2) in ("b", "flat"):
            root = NAMES[(NAMES.index(root) - 1) % 12]
        if c.style == "indian":
            c.key = root
            notes.append(f"Sa = {root}")
        else:
            q = "minor" if (m.group(3) or "").startswith("m") and m.group(3) not in ("maj", "major") else "major"
            if not m.group(3):
                q = "minor" if c.mood in ("sad", "dark") else "major"
            c.key = f"{root} {q}"
            notes.append(f"key {c.key}")

    if re.search(r"(no|without)\s+(drums|percussion|beat|tabla)", t):
        c.drums = False
        notes.append("no drums")

    # instruments: longest phrases first; the first named becomes the lead, a guitar/piano may take the chords
    phrases = {}                                         # every way to name an instrument, longest first
    for e in C.CATALOG_LIST:                             # exact catalog names ("alto sax", "nylon guitar")
        if len(e.name) > 3 and e.family != "fx":
            phrases[e.name.replace("_", " ")] = e.name
    for alias, name in C.ALIAS_OF.items():               # catalog aliases ("rhodes", ...)
        phrases[alias.replace("_", " ")] = name
    phrases.update(INSTRUMENT_WORDS)                     # everyday words win
    found = []
    taken = t
    for phrase in sorted(phrases, key=len, reverse=True):
        if _has(taken, phrase):
            name = phrases[phrase] or LEAD_STYLES.get(c.style, "clean_guitar")
            m = re.search(r"(?<![a-z])" + re.escape(phrase) + r"(?:s|es)?(?![a-z])", taken)
            found.append((m.start(), name))
            taken = taken[:m.start()] + " " * (m.end() - m.start()) + taken[m.end():]
    found = [n for _, n in sorted(found)]
    seen = []
    for n in found:
        if n not in seen:
            seen.append(n)
    BASS = {e.name for e in C.CATALOG_LIST if e.family == "bass"} | {"contrabass"}
    if c.style != "indian":
        basses = [n for n in seen if n in BASS]
        if basses:
            c.bass = basses[0]
            notes.append(f"bass {c.bass}")
        seen = [n for n in seen if n not in BASS]
    if seen:
        chordy = {"acoustic_grand", "electric_piano_1", "steel_guitar", "nylon_guitar", "drawbar_organ",
                  "strings", "warm_pad", "ukulele", "harp", "distortion_guitar"}
        if c.style == "indian":
            c.lead = seen[0] if seen[0] not in ("acoustic_grand",) else None
        elif len(seen) == 1:
            if seen[0] in chordy and c.style not in ("rock",):
                c.chords = seen[0]
            else:
                c.lead = seen[0]
        else:
            ch = next((n for n in seen if n in chordy), None)
            if ch:
                c.chords = ch
            c.lead = next((n for n in seen if n != ch), None)
        if c.lead:
            notes.append(f"lead {c.lead}")
        if c.chords:
            notes.append(f"chords {c.chords}")
        c.extra = [n for n in seen if n not in (c.lead, c.chords)][:2]
        if c.extra:
            notes.append("also " + ", ".join(c.extra))
    groove_words = {g.replace("_", " "): g for g in api.GROOVES if g not in ("waltz", "jazz", "lofi", "pop", "rock")}
    g = _first(t, {v: [k] for k, v in groove_words.items()})
    if g and c.style != "indian":
        c.groove = g
        notes.append(f"groove {g}")

    by_sound: dict = {}
    for word, sound in AMBIENCE_WORDS.items():
        by_sound.setdefault(sound, []).append(word)
    amb = _first(t, by_sound)
    if amb and c.style != "indian":
        c.ambience = amb
        notes.append(f"sound of {amb}")

    m = re.search(r'(?:called|titled|named)\s+"?([^",.]{2,40})', prompt, re.I)
    if m:
        c.title = m.group(1).strip()
        notes.append(f'title "{c.title}"')

    assert c.style in STYLES and c.mood in MOODS
    c.notes = notes or ["no known words: a happy pop song to start from"]
    return c


def song_from_prompt(prompt: str, seed: int = 1) -> tuple[str, list[str]]:
    """(Tonic code, what was understood)."""
    from .compose import make
    c = read(prompt)
    c.seed = seed
    return make(c), c.notes


__all__ = ["read", "song_from_prompt", "AMBIENCE"]
