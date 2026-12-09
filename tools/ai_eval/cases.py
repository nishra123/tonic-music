"""Requests the playground's AI is measured on. Each has a start song and a check that the answer did what was asked.

New-song requests start from the prompt reader's starter song (what the page does); edits start from fixed songs.
A check is a Python expression over: code (the answer), sounds (instrument names in it), tempo (Song tempo),
sections (section names, in play order), r (web.build's result) and start (the start song's code).
"""
from tonicmusic.compose import make
from tonicmusic.prompt import read

POP = make(style="pop", mood="happy", seconds=30)
LOFI = make(style="lofi", mood="sad", seconds=30)
ROCK = make(style="rock", mood="energetic", seconds=30)
INDIAN = make(style="indian", mood="calm", seconds=30)

NEW = [
    ("a cheerful tune on a music box, like a birthday song", "'music_box' in sounds"),
    ("sad piano ballad with a cello, 70 bpm", "'cello' in sounds and tempo == 70"),
    ("reggae song with an organ and bass", "'reggae' in code and any('organ' in s for s in sounds)"),
    ("epic trailer music that gets faster at the end", "'tempo_ramp' in code or len({x['bpm'] for x in r['sections']}) > 1"),
    ("a lullaby with harp and soft strings", "'harp' in sounds and any('strings' in s for s in sounds)"),
    ("funky disco with slap bass and a brass section", "any('slap_bass' in s for s in sounds) and 'brass_section' in sounds"),
    ("raga bhairavi on sarangi with tabla in teental", "'raga=\"bhairavi\"' in code and 'sarangi' in sounds and 'teental' in code"),
    ("jazz trio with piano, double bass and brushes", "'acoustic_grand' in sounds and ('acoustic_bass' in sounds or 'contrabass' in sounds) and 'brush' in code"),
    ("8-bit video game music", "'square_lead' in sounds"),
    ("a bagpipe march", "'bagpipe' in sounds and 'march' in code"),
]
EDIT = [
    (POP, "change the lead to a violin", "'violin' in sounds and 'square_lead' not in sounds"),
    (POP, "make it slower, 80 bpm", "tempo == 80"),
    (POP, "add an acoustic guitar strumming the chords in the chorus", "any('guitar' in s for s in sounds) and '.strum(' in code"),
    (ROCK, "add a drum solo section at the end", "len(sections) > len(start_sections) and 'solo' in ' '.join(sections)"),
    (LOFI, "remove the rain sound", "'rain' not in sounds"),
    (LOFI, "add a saxophone melody in the verse", "any('sax' in s for s in sounds)"),
    (ROCK, "make the chorus repeat 3 times", "sections.count('chorus') == 3"),
    (INDIAN, "use santoor instead of sitar", "'santoor' in sounds and 'sitar' not in sounds"),
    (POP, "add a bridge with only piano before the outro", "'bridge' in sections and sections.index('bridge') < sections.index('outro')"),
    (POP, "make the drums play a disco beat", "'disco' in code"),
]


def cases() -> list[dict]:
    out = []
    for i, (words, check) in enumerate(NEW):
        c = read(words)
        out.append({"id": f"new{i}", "kind": "new", "request": words, "start": make(c), "check": check})
    for i, (start, words, check) in enumerate(EDIT):
        out.append({"id": f"edit{i}", "kind": "edit", "request": words, "start": start, "check": check})
    return out
