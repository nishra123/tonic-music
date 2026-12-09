# 3. Chords and harmony

## Chord names

Write a chord as a **root note** plus a **type**:

| You write | Also accepted | Notes (from C) | Sound |
|---|---|---|---|
| `"C major"` | `"C"`, `"Cmaj"` | C E G | bright, happy |
| `"C minor"` | `"Cm"`, `"Cmin"` | C Eb G | dark, sad |
| `"C7"` | `"C dominant7"` | C E G Bb | bluesy, wants to move |
| `"Cmaj7"` | `"C major7"` | C E G B | dreamy, jazzy |
| `"Cm7"` | `"C minor7"` | C Eb G Bb | soft, soulful |
| `"Cdim"` | `"C diminished"` | C Eb Gb | tense |
| `"Caug"` | `"C augmented"` | C E G# | floating |
| `"Csus2"` / `"Csus4"` | `"C sus"` | C D G / C F G | open, unresolved |
| `"C6"` / `"Cm6"` | | C E G A | |
| `"C9"` / `"Cmaj9"` / `"Cm9"` / `"Cadd9"` | | | rich, modern |
| `"C5"` | `"C power"` | C G C | rock power chord |
| `"Cm7b5"` / `"Cdim7"` | `"C half-diminished"` | | jazz |

Sharps and flats work on any root: `"F# minor"`, `"Bb7"`, `"Ebmaj7"`.
You can also list the notes yourself: `"C4 E4 G4"` or `["D3", "A3", "F4"]`.

## Playing chords

```python
from tonicmusic import *

song = Song("Chords", tempo=90)
piano = song.instrument("piano")

piano.chord("C major", beats=4)                # octave 4 by default
piano.chord("A minor", beats=4, octave=3)      # lower
piano.chord("C4 E4 G4 B4", beats=4)            # your own notes

song.render()
```

`chord("...")` on its own gives you the notes as a list, so you can use them in code:

```python
from tonicmusic import *

print(chord("A minor"))            # ['A4', 'C5', 'E5']
print(chord("G7", octave=3))       # ['G3', 'B3', 'D4', 'F4']
root = chord("F major", octave=2)[0]   # 'F2' - handy for bass lines
```

## Progressions

A progression is a list of chords. These four work in countless songs:

| Name | Chords (key of C) | Feel |
|---|---|---|
| Pop / "four chords" | C - G - A minor - F | anthem, pop |
| 50s / doo-wop | C - A minor - F - G | sweet, nostalgic |
| Sad pop | A minor - F - C - G | emotional |
| Jazz ii-V-I | Dm7 - G7 - Cmaj7 | smooth jazz |
| Blues (12 bars) | C7 x4, F7 x2, C7 x2, G7, F7, C7, G7 | blues, rock'n'roll |
| Andalusian | A minor - G - F - E | flamenco, dramatic |

```python
from tonicmusic import *

song = Song("Four Chords", tempo=100)
piano = song.instrument("piano")

for name in ["C major", "G major", "A minor", "F major"] * 2:
    piano.chord(name, beats=4, octave=3)

song.render()
```

## Inversions: smoother chord changes

An inversion moves the lowest note up an octave. Chords then change with less jumping:

```python
from tonicmusic import *

song = Song("Inversions", tempo=90)
piano = song.instrument("piano")

piano.chord("C major", beats=2)                 # C E G
piano.chord("F major", beats=2, inversion=2)    # C F A - the C stays put
piano.chord("G major", beats=2, inversion=1)    # B D G
piano.chord("C major", beats=2)

song.render()
```

## Arpeggios (broken chords)

`arpeggio` plays a chord's notes one at a time.

| pattern | order (C major) |
|---|---|
| `"up"` | C E G |
| `"down"` | G E C |
| `"updown"` | C E G E |
| `"alberti"` | C G E G (classical left hand) |
| `"broken"` | C E E G |

```python
from tonicmusic import *

song = Song("Arpeggios", tempo=100)
harp = song.instrument("harp")

harp.arpeggio("C major", beats=0.25, times=4)                      # up, 4 times
harp.arpeggio("A minor", beats=0.25, pattern="updown", times=2)
harp.arpeggio("F major", beats=0.5, pattern="alberti", octave=3)
harp.arpeggio("G major", beats=0.25, times=2, pedal=True)          # notes ring on, like a sustain pedal

song.render()
```

## Two hands on the piano

Use two parts for left and right hand so each has its own rhythm:

```python
from tonicmusic import *

song = Song("Two Hands", tempo=84)
left = song.instrument("piano", "left", volume=0.7)
right = song.instrument("piano", "right")

for name in ["C major", "A minor", "F major", "G major"]:
    left.arpeggio(name, beats=0.5, octave=3, pattern="alberti", times=2)
right.play("E5 D5 C5 D5", beats=1).play("E5 E5 E5", beats=1).rest(1)
right.play("D5 D5 D5", beats=1).rest(1).play("E5 G5 G5", beats=1).rest(1)

song.render()
```

The second argument (`"left"`, `"right"`) is the part's name; give one whenever you use the same instrument twice.

Next: [Song structure](04-song-structure.md).
