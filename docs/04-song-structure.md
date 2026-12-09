# 4. Song structure

## The Song

```python
from tonicmusic import *

song = Song(
    "Night Drive",        # the title (stored in the audio file's metadata)
    tempo=118,            # beats per minute, or a laya name for Indian music
    time="4/4",           # time signature: "3/4" waltz, "6/8", "7/8" ...
    swing=0.0,            # 0..1, shuffle feel (0.55 is a classic swing)
    swing_on=8,           # swing 8th notes (8) or 16th notes (16)
    humanize=0.3,         # 0..1, tiny timing and loudness changes so it sounds played, not programmed
    master="cinematic",   # mastering preset: clean, warm, cinematic, loud, lofi
    seed=7,               # change it to get a different humanize "performance"
)
keys = song.instrument("rhodes")
keys.chord("Am7", beats=4)

song.render()
```

## Sections

A section is a block of time: intro, verse, chorus, bridge, outro. Write it with `with`:

```python
from tonicmusic import *

song = Song("Sections", tempo=100)
piano = song.instrument("piano")
bass = song.instrument("bass")
drums = song.drums()

with song.section("verse"):
    piano.chord("A minor", beats=4).chord("F major", beats=4)
    bass.play("A1 A1 F1 F1", beats=2)
    drums.groove("pop")

with song.section("chorus"):
    piano.chord("C major", beats=4, loud="f").chord("G major", beats=4, loud="f")
    bass.play("C2 C2 G1 G1", beats=2)
    drums.groove("rock")

song.render()
```

Rules that make it simple:

- Inside a section every instrument **starts together at the beginning** of the section.
- A section lasts as long as its **longest** part. Shorter parts are silent for the rest.
- `drums.groove("pop")` with no `bars=` fills the whole section, however long it is.
- Instruments that do nothing in a section are silent there.
- Code outside any section goes into one section called `main`.

## Repeating sections and arranging the song

```python
from tonicmusic import *

song = Song("Arrangement", tempo=96)
guitar = song.instrument("acoustic_guitar")

with song.section("intro"):
    guitar.strum("G", pattern="D---", beats=4)

with song.section("verse", repeat=2):            # play this section twice in a row
    guitar.strum("G").strum("C")

with song.section("chorus"):
    guitar.strum("C").strum("D")

song.again("verse")                              # later: the verse again
song.again("chorus", times=2)                    # and the chorus twice

song.render()
```

The order sections play in is the order you wrote them (with their repeats), plus every `again`. To set the whole
order in one go, use `arrange` at the end (a `*2` repeats):

```python
from tonicmusic import *

song = Song("Arrange", tempo=96)
piano = song.instrument("piano")
with song.section("intro"):
    piano.chord("C", beats=4)
with song.section("verse"):
    piano.chord("Am", beats=4)
with song.section("chorus"):
    piano.chord("F", beats=4)

song.arrange("intro", "verse", "chorus", "verse", "chorus*2", "intro")
song.render()
```

## Tempo

- Song tempo: `Song(..., tempo=120)`.
- A section at its own tempo: `with song.section("bridge", tempo=90):`.
- A gradual change across a section: `song.tempo_ramp(90, 120)` inside the section (accelerando / ritardando).

```python
from tonicmusic import *

song = Song("Tempo", tempo=100)
strings = song.instrument("strings")

with song.section("slow", tempo=70):
    strings.chord("D minor", beats=8)
with song.section("faster"):
    song.tempo_ramp(80, 140)
    for _ in range(8):
        strings.chord("A minor", beats=1, style="staccato")

song.render()
```

## Time signatures

`time="3/4"` gives three beats per bar (waltz), `time="6/8"` six eighth-notes per bar. Beats are always quarter
notes, so in 6/8 a bar is 3 beats long.

```python
from tonicmusic import *

song = Song("Waltz", tempo=150, time="3/4")
piano = song.instrument("piano")
drums = song.drums("brush")

for name in ["C major", "G major", "G7", "C major"]:
    piano.play(chord(name, octave=3)[0], beats=1).chord(name, beats=1, octave=4).chord(name, beats=1, octave=4)
drums.groove("waltz", bars=4)

song.render()
```

## Swing and humanize

- `swing=0.55` delays every second 8th note: jazz, blues, hip-hop shuffle. `swing_on=16` swings 16ths (lo-fi).
- `humanize=0.3` adds small random changes in timing and loudness (always the same for the same `seed`).

## Fades and swells

Inside a section:

- `part.fade(0, 1)` fades one instrument in across the section; `part.fade(1, 0)` fades it out.
- `song.fade(1, 0)` fades everything (the classic ending).

Next: [Playing each instrument](05-playing-instruments.md).
