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

JAZZ = make(style="jazz", mood="romantic", seconds=30)
FOLK = make(style="folk", mood="happy", seconds=30)

# Written before any training data, in everyday words the training templates avoid ("unseen" set).
NEW2 = [
    ("something to fall asleep to, very soft, with a celesta", "'celesta' in sounds and tempo is not None and tempo <= 80"),
    ("background music for a cooking video, upbeat and light, ukulele", "'ukulele' in sounds and tempo >= 100"),
    ("a spooky halloween theme with an organ", "any('organ' in s for s in sounds) and ('minor' in code or 'm7' in code or 'Am' in code or 'Dm' in code)"),
    ("triumphant victory fanfare for trumpets, short", "any('trumpet' in s for s in sounds) and r['seconds'] <= 30"),
    ("chill beats with a rhodes and some vinyl-style swing", "'electric_piano_1' in sounds and 'swing=' in code"),
    ("a country tune with banjo and fiddle", "'banjo' in sounds and 'fiddle' in sounds"),
    ("evening raga yaman, slow, flute instead of sitar", "'raga=\"yaman\"' in code and 'sitar' not in sounds and ('flute' in sounds or 'bansuri' in sounds)"),
    ("dreamy synthwave at 100 bpm with a saw lead", "tempo == 100 and 'saw_lead' in sounds"),
    ("a waltz-like piece for strings, gentle", "any('strings' in s or s in ('violin', 'cello', 'viola') for s in sounds)"),
    ("hard-hitting trap beat with 808s, 140 bpm, dark", "'808' in code and tempo == 140"),
]
EDIT2 = [
    (JAZZ, "swap the sax for a clarinet", "'clarinet' in sounds and not any('sax' in s for s in sounds)"),
    (JAZZ, "speed it up a bit, like 120", "tempo == 120"),
    (FOLK, "get rid of the drums", "not re.search(r'song\\.drums\\(', code)"),
    (FOLK, "the melody should be on a mandolin", "'mandolin' in sounds and 'fiddle' not in sounds"),
    (POP, "give the chorus a different drum pattern, something funky", "'funk' in code"),
    (ROCK, "can the intro be removed", "'intro' not in sections"),
    (LOFI, "put the piano more to the left", "re.search(r'electric_piano_1\"[^)]*pan=-0\\.[3-9]', code) is not None"),
    (POP, "make the bass louder", "re.search(r'fingered_bass\"[^)]*volume=(0\\.9|1)', code) is not None"),
    (INDIAN, "change the raga to bhupali", "'raga=\"bhupali\"' in code"),
    (ROCK, "play the chorus twice", "sections.count('chorus') == 2"),
]


def cases() -> list[dict]:
    out = []
    for i, (words, check) in enumerate(NEW):
        c = read(words)
        out.append({"id": f"new{i}", "kind": "new", "request": words, "start": make(c), "check": check})
    for i, (start, words, check) in enumerate(EDIT):
        out.append({"id": f"edit{i}", "kind": "edit", "request": words, "start": start, "check": check})
    for i, (words, check) in enumerate(NEW2):
        out.append({"id": f"unew{i}", "kind": "new", "set": "unseen", "request": words, "start": make(read(words)),
                    "check": check})
    for i, (start, words, check) in enumerate(EDIT2):
        out.append({"id": f"uedit{i}", "kind": "edit", "set": "unseen", "request": words, "start": start,
                    "check": check})
    return out
