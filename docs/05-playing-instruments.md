# 5. Playing each instrument

Every instrument is created the same way and accepts the same settings; what differs is how you write for it.
This page covers the settings, then the special tools for guitars, bass, drums, keyboards, strings, winds and
Indian instruments. The [instrument pages](instruments/README.md) list every sound with its range and an example.

## Creating and configuring an instrument

```python
from tonicmusic import *

song = Song("Settings", tempo=100)

cello = song.instrument(
    "cello",              # the sound (see the instrument pages, or find_instruments())
    "solo_cello",         # optional part name - needed if you use the same sound twice
    volume=0.8,           # 0..1 loudness of the whole part in the mix
    pan=-0.3,             # -1 hard left ... 0 centre ... 1 hard right
    reverb=0.4,           # 0..1 room / hall
    chorus=0.0,           # 0..1 width and shimmer
    octave=0,             # shift every note by octaves: -1 = an octave lower
    transpose=0,          # shift every note by semitones: 2 = up a whole tone
    loud="mf",            # default loudness of its notes
    library=None,         # take the sound from a library: "vsco", "musescore", ... (see Sound libraries)
)
cello.play("C3 G3 E4", beats=2)

song.render()
```

`octave` and `transpose` let you write a part once and move it: a melody written for flute can be given to a
clarinet with `octave=-1`.

## Guitars: strumming and fingerpicking

### strum

`guitar.strum(chord, pattern="D-DU-UDU", beats=4, times=1, loud=None)`

Tonic holds the chord the way a guitarist does (open shapes like G `320003`, barre chords for the rest) and strums
it string by string, low to high on a down-stroke, high to low on an up-stroke.

| letter | stroke |
|---|---|
| `D` | down-strum, all strings |
| `U` | up-strum, top strings, a little lighter |
| `d` / `u` | softer down / up |
| `x` | muted "chuck" (percussive) |
| `-` | no stroke: the last one keeps ringing |

Each letter is an equal slice of `beats`: 8 letters over 4 beats = 8th notes; 16 letters = 16th notes.

| pattern | where you hear it |
|---|---|
| `"D-DU-UDU"` | the classic pop / folk strum |
| `"D-D-D-D-"` | steady downstrokes: rock, ballads |
| `"D---D---"` | half notes: slow ballads, intros |
| `"D-xU-UxU"` | pop with a muted backbeat |
| `"DUxUDUxU"` | funk, 16ths over 2 beats (`beats=2`) |
| `"D--D--D-"` | 3+3+2: reggaeton, Latin pop |
| `"-U-U-U-U"` | off-beat "skank": reggae, ska (start with `x`: `"xU-U-U-U"`) |

```python
from tonicmusic import *

song = Song("Strumming", tempo=96)
guitar = song.instrument("acoustic_guitar")

for name in ["G", "D", "E minor", "C"]:
    guitar.strum(name, pattern="D-DU-UDU", beats=4)
guitar.strum("G", pattern="D---", beats=4)

song.render()
```

On a `ukulele` the shapes are ukulele shapes (G C E A strings).

### pick

`guitar.pick(chord, pattern="p i m a m i", beats=4, times=1)` - fingerpicking. Fingers: `p` thumb (bass string),
`i` index (3rd string), `m` middle (2nd), `a` ring (1st). Or string numbers `6`-`1` (`6` = low E). `-` rests.
Each string rings until it is plucked again.

```python
from tonicmusic import *

song = Song("Fingerpicking", tempo=80)
guitar = song.instrument("nylon_guitar")

for name in ["A minor", "C", "D", "F"]:
    guitar.pick(name, pattern="p i m a m i m a", beats=4)
guitar.pick("E", pattern="6 3 2 1 2 3", beats=3)

song.render()
```

### lead guitar

Single notes with `play`, slides with `slide`, power chords with `chord("E5", octave=2)`:

```python
from tonicmusic import *

song = Song("Riff", tempo=128)
gtr = song.instrument("distortion_guitar")

for _ in range(2):
    gtr.chord("E5", beats=0.5, octave=2).chord("E5", beats=0.5, octave=2).chord("G5", beats=1, octave=2)
    gtr.chord("A5", beats=1, octave=2).slide("A3", "B3", beats=1)

song.render()
```

## Bass: basslines from chord names

`bass.bassline(chords, pattern="root", beats=4, octave=2)` writes a part from chord names, `beats` per chord.

| pattern | what it plays per chord |
|---|---|
| `"root"` | the root on every beat |
| `"half"` | the root twice |
| `"root-fifth"` | root, then the fifth (country, folk, pop) |
| `"octave"` | root and the octave above, in 8ths (disco, dance) |
| `"eighths"` | driving 8ths on the root (rock, punk) |
| `"walking"` | root, third, fifth, then a note leading into the next chord (jazz) |
| `"reggae"` | off-beat reggae figure |
| `"disco"` | bouncing octaves, short |
| `"pedal"` | one long note |

