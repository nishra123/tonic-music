# Tonic documentation

Tonic is a music programming language built on Python. You write a song as a short Python script; Tonic plays
it on real instrument samples, mixes it, masters it like a studio would, and saves it as lossless WAV / FLAC
and MP3.

```python
from tonicmusic import *

song = Song("Hello Music", tempo=100)
piano = song.instrument("piano")

piano.play("C4 D4 E4 F4 G4", beats=0.5)
piano.chord("C major", beats=4)

song.render()          # -> out/hello_music.wav + .mp3
```

## Learn it in order

| # | Guide | You will learn |
|---|---|---|
| 1 | [Getting started](01-getting-started.md) | install, your first song, how to run it |
| 2 | [Notes and rhythm](02-notes-and-rhythm.md) | note names, octaves, beats, rests, loudness, styles |
| 3 | [Chords and harmony](03-chords-and-harmony.md) | chord names, progressions, inversions, arpeggios |
| 4 | [Song structure](04-song-structure.md) | sections, repeats, arrangement, tempo, time signatures, swing |
| 5 | [Playing each instrument](05-playing-instruments.md) | configuring instruments; strumming, picking, basslines, drum grooves, ornaments |
| 6 | [Mixing and export](06-mixing-and-export.md) | volume, pan, reverb, mastering presets, WAV / FLAC / MP3, sample rate, stems, video |
| 7 | [Indian classical](07-indian-classical.md) | Sa, ragas, taals, sargam, tabla, tanpura, riyaz tracks |
| 8 | [Sound libraries](08-sound-libraries.md) | better samples: orchestra, world instruments, your own SoundFonts |
| 9 | [Cookbook](09-cookbook.md) | complete tracks: pop, lo-fi, rock, EDM, jazz, orchestral, Indian |
| 10 | [Troubleshooting](10-troubleshooting.md) | error messages, common mistakes, FAQ |

## Look things up

- [All instruments](instruments/README.md): one page per family, each instrument with its range, tips and an
  example you can run: [keyboards](instruments/keyboards.md), [guitars](instruments/guitars.md),
  [bass](instruments/bass.md), [strings](instruments/strings.md), [brass](instruments/brass.md),
  [woodwinds](instruments/woodwinds.md), [drums](instruments/drums.md), [world](instruments/world.md) and more.
- [API reference](reference.md): every function and option.
- [The .ton notation](https://github.com/nishra123/tonic-music#a-song-ton-notation): Tonic's compact text format, for power users.

## The five ideas

1. A **Song** holds everything: title, tempo, instruments, sections.
2. An **instrument** (a part) is made with `song.instrument("violin")`. It plays notes **one after another**.
3. A **section** (`with song.section("chorus"):`) is a block of time. Every instrument in it starts together
   at the beginning of the section.
4. **Beats** measure time: `beats=1` is one beat (a quarter note in 4/4), `beats=0.5` is half a beat.
5. `song.render()` turns it all into audio.
