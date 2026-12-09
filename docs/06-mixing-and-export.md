# 6. Mixing and export

## The mix: volume, pan, reverb

Set these when you create each instrument (see [Playing each instrument](05-playing-instruments.md)):

| setting | range | rule of thumb |
|---|---|---|
| `volume` | 0-1 | lead 0.7-0.9, chords 0.5-0.7, pads 0.3-0.5, effects 0.2-0.4 |
| `pan` | -1 left ... 1 right | bass, kick, snare, lead vocal-like lines in the centre; guitars, keys, percussion spread left/right |
| `reverb` | 0-1 | drums and bass dry (0.05-0.15), keys 0.25-0.35, strings and pads wet (0.5-0.7) |
| `chorus` | 0-1 | electric piano 0.3, pads 0.2, everything else 0 |

```python
from tonicmusic import *

song = Song("Mix", tempo=96)
bass   = song.instrument("bass", volume=0.85, reverb=0.05)
keys   = song.instrument("rhodes", volume=0.6, pan=-0.35, reverb=0.3, chorus=0.3)
guitar = song.instrument("clean_guitar", volume=0.55, pan=0.35)
pad    = song.instrument("warm_pad", volume=0.3, reverb=0.7)

bass.bassline(["Am7", "Dm7"], pattern="eighths")
keys.chord("Am7", beats=4, octave=3).chord("Dm7", beats=4, octave=3)
guitar.strum("Am7", pattern="x-x-x-x-").strum("Dm7", pattern="x-x-x-x-")
pad.chord("Am7", beats=8, octave=3)

song.render()
```

## Mastering

Every render is mastered: silence trimmed, a tone-shaping EQ and gentle compression, loudness normalised (two
passes, linear), a true-peak limiter at -1 dBTP, short fades. Choose the character with `master=`:

| master | sound | loudness |
|---|---|---|
| `"clean"` | transparent, only a low cut | -14 LUFS |
| `"warm"` | fuller lows, softer highs, gentle glue | -14 LUFS |
| `"cinematic"` (default) | wide, airy, controlled lows | -14 LUFS |
| `"loud"` | punchy, compressed | -10 LUFS (club / EDM) |
| `"lofi"` | band-limited, dusty mids | -14 LUFS |

-14 LUFS is the level Spotify, YouTube and Apple Music play at. Set an exact target with
`Song(..., loudness=-16)`. Override for one render: `song.render(master="loud")`.

## Formats and quality

```python
from tonicmusic import *

song = Song("Export", tempo=100)
piano = song.instrument("piano")
piano.chord("C major", beats=4)

song.render(
    "my_track",              # file name (default: the script's name)
    folder="exports",        # where (default: out/ next to the script)
    format="wav+flac+mp3",   # any of wav, flac, mp3 joined with +   (default "wav+mp3")
    sample_rate=48000,       # 44100, 48000, 88200, 96000
    bit_depth=24,            # 16, 24, 32 (float)
)
```

| format | what it is | use it for |
|---|---|---|
| **WAV** | lossless, uncompressed PCM | the master copy, editing, video, distribution (DistroKid, CD Baby ...) |
| **FLAC** | lossless, compressed (about half the size, bit-identical audio) | archiving, hi-res downloads |
| **MP3** | 320 kb/s CBR, lossy | sharing, previews, phones |

| quality | choose |
|---|---|
| `sample_rate=44100, bit_depth=16` | CD standard; 16-bit is dithered (TPDF) for a clean fade-out |
| `sample_rate=48000, bit_depth=24` | **studio default**: video, streaming, YouTube |
| `sample_rate=96000, bit_depth=24` | hi-res release, further processing |
| `bit_depth=32` | 32-bit float, for importing into a DAW to keep mixing |

How the quality is kept: every instrument is synthesized at your chosen sample rate, mixed and mastered in
32-bit float, and only the final file is converted, once. MP3s are made from that same master (capped at 48 kHz).

## Stems, MIDI and video

```python
from tonicmusic import *

song = Song("Extras", tempo=100)
piano = song.instrument("piano")
piano.chord("C major", beats=4)

song.render(stems=True, video=True)
```

- Every render also writes a **MIDI file** (`.mid`) you can open in any DAW or notation program.
- `stems=True` writes one WAV per sound library / instrument group into `name_stems/`.
- `video=True` writes an MP4 with a moving spectrum (1080p), ready for YouTube.
- `open=True` opens the result in your default player (Windows).

## The same options on the command line

```powershell
tonic render song.py --flac --rate 96000 --bits 24
tonic render song.py --master loud --no-mp3
tonic render song.py --section chorus           # only one section
tonic render song.py --stems --video -o exports
tonic render song.py --midi-only                # just the MIDI
```

Command-line options override what the script asks for.

Next: [Indian classical](07-indian-classical.md).