```python
from tonicmusic import *

song = Song("Basslines", tempo=110)
bass = song.instrument("fingered_bass")

bass.bassline(["C", "A minor", "F", "G"], pattern="root-fifth")
bass.bassline(["Dm7", "G7", "Cmaj7", "Cmaj7"], pattern="walking")

song.render()
```

Or write your own line with `play` - bass lives mostly between `E1` and `G3`.

## Drums: grooves, patterns, fills, rolls

Full details and every drum name: [drums](instruments/drums.md).

```python
from tonicmusic import *

song = Song("Drums", tempo=100)
drums = song.drums()                      # kits: standard, room, power, electronic, 808, dance, jazz, brush ...

with song.section("verse"):
    drums.groove("rock", bars=3)          # 3 bars of a rock beat
    drums.fill("toms", beats=4)           # 1 bar (4 beats) tom fill

with song.section("chorus"):
    drums.fill("crash", beats=1)          # crash + kick on the downbeat
    drums.beat(kick="x---x---x---x---",   # your own pattern: x hit, X accent, o ghost, - silence
               snare="----X-------X---",
               open_hat="--x---x---x---x-", repeat=4)
    drums.roll("snare", beats=4, start="p", end="ff")

song.render()
```

Ready-made grooves: `rock pop ballad funk disco house techno hiphop trap lofi rnb reggae ska reggaeton bossa_nova
samba country punk metal dnb dubstep march shuffle jazz waltz`.

## Keyboards

Pianos, electric pianos and organs play chords and melody at once. Write each hand as its own part
([two hands](03-chords-and-harmony.md#two-hands-on-the-piano)); use `inversion=` for smooth changes, `arpeggio`
with `pedal=True` for flowing piano, `style="staccato"` for organ stabs.

## Strings, brass, woodwinds, voices

- **Melody**: `play` with `style="legato"` for bowed or sung lines, `trill`, `grace` and `slide` for expression.
- **Pads**: `chord(..., beats=8)` on `strings`, `choir`, `slow_strings`, `brass` sections.
- **Articulations are separate sounds**: `pizzicato_strings` (plucked), `tremolo_strings` (shivering),
  `muted_trumpet`.
- **Swells**: `part.fade(0.2, 1.0)` across a section.
- **Breathing**: wind and brass players need rests every 2-4 bars.

```python
from tonicmusic import *

song = Song("Ensemble", tempo=72)
strings = song.instrument("strings", volume=0.5, reverb=0.5)
horn = song.instrument("french_horn", volume=0.7)
flute = song.instrument("flute", pan=0.3)

with song.section("theme"):
    strings.fade(0.3, 1.0)
    for name in ["D minor", "B flat", "F major", "C major"]:
        strings.chord(name.replace(" flat", "b"), beats=4, octave=3)
    horn.play("D4 F4 A4", beats=1, style="legato").play("G4", beats=5).rest(2)
    horn.play("F4 E4 C4", beats=1, style="legato").play("D4", beats=5)
    flute.rest(8).grace("E5", "F5", beats=2).trill("E5", "F5", beats=2).play("C5", beats=4)

song.render()
```

## Mallets and bells

Short notes and arpeggios suit them; they cannot hold a note, so use `tremolo` for long ones:

```python
from tonicmusic import *

song = Song("Mallets", tempo=100)
marimba = song.instrument("marimba")
bells = song.instrument("tubular_bells", volume=0.5)

marimba.arpeggio("C major", beats=0.25, times=4, pattern="updown")
marimba.tremolo("E5", beats=2)
bells.rest(4).play("C5 G4", beats=2)

song.render()
```

## Indian instruments

Set the tonic (`sa=`), raga and taal on the Song and write sargam. Tabla, tanpura, harmonium and swarmandal can
also play their traditional parts by themselves. See [Indian classical](07-indian-classical.md).

## Raw notation (power users)

`part.notes("...")` takes Tonic's compact notation: durations after a slash (`C4/e` eighth, `/q` quarter, `/h`
half, `/w` whole, `/0.75b` any beats), chords in brackets `[C4 E4 G4]/h`, repeats `(C4 D4)*4`, dynamics `p mf f`.

```python
from tonicmusic import *

song = Song("Compact", tempo=100)
piano = song.instrument("piano")
piano.notes("mf (C4/e E4 G4 E4)*2 [F3 A3 C4]/h [G3 B3 D4]/h")
song.render()
```

Next: [Mixing and export](06-mixing-and-export.md).
