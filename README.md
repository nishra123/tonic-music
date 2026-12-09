# Tonic — write music as code

```
song.ton → parser → MIDI (.mid) ─┬─ FluidSynth + .sf2 libraries ─┐
                                 └─ sfizz + .sfz (VSCO orchestra) ┴→ stem mix → mastering → WAV · MP3 · MP4
```

**Try it without installing anything:** the [playground](https://nishra123.github.io/tonic-music/playground/)
runs Tonic in your browser. Pick a style and a mood or describe a song in words, get a starter song as code, change
it and hear it at once. Your code never leaves your computer.

```powershell
tonic new "sad lo-fi with piano and rain, 30 seconds"   # a starter song from plain words, as song code
tonic render examples\monsoon_raga.ton            # .mid + .wav + .mp3 into examples\out
tonic render song.ton -o out --video              # also an MP4 with a spectrum visual
tonic render song.ton --section chorus            # one section only
tonic check song.ton                              # parse + timeline, no audio
tonic instruments sitar                           # built-in instrument names
tonic presets guitar                              # every preset inside the default SoundFont
tonic libraries                                   # installed sound libraries
tonic libraries vsco                              # instruments inside one library
tonic render song.ton --stems                     # also one WAV per library / SFZ instrument
```

Needs: Python 3.10+, FluidSynth and ffmpeg. `tonic setup` downloads the sounds (checksummed; `--orchestra` adds VSCO
and, on Windows, sfizz for `.sfz` instruments); `tonic doctor` checks everything and prints the install command
for anything missing.

## Documentation

Beginner guide, every instrument with examples, and the API reference: **[the Tonic docs site](https://nishra123.github.io/tonic-music/)**.
Publishing as a library: [PACKAGING.md](https://github.com/nishra123/tonic-music/blob/main/PACKAGING.md).

## Songs in Python

A song can be an ordinary Python script. Install once (`pip install -e .` in this folder, then `tonic setup`), then:

```python
from tonicmusic import *

song = Song("First Song", tempo=96, master="warm")

piano = song.instrument("piano", volume=0.75)
bass  = song.instrument("fingered_bass", octave=-1)
drums = song.drums()

progression = ["C major", "A minor", "F major", "G major"]

with song.section("intro"):
    for name in progression:
        piano.arpeggio(name, beats=0.5, times=2)

with song.section("verse", repeat=2):
    for name in progression:
        piano.chord(name, beats=4, loud="mp")
        root = chord(name, octave=3)[0]          # chord() is a list of notes: ['C3', 'E3', 'G3']
        bass.play([root] * 4)
    drums.beat(kick="x-------x-x-----", snare="----x-------x---", hihat="x-x-x-x-x-x-x-x-", repeat=4)

with song.section("outro"):
    piano.chord("C major", beats=8, style="legato")
    song.fade(1, 0)

song.render()          # examples\out\first_song.wav + .mp3 + .mid
```

```powershell
python examples\first_song.py                     # run it like any script
tonic render examples\first_song.py --video       # or through the CLI, with every render option
tonic check examples\first_song.py                # timeline only, no audio
```

Every part plays its calls one after another inside the current section. All of Python works: variables,
loops, functions (a `def chorus():` you call twice), `if`, lists, `random` with a fixed seed.

| Call | What it does |
|---|---|
| `Song(title, tempo=100, time="4/4", sa=, raga=, taal=, swing=, swing_on=8, humanize=, master="cinematic", seed=7)` | a new song; `tempo` is BPM or a laya name |
| `song.instrument(sound, name=None, volume=0.8, pan=0, reverb=0.25, chorus=0, octave=0, loud="mf", library=None)` | a part; `library="vsco"` or `"vsco:horn"` picks a library |
| `song.drums(kit="standard")`, `song.tabla()`, `song.tanpura(tuning="pa")` | drum kit, synthesized tabla, tanpura |
| `with song.section(name, repeat=1, tempo=None, cycles=None, accelerate=None):` | a section; playing outside any section makes one called `main` |
| `song.again(name, times=1)`, `song.arrange("intro", "verse*2", "outro")` | replay a section; set the whole order |
| `song.fade(a, b)`, `song.tempo_ramp(a, b)` | over the current section: fade everything, glide the tempo |
| `part.play(notes, beats=1, loud=None, style=None)` | notes as text `"C4 E4 G4"`, a list, sargam `"S R G"`, drum or bol names, or a `chord(...)` |
| `part.chord(name, beats=4, octave=4)`, `part.arpeggio(name, beats=0.5, times=1, up=True)` | `"C major"`, `"Am7"`, `"F#m7b5"`, `"C4 E4 G4"` |
| `part.rest(beats)`, `part.slide(a, b, beats=2)`, `part.hit("kick", "snare")` | silence, glide between two notes, drum hits |
| `part.beat(step=0.25, repeat=1, kick="x---", snare="----", hihat=...)` | step patterns from the start of the section (`x` hit, `X` accent, `o` ghost, `-` rest) |
| `part.fade(a, b)` | fade one part over the current section |
| `part.theka(cycles, speed="thah")`, `.tihai()`, `.drone()`, `.lehra()`, `.strum()` | the riyaz generators (need `taal=` / `raga=`) |
| `part.notes("C4/e D4 (E4 F4)*2")` | the compact .ton notation, for power users |
| `song.render(file=None, folder=None, video=False, stems=False, mp3=True, master=None, open=False)` | synthesize, mix, master; returns the WAV path |
| `song.code()` | the same song as .ton text |

`loud` is `ppp pp p mp mf f ff fff` or 1-127 and applies to that call only. `style` is `staccato`, `accent` or
`legato`. Calls chain: `sitar.play("N D", beats=1).play("P", beats=2)`.

Mistakes stop the script with one line that names your own line, and typos get suggestions:

```
tonic: unknown instrument 'violn'. Did you mean 'violin' or 'viola'? All sounds: tonic instruments (song.py line 5)
tonic: unknown chord type 'mjor' in 'C mjor'. Did you mean 'major' or 'major9' or 'major7'? ... (song.py line 9)
```

`examples\lofi_rain.py` and `examples\riyaz_yaman.py` are the two .ton demos written in Python; each compiles to
exactly the same MIDI events as its .ton twin.

## A song (.ton notation)

```
title "Lofi Rain"
tempo 78
time 4/4
swing 0.55 16          # 0..1, on 8ths (default) or 16ths
humanize 0.4           # timing + velocity looseness, seeded (seed 7)
master lofi            # clean | warm | cinematic | loud | lofi
loudness -14           # LUFS target (optional; preset sets one)

instrument keys rhodes        vol 0.7 pan -0.2 reverb 0.35 chorus 0.3
instrument bass fingered_bass vol 0.85 octave -1
instrument beat drums:room
instrument odd  bank 8 program 24        # any preset by number (ukulele here)

let chords = Fmaj7@3/w | Em7@3/w | Dm9@3/w | G7@3/w

section verse {
  keys: mp $chords
  bass: F2/q. F2/e ~/q A2/q | E2/h G2/h | D2/w | G2/w
  beat kick:  x-----x---x----- x-----x-x-------
  beat snare: ----x-------x--- ----x-------x-o-
  cue keys fade 0.4 -> 1.0
}
section chorus { ... }

arrange verse chorus verse chorus*2
```

## Notes, line by line

| write | means |
|---|---|
| `C4  F#3  Bb5  C-1` | note (octave 4 = middle C) |
| `/w /h /q /e /s /t` | whole · half · quarter · 8th · 16th · 32nd (also `/1 /2 /4 /8 /16 /32`) |
| `/q.`  `/q..`  `/e3` | dotted · double-dotted · triplet |
| `/1.5b` | any length in beats |
| durations are **sticky** | `C4/e D4 E4` → three 8ths (each line starts at a quarter) |
| `~`  `~/h` | rest |
| `[C4 E4 G4]/h` | notes played together |
| `Cmaj7@3/w  Am@4  Bb7@2  F#m7b5@3` | chord symbol at an octave (`@` is required) |
| `D4~F#4/h` | slide/glide (meend, bend) up to 12 semitones |
| `(A4 C5 E5)*4` | repeat a group (nestable) |
| `$name` | insert a `let` pattern |
| `pp p mp mf f ff fff` | set loudness for following notes (lowercase only: capital `P` is the swara Pa) |
| `!100` `>` `'` `=` | exact velocity · accent · staccato · full legato |
| `|` | bar line (ignored, for reading) |
| `kick snare hat ohat crash ride tom1..` | drum hits on a `drums` instrument (`dha dhin tin ta ge ke` map to hand drums) |
| `beat kick: x-o-X---` | drum grid, one 16th per char: `x` hit · `X` accent · `o` ghost · `-`/`.` rest; `kick/8:` for 8th steps |

Lines for the same instrument inside a section continue one after another; grid lines all start at the
section start. A section lasts as long as its longest line, rounded up to whole bars.

## Cues
```
cue tempo 84 -> 104        # tempo ramp across the section
cue strings fade 0 -> 1    # swell one instrument (CC11 expression)
cue all fade 1 -> 0        # fade everything
tempo 72                   # instant tempo for this section
```

## Sound libraries

| library | install | what | licence |
|---|---|---|---|
| `generaluser` (default) | `tonic setup` | GeneralUser GS 2.0.3 | free, GeneralUser licence |
| `musescore` | `tonic setup --musescore` | MuseScore General 0.2 | MIT |
| `vsco` | `tonic setup --orchestra` | VSCO 2 CE real orchestral recordings (sfz) | CC0 |
| any folder | drop `.sf2`/`.sf3`/`.sfz` into `<data folder>/soundfonts/<name>/` | becomes library `<name>` | yours to check |

`tonic doctor` prints where the data folder is; `TONIC_HOME` moves it.

```
instrument celli  vsco:celli              # a named instrument in a library
instrument oud    world:oud               # any preset by its name (spaces/dashes ignored)
instrument pad    program 89 lib musescore
instrument erhu   erhu                    # plain world names look in add-on libraries first,
                                          # else fall back to the GM stand-in (check shows "! stand-in")
```
Plain GM names go to the library that scored best for that instrument in an earshot shoot-out
(GeneralUser for most; MuseScore for string section, choir, French horn, alto sax, kalimba, dulcimer).
`vsco:` names: `violins violas celli violins_pizz horn trumpet trombone tuba flute oboe bassoon timpani`.
VSCO instruments only sound inside their recorded range; `check`/`render` warn about notes outside it.
Each library renders as its own stem (VSCO stems get a computed hall reverb from `reverb`), then all stems
are mixed and mastered together.

**World pack (Proteus 3 World, credit required):** download "Proteus3 Presets.sf2" and
"Proteus3 Instruments.sf2" from polyphone.io (free account) into `<data folder>/soundfonts/world/`. Then `oud`, `erhu`,
`santoor`, `tanpura`, `tabla`, `shehnai`, `didgeridoo`, `ney`, `suling`, `mbira`, `gamelan`... use the real
recordings automatically, and `tonic libraries world` lists everything in it.

## Instruments
All 128 General MIDI names (`piano`, `cello`, `sitar`, `koto`, `shamisen`, `kalimba`, `bagpipe`, `steel_drums`,
`taiko`, `shakuhachi`, `pan_flute`, ...), GeneralUser GS variations (`ukulele`, `mandolin`, `taisho_koto`,
`tin_whistle`, `carillon`, `full_orchestra`, `woodwind_choir`, `rain`, `thunder`, ...) and world aliases
(`santoor`, `harmonium`, `bansuri`, `shehnai`, `erhu`, `sarangi`, `mbira`, `guzheng`, `duduk`, `oud`, ...).
Aliases point at the closest GM sound, so `oud` plays a nylon guitar. For the real thing, load a SoundFont that has
it and use `bank B program P`. Drum kits: `drums`, `drums:room|power|electronic|808|dance|jazz|brush|orchestra|sfx`.
Limit: 15 melodic instruments + one drum kit per song (the MIDI channel count).

## Mastering
Each preset is an ffmpeg chain: silence trim → high-pass/EQ → glue compression → two-pass EBU R128 loudness
normalisation (-14 LUFS, `loud` = -10) → true-peak limit at -1 dBTP → fades → 48 kHz / 24-bit WAV, then a
320 kbps MP3. Reverb and chorus come from FluidSynth, set per instrument.

## Riyaz: Hindustani practice accompaniment in code

Modeled on iShala-style riyaz apps (tabla + tanpura + harmonium lehra + swarmandal, tunable Sa, taal, tempo,
accelerate), but everything is code you can edit. See `examples/riyaz_yaman.ton`.

```powershell
tonic riyaz --raga yaman --taal teental --sa C# --tempo madhya --minutes 5
tonic riyaz --raga bhupali --taal jhaptaal --sa A --cents 8 --tempo 80 --accelerate 4 --max 160 --tihai
tonic riyaz --raga bageshri --taal ektaal --sa G# --tanpura ma --no-swarmandal --layakari dugun
tonic taals          # 14 taals with their thekas
tonic ragas          # 20 ragas with aaroh | avroh
```
Each run writes the `.ton` it played (so you can keep editing it) plus WAV/MP3.

| write | means |
|---|---|
| `sa C#` · `sa A3 +12` | tonic pitch, optional fine tune in cents (±100) |
| `raga yaman` | swaras, aaroh/avroh; drives lehra/swarmandal; warns about notes outside the raga |
| `taal teental` | avart length (sections round to whole avarts), vibhags, theka |
| `tempo madhya` | laya names: ati_vilambit 30, vilambit 45, madhya_vilambit 65, madhya 90, madhya_drut 120, drut 160, ati_drut 260 (or any BPM; 1 beat = 1 matra) |
| `accelerate 4 max 160` | in a section: +4 BPM every avart, capped |
| `cycles 8` | in a section: length in avarts for generated parts |
| `S r R g G m M P d D n N` | sargam (lower case = komal, `M` = tivra Ma); `S^` upper octave, `N,` lower octave; works with durations, slides (`R~G`), chords, repeats |
| `dha dhin tin na ta ge ka ti ra ki ta` | tabla bols on a `tabla` instrument (`dha` = na + ge, `dhin` = tin + ge) |

Generated parts (fill the section unless counted):

| line | plays |
|---|---|
| `tabla: theka` · `theka*4` · `theka:dugun*2` | the taal's theka; layakari `thah dugun tigun chaugun`; sam and vibhags accented |
| `tabla: theka*3 tihai` | ends with `dha tirakita dha` ×3, last dha landing on the next sam |
| `tanpura: drone` | Pa/Ma/Ni–Sa–Sa–low Sa cycle; options `tuning pa\|ma\|ni\|komal_ni`, `pluck 1.1` (seconds) |
| `harmonium: lehra` | a repeating nagma from the raga's aaroh/avroh fitted to the avart |
| `swarmandal: strum` | a two-octave glissando over the raga's swaras on every sam |

### Synthesized tuned tabla

`instrument tabla tabla` is a tabla made entirely in code (`tabla_synth.py`, modal synthesis, no recordings),
**with the dayan tuned to your Sa** (moved into its usual 240-370 Hz range; Sa = C#4 gives a 277.2 Hz dayan).
The bayan sits around 85-125 Hz with the palm glide on `ge`. Strokes: `na/ta tin tun/tu ti/te/di ra ge/ga ka/ke/kat`
(composites `dha = na+ge`, `dhin/dhi/din = tin+ge`), each at two dynamics with two round-robin takes; a new dayan
stroke chokes the ringing one, as on the real drum. Each tuning is built once (about 6 s) into Tonic's cache folder.

`instrument tabla drums` keeps the old GM hand-drum mapping.

How it measures (earshot, not a listening test): single strokes read as a tabla stroke at z +3.9 to +4.9
("strong"; `ge` is picked over conga/marimba alternatives), the whole theka reads as hand drums (congas 56%,
tabla 10%) where the GM mapping read as a wood block (97%). Its realness score is low (0.12): it still sounds
synthesized next to a recorded tabla. For recorded tabla, install a tabla SoundFont and map the bols to it.

## Licence

Tonic's code is licensed under the [Apache License 2.0](https://github.com/nishra123/tonic-music/blob/main/LICENSE). The sounds and programs it downloads or runs
(GeneralUser GS, MuseScore General, VSCO 2 CE, sfizz, FluidSynth, ffmpeg) keep their own licences: see [NOTICE](https://github.com/nishra123/tonic-music/blob/main/NOTICE).
Music you make with Tonic is yours.
