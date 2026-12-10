# 1. Getting started

## Install

Tonic needs Python 3.10+, two free audio programs and a set of instrument sounds.

| What | Why | Get it |
|---|---|---|
| Python package | the language | `pip install -e .` inside the `tonic` folder (once published: `pip install tonic-music`) |
| FluidSynth | plays SoundFont instruments | Windows: the win64 zip from github.com/FluidSynth/fluidsynth/releases (add its `bin` to PATH); macOS: `brew install fluid-synth`; Linux: `sudo apt install fluidsynth` |
| ffmpeg | mixing, mastering, WAV / FLAC / MP3 | Windows: `winget install --id Gyan.FFmpeg`; macOS: `brew install ffmpeg`; Linux: `sudo apt install ffmpeg` |
| sounds | the instruments | `tonic setup` downloads GeneralUser GS (32 MB, free). `tonic setup --orchestra` adds the VSCO 2 orchestra, `--all` everything (about 760 MB) |

Every download is pinned to an exact version and checked against a SHA-256 checksum. Sounds go in your user data
folder (Windows `%LOCALAPPDATA%\tonic`, macOS `~/Library/Application Support/tonic`, Linux `~/.local/share/tonic`);
set `TONIC_HOME` to use another folder.

Check everything is found; each missing piece is shown with the command that installs it:

```powershell
tonic doctor
```

In Python the package is called `tonicmusic` (`from tonicmusic import *`); the command is `tonic`.

## No install: the playground

The [playground](https://nishra123.github.io/tonic-music/playground/) runs Tonic inside your browser (Python
through Pyodide, the same GeneralUser GS sounds). Choose a style and a mood, or describe a song in words, and it
writes a starter song you can edit; it plays again as you type. Nothing you write is sent anywhere.

Switch on **AI** next to the prompt box to change songs in plain words: "add a flute melody in the chorus",
"make it slower", "use a violin instead". A small model (Qwen3.5 0.8B fine-tuned for Tonic, about 490 MB, Apache-2.0:
[Nishra014/tonic-qwen3.5-0.8b](https://huggingface.co/Nishra014/tonic-qwen3.5-0.8b)) downloads once and runs
inside the page, fastest with a graphics card (WebGPU). It always starts from a working
song; Tonic checks every answer and sends any mistake back to the model to fix, and if it still fails your song
is left as it was. Ctrl+Z undoes a change. Your words and code stay on your computer.

The same starter songs come from the command line:

```powershell
tonic new "calm jazz with saxophone, 45 seconds"      # writes calm_jazz.py and says what it understood
tonic new "energetic rock, 140 bpm" --render          # and renders it
```

## Your first song

Make a file `my_song.py`:

```python
from tonicmusic import *

song = Song("My First Song", tempo=90)      # a song at 90 beats per minute

piano = song.instrument("piano")            # pick an instrument

piano.play("C4 E4 G4 E4", beats=1)          # four notes, one beat each
piano.play("F4 A4 C5 A4", beats=1)
piano.chord("C major", beats=4)             # a chord held for 4 beats

song.render()
```

Run it:

```powershell
python my_song.py
```

Tonic prints a timeline, then writes `out/my_song.wav` (studio-quality, lossless) and `out/my_song.mp3` next to
your script. Open them in any player.

## What just happened

- `Song(...)` created a song. `tempo=90` means 90 beats per minute.
- `song.instrument("piano")` added a piano part and gave it the name `piano` in your code.
- `piano.play("C4 E4 G4 E4", beats=1)` played four notes **one after another**, each 1 beat long.
- `piano.chord("C major", beats=4)` played three notes **together** for 4 beats.
- `song.render()` synthesized the notes, mixed, mastered (EQ, compression, loudness -14 LUFS, peak limiter) and
  saved the files.

## Add a second instrument

Every instrument has its own timeline. They all start at the same moment:

```python
from tonicmusic import *

song = Song("Two Parts", tempo=90)
piano = song.instrument("piano")
bass = song.instrument("fingered_bass")

piano.chord("C major", beats=4).chord("F major", beats=4)
bass.play("C2 C2 C2 C2 F2 F2 F2 F2", beats=1)

song.render()
```

The piano and the bass play at the same time, because each part starts at the beginning.

## Add drums

```python
from tonicmusic import *

song = Song("With Drums", tempo=96)
piano = song.instrument("piano")
drums = song.drums()

piano.chord("A minor", beats=4).chord("F major", beats=4)
drums.groove("pop", bars=2)

song.render()
```

`groove("pop", bars=2)` plays two bars of a ready-made pop beat. There are 25 styles: see
[drums](instruments/drums.md).

## Three ways to run a song

```powershell
python my_song.py                      # just run it
tonic render my_song.py --flac         # the CLI, with every option (see Mixing and export)
tonic check my_song.py                 # only check it and show the timeline, no audio (fast)
```

## Getting help inside Python

```python
from tonicmusic import *

print(about("cello"))                  # what a cello is, its range, how to write for it, an example
print(find_instruments("guitar"))      # every instrument matching a word
print(find_instruments(family="brass"))
```

If you make a mistake Tonic stops with one clear line and the line number of your script:

```text
tonic: unknown instrument 'violn'. Did you mean 'violin' or 'viola'? (my_song.py line 4)
```

Next: [Notes and rhythm](02-notes-and-rhythm.md).
