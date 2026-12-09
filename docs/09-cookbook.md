# 9. Cookbook: complete tracks

Each recipe is a whole song you can copy, run and change. They are short on purpose: lengthen them with more
sections, `repeat=` and `song.again()`.

## Pop

```python
from tonicmusic import *

song = Song("Pop Song", tempo=112, master="cinematic", humanize=0.2)

piano  = song.instrument("bright_piano", volume=0.6, pan=-0.2)
guitar = song.instrument("acoustic_guitar", volume=0.6, pan=0.3)
bass   = song.instrument("fingered_bass", volume=0.85)
lead   = song.instrument("saw_lead", volume=0.45, reverb=0.35)
drums  = song.drums()

verse = ["A minor", "F major", "C major", "G major"]
chorus = ["F major", "G major", "C major", "A minor"]

with song.section("verse", repeat=2):
    for c in verse:
        piano.chord(c, beats=4, octave=4, loud="mp")
    bass.bassline(verse, pattern="root")
    drums.groove("pop", bars=4, fill="snare")

with song.section("chorus", repeat=2):
    for c in chorus:
        guitar.strum(c, pattern="D-DU-UDU")
    bass.bassline(chorus, pattern="octave")
    lead.play("C5 D5 E5 G5", beats=0.5).play("E5", beats=2).play("D5 C5", beats=1).play("A4", beats=8)
    drums.groove("rock", bars=3).fill("toms", beats=4)

song.render()
```

## Lo-fi hip-hop

```python
from tonicmusic import *

song = Song("Rainy Study", tempo=78, swing=0.55, swing_on=16, humanize=0.45, master="lofi")

keys = song.instrument("rhodes", volume=0.7, pan=-0.15, reverb=0.35, chorus=0.35)
bass = song.instrument("fingered_bass", volume=0.85, reverb=0.05)
rain = song.instrument("rain", volume=0.25)
vibes = song.instrument("vibraphone", volume=0.5, pan=0.25, reverb=0.45)
drums = song.drums("room", volume=0.8)

loop = ["Fmaj7", "Em7", "Dm9", "G7sus4"]

with song.section("loop", repeat=4):
    for c in loop:
        keys.chord(c, beats=4, octave=3, loud="mp")
    bass.bassline(loop, pattern="half")
    rain.play("C4", beats=16)
    drums.groove("lofi")
    vibes.rest(8).arpeggio("Dm9", beats=0.5, octave=4, times=1).play("A4", beats=1.5)

song.render()
```

## Rock

```python
from tonicmusic import *

song = Song("Highway", tempo=132, master="loud")

rhythm = song.instrument("distortion_guitar", "rhythm", volume=0.6, pan=-0.4)
lead   = song.instrument("overdrive_guitar", "lead", volume=0.6, pan=0.4)
bass   = song.instrument("picked_bass", volume=0.85)
drums  = song.drums("power")

riff = ["E5", "E5", "G5", "A5"]

with song.section("riff", repeat=2):
    for c in riff:
        rhythm.chord(c, beats=0.5, octave=2).chord(c, beats=0.5, octave=2).chord(c, beats=1, octave=2)
        rhythm.rest(2)
    bass.bassline(["E", "E", "G", "A"], pattern="eighths", octave=1)
    drums.groove("rock", bars=3).fill("rock", beats=4)

with song.section("solo"):
    for c in riff:
        rhythm.strum(c, pattern="D-D-D-D-")
    lead.play("E4 G4 A4", beats=0.5).slide("A4", "B4", beats=1).play("D5 B4", beats=0.5).play("A4", beats=3)
    lead.play("G4 A4 B4 D5", beats=0.5).play("E5", beats=6)
    bass.bassline(["E", "E", "G", "A"], pattern="eighths", octave=1)
    drums.groove("punk")

song.render()
```

## EDM / house

