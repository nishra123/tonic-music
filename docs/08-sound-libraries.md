# 8. Sound libraries

Tonic plays notes with **sample libraries**: recordings of real instruments, one per note (or per few notes), in
the open SoundFont (`.sf2` / `.sf3`) and SFZ (`.sfz`) formats. The better the library, the more real the song
sounds. You can mix libraries freely in one song; each is rendered as its own stem and mixed.

## What comes with Tonic

| library | format | what | licence |
|---|---|---|---|
| `generaluser` (default) | sf2 | GeneralUser GS: all 128 General MIDI sounds plus many bank variations and the drum kits | free (see its licence file) |
| `musescore` | sf2 | MuseScore General: used automatically for the six sounds where it won an automated (earshot) comparison: strings, choir, French horn, alto sax, kalimba, dulcimer | MIT |
| `vsco` | sfz | VSCO 2 Community Edition: real orchestral samples - violins, violas, celli, double bass, horn, trumpet, trombone, tuba, flute, oboe, clarinet, bassoon, harp, timpani | CC0 |

See what is installed:

```powershell
tonic libraries              # every library
tonic libraries vsco         # the instruments inside one library
tonic presets guitar         # search inside the default SoundFont
```

## Choosing a library for an instrument

```python
from tonicmusic import *

song = Song("Orchestra", tempo=72)
celli   = song.instrument("cello", library="vsco")          # real orchestral cello section
horn    = song.instrument("vsco:horn")                       # the same thing, short form
strings = song.instrument("strings", library="musescore")

celli.play("C3 G3 E3 C3", beats=2, style="legato")
horn.play("G3 C4 E4", beats=2)
strings.chord("C major", beats=8, octave=3)

song.render()
```

Without `library=`, Tonic picks: your song's own SoundFont if you set one, then `generaluser`, with
`musescore` for the sounds where an automated comparison preferred it.

## Adding a library

Put files in a folder under `soundfonts/` in Tonic's data folder (`tonic doctor` prints where it is; `TONIC_HOME`
moves it). The folder name becomes the library name:

```text
<data folder>/soundfonts/
  world/            -> library "world"     (e.g. Proteus World .sf2 files: sitar, oud, erhu, tabla ...)
  my_piano/         -> library "my_piano"  (.sfz files, each instrument one file)
  something.sf2     -> library "something"
```

Then use any preset by name: `song.instrument("world:sitar")`, `song.instrument("piano", library="my_piano")`.
`tonic libraries world` lists the names.

**Stand-ins become real automatically.** Instruments like `oud`, `erhu`, `sarangi`, `santoor`, `shehnai`,
`bansuri`, `duduk`, `didgeridoo`, `tanpura` use the closest General MIDI sound until a library containing the real
instrument is installed; then Tonic finds and uses it with no change to your song.

A song can also bring its own SoundFont: `Song(..., soundfont="sounds/my_font.sf2")` (relative to the script).

## Where to find free libraries

| library | what | where |
|---|---|---|
| GeneralUser GS | complete GM set (the default) | schristiancollins.com |
| MuseScore General | complete GM set | musescore.org |
| VSCO 2 Community Edition | orchestra (SFZ) | versilian-studios.com (CC0) |
| Sonatina Symphonic Orchestra | orchestra (SFZ) | free, CC sampling-plus |
| Salamander Grand Piano | concert grand (SFZ) | free, CC-BY |
| Proteus 3 World | world instruments (SF2) | polyphone.io (free account) |
| FluidR3 GM | complete GM set | MIT |

Check each library's licence before you publish music made with it (most free ones allow any use of the music).

## How rendering works

```text
song.py -> notes -> MIDI -> FluidSynth (.sf2 libraries) --+
                         -> sfizz (.sfz libraries) -------+-> stems -> mix (32-bit float) -> master -> WAV / FLAC / MP3
```

Next: [Cookbook](09-cookbook.md).
