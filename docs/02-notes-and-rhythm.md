# 2. Notes and rhythm

## Note names

A note is a **letter**, an optional **sharp or flat**, and an **octave number**.

| Part | Values | Example |
|---|---|---|
| letter | `C D E F G A B` | `A4` |
| sharp / flat | `#` sharp (one key up), `b` flat (one key down) | `F#4`, `Bb3` |
| octave | `0`-`8`; `C4` is middle C, every octave starts on C | `C3` is an octave below `C4` |

```text
 C4  C#4/Db4  D4  D#4/Eb4  E4  F4  F#4/Gb4  G4  G#4/Ab4  A4  A#4/Bb4  B4  C5
```

`A4` is the tuning A (440 Hz). Low notes have small octave numbers (bass: `E1`-`G3`), high notes large ones
(flute: `C4`-`C7`). Each instrument page lists its natural range, and Tonic warns if you leave it.

Other ways to name a pitch:

- **sargam** for Indian music: `S R G M P D N` (needs `sa=` on the Song, see [Indian classical](07-indian-classical.md))
- **MIDI numbers**: `n60` is middle C.

## Playing notes one after another

```python
from tonicmusic import *

song = Song("Notes", tempo=100)
flute = song.instrument("flute")

flute.play("C5 D5 E5 F5 G5")                   # five notes, 1 beat each
flute.play(["A5", "G5", "F5"], beats=0.5)      # a list works too
flute.play("E5", beats=2)                      # one note, 2 beats

song.render()
```

Calls on the same instrument follow each other: the second `play` starts when the first ends. Calls can be
chained: `flute.play("C5").play("D5", beats=2)`.

## Beats: how long a note lasts

`beats=` is the length of **each** note in that call.

| beats | name (in 4/4) | |
|---|---|---|
| `4` | whole note | a full bar |
| `2` | half note | |
| `1` | quarter note | one beat (the default) |
| `0.5` | eighth note | |
| `0.25` | sixteenth note | |
| `1.5` | dotted quarter | `0.75` = dotted eighth |
| `1/3` | eighth-note triplet | three in one beat |
| `2/3` | quarter-note triplet | three in two beats |

Tempo decides how long a beat is in seconds: at `tempo=120` one beat = 0.5 s; at `tempo=60` one beat = 1 s.

## Rests (silence)

```python
from tonicmusic import *

song = Song("Rests", tempo=100)
sax = song.instrument("alto_sax")

sax.play("G4 A4", beats=0.5).rest(1).play("B4", beats=2)   # rest() waits
sax.play(["C5", "rest", "D5", "rest"], beats=0.5)          # "rest" (or ~) inside a list

song.render()
```

## Loudness (dynamics)

`loud=` sets how hard each note in the call is played.

| loud | meaning | |
|---|---|---|
| `"ppp"` `"pp"` `"p"` | very soft, soft | |
| `"mp"` `"mf"` | medium soft, medium loud | `mf` is the default |
| `"f"` `"ff"` `"fff"` | loud, very loud | |
| `1`-`127` | exact MIDI velocity | `loud=96` |

```python
from tonicmusic import *

song = Song("Dynamics", tempo=80)
violin = song.instrument("violin")

violin.play("G4 A4 B4", loud="p").play("C5 D5 E5", loud="f").play("G5", beats=3, loud="ff")

song.render()
```

To change the volume of a whole instrument, use `volume=` when you create it (see
[Mixing](06-mixing-and-export.md)); to swell or fade across a section, use `part.fade(0.2, 1.0)`.

## Style (articulation)

| style | effect |
|---|---|
| `"staccato"` | short, detached notes |
| `"legato"` | notes joined smoothly, no gap |
| `"accent"` | each note played harder |

```python
from tonicmusic import *

song = Song("Styles", tempo=110)
trumpet = song.instrument("trumpet")

trumpet.play("C5 C5 C5", beats=0.5, style="staccato").play("G5", beats=2, style="accent")
trumpet.play("E5 F5 G5 A5", beats=1, style="legato")

song.render()
```

## Ornaments and effects

| call | what it plays |
|---|---|
| `part.slide("E4", "G4", beats=1)` | a glide from one note to another (up to an octave) |
| `part.trill("E5", "F#5", beats=2)` | fast alternation of two notes |
| `part.grace("D5", "E5", beats=1)` | a quick grace note, then the main note |
| `part.tremolo("C5", beats=2)` | the note (or chord) repeated fast: marimba, mandolin, timpani rolls |

```python
from tonicmusic import *

song = Song("Ornaments", tempo=90)
flute = song.instrument("flute")

flute.grace("D5", "E5", beats=1).trill("E5", "F#5", beats=2).slide("G5", "B5", beats=1)

song.render()
```

## Repeating with Python

Tonic is Python, so loops, variables and functions all work:

```python
from tonicmusic import *

song = Song("Loops", tempo=120)
lead = song.instrument("square_lead")

motif = "E5 G5 A5 G5"
for _ in range(4):                       # play the motif four times
    lead.play(motif, beats=0.25)

def answer(last_note):
    lead.play("D5 C5", beats=0.5).play(last_note, beats=1)

answer("A4")
answer("C5")

song.render()
```

Next: [Chords and harmony](03-chords-and-harmony.md).
