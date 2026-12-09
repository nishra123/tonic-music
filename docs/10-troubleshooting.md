# 10. Troubleshooting and FAQ

## Error messages

Tonic stops at the first mistake with one line that names the line of your script:

| message | what to do |
|---|---|
| `unknown instrument 'violn'. Did you mean 'violin'?` | fix the name; `find_instruments("vio")` searches |
| `'H4' is not a note, swara, rest, chord or drum` | notes are `C D E F G A B` + octave: `B4`; drums only on `song.drums()` |
| `unknown chord type 'mjor'` | use `major`, `minor`, `7`, `maj7`, `m7`, `dim`, `sus4` ... ([chords](03-chords-and-harmony.md)) |
| `unknown drum 'kik'. Did you mean 'kick'?` | drum names: [drums](instruments/drums.md#every-drum-name) |
| `beats must be more than 0` | `beats=` is a positive number: `0.5`, `1`, `2` |
| `loud must be one of ppp, pp, p, mp, mf, f, ff, fff or a number 1-127` | |
| `section 'verse' already exists; to play it again use song.again('verse')` | a section is written once, replayed with `again` |
| `theka() needs a taal` / `lehra() needs a raga` | add `taal=` / `raga=` to the `Song(...)` |
| `groove() without bars= fills the whole section, so nothing can follow it` | give `bars=` when a fill follows |
| `nothing to play yet` | the song has instruments but no notes |
| `No sounds installed yet` | run `tonic setup` ([Getting started](01-getting-started.md#install)) |
| `FluidSynth not found` / `ffmpeg not found` | run `tonic doctor`: it prints the install command for your system |
| `checksum mismatch` during `tonic setup` | the download was damaged or changed upstream; nothing was installed from it. Run `tonic setup` again |
| `No module named 'tonic'` | the Python package is `tonicmusic`: `from tonicmusic import *` |

A **note** (not an error) like `tonic: note: C3 is below the violin's natural range (G3-A7)` means the song still
renders but a real player could not play that note; move the part up with `octave=1` or choose another instrument.

## Common surprises

**My parts are out of sync.** Each instrument plays its calls one after another from the start of the section.
If the piano plays 16 beats and the bass 12, the bass stops 4 beats early. Count the beats of each part, or put
each block of music in its own section.

**A note is too quiet / loud.** `loud=` is per call; `volume=` is for the whole instrument.

**The song sounds robotic.** Add `humanize=0.3` to the Song, vary `loud=`, use `style="legato"` on melodies,
and for guitars use `strum` instead of `chord`.

**It sounds like a cheap keyboard.** That is the General MIDI library. Use better libraries for the important
parts: `library="vsco"` for orchestra, or add one ([Sound libraries](08-sound-libraries.md)).

**My drum fill came at the start.** Fills play where the drum part is: write `groove(..., bars=3)` first, then
`fill()`.

**I want a sound that isn't listed.** Any preset of any library works: `tonic presets <word>` searches the
default SoundFont, `tonic libraries <name>` lists a library.

## FAQ

**Is the WAV really lossless?** Yes. WAV (PCM) and FLAC store every sample exactly; Tonic synthesizes, mixes and
masters in 32-bit float and converts once at the end. Only the MP3 is lossy (320 kb/s).

**Can it sing words?** Not yet: the voice sounds sing vowels (aah, ooh). Render the music with Tonic and add a
recorded or synthesized vocal in a DAW using the stems and the MIDI file.

**Can I use the music commercially?** The music you write is yours. The sounds come from the libraries; the ones
bundled with Tonic allow commercial use of music made with them, but check the licence of any library you add.

**Can I edit the result in a DAW?** Yes: open the `.mid` (all parts as MIDI tracks) or render with `stems=True`
and `bit_depth=32`.

**How long can a song be?** There is no limit; longer songs just take longer to render.

**Does it need the internet?** No. Everything runs on your computer.