```python
from tonicmusic import *

song = Song("Club Lights", tempo=124, master="loud")

chords = song.instrument("polysynth_pad", volume=0.45, reverb=0.4)
bass   = song.instrument("synth_bass_1", volume=0.8)
lead   = song.instrument("saw_lead", volume=0.5, reverb=0.3)
drums  = song.drums("dance")

prog = ["A minor", "F major", "C major", "G major"]

with song.section("build"):
    for c in prog:
        chords.chord(c, beats=4, octave=4)
    drums.beat(kick="x---x---x---x---", repeat=3)
    drums.roll("snare", beats=4, start="p", end="ff", speed=0.25)
    song.tempo_ramp(120, 124)

with song.section("drop", repeat=2):
    for c in prog:
        for _ in range(4):
            chords.chord(c, beats=0.5, octave=4, style="staccato").rest(0.5)
    bass.bassline(prog, pattern="octave")
    for _ in range(2):
        lead.play("E5 E5 G5 A5", beats=0.5).play("C6 A5", beats=1).play("G5 E5 D5 C5", beats=0.5)
        lead.play("D5 E5", beats=1).rest(2)
    drums.groove("house")

song.render()
```

## Jazz trio

```python
from tonicmusic import *

song = Song("Blue Hour", tempo=132, swing=0.6, humanize=0.35, master="warm")

piano = song.instrument("piano", volume=0.65)
bass  = song.instrument("upright_bass", volume=0.9)
drums = song.drums("jazz", volume=0.7)

changes = ["Dm7", "G7", "Cmaj7", "A7", "Dm7", "G7", "Cmaj7", "Cmaj7"]

with song.section("chorus", repeat=2):
    for c in changes:
        piano.rest(0.5).chord(c, beats=0.5, octave=4, style="staccato").rest(1).chord(c, beats=2, octave=4)
    bass.bassline(changes, pattern="walking")
    drums.groove("jazz")

song.render()
```

## Orchestral / film

```python
from tonicmusic import *

song = Song("Dawn of Heroes", tempo=76, master="cinematic")

strings = song.instrument("strings", volume=0.55, reverb=0.55)
celli   = song.instrument("cello", library="vsco", volume=0.7)
horn    = song.instrument("french_horn", volume=0.7, reverb=0.45)
timp    = song.instrument("timpani", volume=0.7)
harp    = song.instrument("harp", volume=0.5, pan=0.4)

theme = ["D minor", "Bb major", "F major", "C major"]

with song.section("rise"):
    strings.fade(0.2, 1.0)
    for c in theme:
        strings.chord(c, beats=4, octave=3)
        harp.arpeggio(c, beats=0.25, octave=4, times=4, pattern="updown")
    celli.play("D3", beats=8, style="legato").play("F3 C3", beats=4, style="legato")
    timp.tremolo("D2", beats=4, loud="p").rest(8).play("C2", beats=4, loud="f")

with song.section("theme"):
    for c in theme:
        strings.chord(c, beats=4, octave=3, loud="f")
    horn.play("D4 F4 A4", beats=1).play("D5", beats=3).play("C5 Bb4 A4", beats=1).play("F4", beats=5)
    horn.play("E4 F4 G4", beats=1).play("A4", beats=3)
    timp.play("D2", beats=4, loud="f").rest(8).play("C2 C2 C2", beats=1, loud="ff").play("F2", beats=1)

song.render()
```

## Indian classical (riyaz)

See [Indian classical](07-indian-classical.md#a-complete-riyaz-track) for a full riyaz track with tanpura,
tabla, harmonium and swarmandal, and `examples/riyaz_yaman.py` for a composition with sitar.

## Recipes for common tasks

**A part that repeats with variations:**

```python
from tonicmusic import *

song = Song("Variations", tempo=100)
piano = song.instrument("piano")

def phrase(ending):
    piano.play("E4 G4 A4", beats=0.5).play(ending, beats=2.5)

for ending in ["C5", "B4", "A4", "G4"]:
    phrase(ending)

song.render()
```

**Random but repeatable melody** (the same every run because of the seed):

```python
from tonicmusic import *
import random

random.seed(42)
song = Song("Generative", tempo=90)
bells = song.instrument("music_box")

scale = ["C5", "D5", "E5", "G5", "A5", "C6"]
for _ in range(16):
    bells.play(random.choice(scale), beats=random.choice([0.5, 0.5, 1]))

song.render()
```

**One section only, fast:** `tonic render song.py --section chorus` or `song.render(section="chorus")`.
