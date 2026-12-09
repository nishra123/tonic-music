"""
The Tonic instrument catalog: every built-in sound with its family, playable range, what it is, how to write
for it, and the kind of example the docs show. Used by tonic.about(), tonic.find_instruments(), the range
warnings in the Python API, and tools/make_docs.py, which writes docs/instruments/*.md from it.

Ranges are written pitches as they SOUND (concert pitch), the comfortable range of a real player; the
synthesizer can go beyond them, the API warns when a part leaves them.
"""
from __future__ import annotations

from dataclasses import dataclass, field

# example kinds -> how the docs demonstrate an instrument
#   keys: chords + melody   guitar: strum   bass: bassline   melody: tune   mallet: arpeggio
#   pad: long chords   drone: long notes   fx: one long sound   hit: single strikes   kit: drum grid


@dataclass
class Family:
    key: str
    title: str
    intro: str
    how: list[str]                 # how to write for this family, beginner tips
    calls: list[str]               # the Tonic calls that suit it


@dataclass
class Entry:
    name: str
    family: str
    low: str
    high: str
    about: str
    tip: str = ""
    kind: str = "melody"
    aliases: list[str] = field(default_factory=list)


FAMILIES = [
    Family("keyboards", "Pianos & keyboards",
           "Instruments played from a keyboard with hammers, tines or plucks. They can play melody and harmony "
           "at the same time, so one keyboard part can carry a whole song.",
           ["Left hand = low chords or bass notes (octave 2-3), right hand = melody (octave 4-5). Write them as "
            "two parts (`left = song.instrument('piano', 'left')`) so each has its own rhythm.",
            "Block chords: `piano.chord('C major', beats=4)`. Broken chords: `piano.arpeggio('C major', "
            "pattern='alberti')`.",
            "Use `inversion=1` or `2` so chords move smoothly: C major -> F major/inversion 2 keeps the hand still.",
            "Pianos fade naturally; long notes do not sustain forever. Repeat a chord rather than holding it 16 beats.",
            "`loud=` shapes the touch: pp for a ballad, f for rock comping."],
           ["play", "chord", "arpeggio", "notes"]),
    Family("mallets", "Mallets, bells & chromatic percussion",
           "Tuned bars, bells and tines struck with mallets. Bright attack, ringing decay: perfect for melodies, "
           "arpeggios and sparkle on top of a mix.",
           ["Short notes (beats=0.25-0.5) and arpeggios suit them best: `vibes.arpeggio('Am7', beats=0.25, times=4)`.",
            "Glockenspiel and celesta sound an octave or two above the written note; keep their parts high.",
            "Marimba and xylophone cannot sustain: for a long note, repeat it fast "
            "(`marimba.tremolo('C5', beats=2)`).",
            "Bells and chimes ring long: leave space (rests) between strikes."],
           ["play", "arpeggio", "tremolo"]),
    Family("organs", "Organs, accordions & harmonicas",
           "Wind- or tone-wheel instruments that sustain as long as a key is held. Great for pads, gospel, rock "
           "and folk chords.",
           ["Organs never fade: hold chords for whole bars (`organ.chord('F major', beats=4)`).",
            "Rock organ: short stabs with `style='staccato'` on the off-beats.",
            "Harmonium (`harmonium`) is the Indian reed organ: it follows the raga (`harmonium.lehra()` in riyaz).",
            "Accordion and harmonica are melody instruments: single notes and simple thirds."],
           ["chord", "play"]),
    Family("guitars", "Guitars & plucked strings",
           "Six-string (and friends) instruments, strummed or picked. Tonic voices guitar chords the way a guitarist "
           "holds them (open shapes) and strums them string by string.",
           ["Strumming: `guitar.strum('G major', pattern='D-DU-UDU', beats=4)` - D = down-strum, U = up-strum, "
            "x = muted chuck, - = let ring. Each letter is an equal slice of `beats`.",
            "Picking a chord: `guitar.pick('Am', pattern='p i m a m i', beats=4)` (thumb p plays the bass string).",
            "Lead lines: `guitar.play(...)`, and `guitar.slide('E4', 'G4', beats=1)` for a slide.",
            "Electric rhythm: `overdrive_guitar` / `distortion_guitar` with power chords: `guitar.chord('E5', octave=2)`.",
            "Muted guitar (`muted_guitar`) with 16th notes makes a funk chop."],
           ["strum", "pick", "chord", "play", "slide"]),
    Family("bass", "Bass",
           "The low end: it locks with the kick drum and tells the ear which chord is playing.",
           ["`bass.bassline(['C', 'A', 'F', 'G'], pattern='root-fifth')` writes a part from chord roots. Patterns: "
            "root, root-fifth, octave, walking, eighths, reggae, disco.",
            "Bass sounds an octave lower than written on paper; in Tonic you write the real pitch (E1-G4, mostly E1-G3).",
            "Keep it simple: one note per beat or two, landing on the chord root on beat 1.",
            "Slap bass: short notes (`style='staccato'`) with octave jumps."],
           ["bassline", "play"]),
    Family("strings", "Orchestral strings",
           "Bowed strings: violin, viola, cello, double bass and full sections. The heart of film and classical music.",
           ["Use sections (`strings`, or the VSCO `violins`, `celli`) for warm pads; solo `violin` for melody.",
            "Legato phrases: `style='legato'` so notes join without gaps.",
            "Articulations are separate sounds: `pizzicato_strings` (plucked), `tremolo_strings` (shivering bow).",
            "Classic voicing: double bass root (octave 2), cello fifth (3), viola third (4), violins melody (5).",
            "Swells: `part.fade(0.2, 1.0)` across a section, or `loud='pp'` -> `loud='f'` between phrases."],
           ["play", "chord", "trill", "fade"]),
    Family("brass", "Brass",
           "Trumpets, trombones, horns and tuba: powerful, bright, heroic. One breath per phrase.",
           ["Write phrases of 2-4 bars, then a rest to breathe.",
            "Fanfares: `trumpet.play('C5 C5 C5 G5', beats=0.5, style='accent')`.",
            "French horn is warm and noble; let it double the melody an octave below the strings.",
            "Brass section (`brass`) stabs: `brass.chord('Bb major', beats=0.5, style='staccato')` for funk and pop."],
           ["play", "chord"]),
    Family("woodwinds", "Woodwinds & saxophones",
           "Flutes, reeds and saxophones. Agile, expressive melody instruments.",
           ["Flute and piccolo float above everything: write them high and light.",
            "Clarinet and oboe carry sweet or plaintive melodies in the middle register.",
            "Saxophones: jazz and soul lines, use `slide` for scoops and `style='accent'` on off-beats.",
            "Woodwinds breathe too: rest every few bars.",
            "Ornaments: `flute.trill('E5', 'F#5', beats=2)`, `flute.grace('D5', 'E5', beats=1)`."],
           ["play", "trill", "grace", "slide"]),
    Family("voices", "Voices & choirs",
           "Sung vowels (aah, ooh) for pads and backing. These sounds have no words: Tonic plays notes, not lyrics.",
           ["Choirs make lush pads: `choir.chord('D minor', beats=8)`.",
            "Keep each voice in its human range: bass E2-E4, tenor C3-C5, alto F3-F5, soprano C4-C6.",
            "Slow chord changes sound most natural."],
           ["chord", "play"]),
    Family("synth_leads", "Synth leads",
           "Electronic solo sounds for hooks and melodies in pop, EDM and game music.",
           ["Short catchy hooks repeat best: write a 1-bar motif in a function and call it 4 times.",
            "Glides: `lead.slide('A4', 'C5', beats=0.5)`.",
            "Square lead = retro game, saw lead = EDM, sine = soft sub melodies."],
           ["play", "slide"]),
    Family("synth_pads", "Synth pads",
           "Slow, wide electronic textures that fill the background.",
           ["Hold chords for 1-2 bars: `pad.chord('Am7', beats=8, octave=3)`.",
            "Keep pads quiet (`volume=0.3-0.5`) and wet (`reverb=0.6`).",
            "Fade them in: `pad.fade(0, 1)`."],
           ["chord"]),
    Family("world", "World & traditional instruments",
           "Instruments from India, East Asia, the Middle East, Africa, Europe and the Americas. Several use the "
           "closest General MIDI sound unless a library with the real instrument is installed (see Sound libraries).",
           ["Indian music: set `sa=`, `raga=`, `taal=` on the Song and write sargam: `sitar.play('S R G M P')`.",
            "Drones (tanpura, bagpipe drones, didgeridoo): long notes under the melody.",
            "Plucked zithers (koto, guzheng, santoor) sound best with fast arpeggios and tremolo.",
            "Use `slide` for the glides (meend) that sitar, sarangi, erhu and duduk are famous for."],
           ["play", "slide", "tremolo", "drone"]),
    Family("percussion", "Pitched & orchestral percussion",
           "Drums that play a note or a single big hit: timpani, taiko, toms, woodblock, steel drums.",
           ["Timpani: rolls with `timpani.tremolo('D2', beats=4)`, hits on the downbeat.",
            "Taiko: big accented hits with space in between.",
            "For drum-kit grooves use `song.drums()` instead (next page)."],
           ["play", "tremolo"]),
    Family("fx", "Sound effects",
           "Nature, city and synth effects: rain, wind, birds, applause, sci-fi sweeps.",
           ["Play one long note: `rain.play('C4', beats=16)`. The pitch changes the effect's speed and colour.",
            "Keep effects low in the mix (`volume=0.2-0.4`)."],
           ["play"]),
]
FAMILY = {f.key: f for f in FAMILIES}

E = Entry
CATALOG_LIST = [
    # ---------------------------------------------------------------- keyboards
    E("acoustic_grand", "keyboards", "A0", "C8", "Concert grand piano: the all-round instrument for any style.",
      "Use two parts, left and right hand.", "keys", ["piano", "grand_piano"]),
    E("bright_piano", "keyboards", "A0", "C8", "A brighter, punchier grand that cuts through a band mix.",
      "Good for pop and rock comping.", "keys"),
    E("electric_grand", "keyboards", "A0", "C8", "Electric grand (CP-70 style), 70s and 80s ballads.", "", "keys"),
    E("honky_tonk", "keyboards", "A0", "C8", "Detuned saloon upright piano.", "Ragtime and Western bar scenes.", "keys"),
    E("electric_piano_1", "keyboards", "E1", "G7", "Rhodes-style tine electric piano: soul, jazz, lo-fi.",
      "Add `chorus=0.3` for the classic wobble.", "keys", ["rhodes", "epiano"]),
    E("electric_piano_2", "keyboards", "E1", "G7", "FM electric piano (DX7), glassy 80s ballads.", "", "keys"),
    E("harpsichord", "keyboards", "F1", "F6", "Baroque plucked keyboard, no dynamics.",
      "Busy counterpoint and ornaments suit it; loud= has little effect.", "keys"),
    E("clavinet", "keyboards", "F1", "E6", "Funky percussive keyboard (Stevie Wonder).",
      "Short 16th-note chords with style='staccato'.", "keys"),
    E("celesta", "keyboards", "C4", "C8", "Keyboard of tiny bells: magic and wonder.", "Keep it high and sparse.", "mallet"),
    E("piano_strings", "keyboards", "A0", "C8", "Piano layered with soft strings, a ready-made ballad bed.", "", "keys"),
    E("bell_piano", "keyboards", "C2", "C8", "Piano with a bell layer, shimmering pop ballads.", "", "keys"),
    # ---------------------------------------------------------------- mallets & bells
    E("glockenspiel", "mallets", "G5", "C8", "Steel bars: bright, piercing sparkle.", "Doubles melodies an octave up.", "mallet"),
    E("music_box", "mallets", "C4", "C7", "Wind-up music box comb.", "Simple lullaby melodies.", "mallet"),
    E("vibraphone", "mallets", "F3", "F6", "Metal bars with a motor vibrato: jazz and lo-fi.",
      "Let notes ring; arpeggiate jazz chords (Am7, Dm9).", "mallet", ["vibes"]),
    E("marimba", "mallets", "C2", "C7", "Wooden bars with resonators, warm and round.",
      "Fast patterns; use tremolo for long notes.", "mallet"),
    E("xylophone", "mallets", "F4", "C8", "Hard wooden bars, dry and bright: cartoons and orchestras.", "", "mallet"),
    E("tubular_bells", "mallets", "C4", "F5", "Orchestral chimes, church-bell tone.",
      "One strike per beat or slower.", "hit", ["bells", "chimes", "bell", "singing_bowl"]),
    E("dulcimer", "mallets", "D3", "E6", "Hammered dulcimer: struck strings (santoor, cimbalom, yangqin).",
      "Fast repeated notes and arpeggios.", "mallet"),
    E("church_bells", "mallets", "C3", "C6", "Large church bells.", "Slow, spaced strikes.", "hit"),
    E("carillon", "mallets", "C3", "C7", "Tower bell keyboard.", "", "hit"),
    E("tinkle_bell", "mallets", "C5", "C8", "Small bright bells, a gamelan-like shimmer.", "", "mallet", ["gamelan"]),
    E("kalimba", "mallets", "C4", "E6", "African thumb piano (mbira).", "Repeating 2-bar patterns.", "mallet",
      ["mbira", "thumb_piano"]),
    E("steel_drums", "mallets", "C4", "E6", "Caribbean steel pan.", "Calypso melodies, tremolo on long notes.",
      "mallet", ["steelpan"]),
    E("windchime", "fx", "C4", "C6", "A wind chime brushed once.", "", "fx"),
    # ---------------------------------------------------------------- organs & reeds
    E("drawbar_organ", "organs", "C2", "C7", "Hammond tone-wheel organ: gospel, soul, rock.",
      "Hold chords; stabs on the off-beat for reggae.", "keys", ["organ"]),
    E("percussive_organ", "organs", "C2", "C7", "Hammond with key-click percussion.", "", "keys"),
    E("rock_organ", "organs", "C2", "C7", "Overdriven rock organ (Deep Purple).", "", "keys"),
    E("church_organ", "organs", "C1", "C8", "Pipe organ: huge, sacred, sustained.", "Slow chords with a low pedal note.", "pad"),
    E("reed_organ", "organs", "C2", "C6", "Reed organ / Indian harmonium.",
      "In riyaz, `harmonium.lehra()` plays the raga's nagma.", "keys", ["harmonium"]),
    E("accordion", "organs", "F2", "A6", "Piano accordion: French musette, folk, polka.", "Oom-pah chords + melody.", "keys"),
    E("italian_accordion", "organs", "F2", "A6", "Bright musette accordion.", "", "keys"),
    E("harmonica", "organs", "C4", "C7", "Blues harp.", "Short bluesy phrases with slides.", "melody"),
    E("bandoneon", "organs", "C2", "C7", "Argentine tango concertina.", "Dramatic staccato chords.", "keys",
      ["accordion_tango"]),
    # ---------------------------------------------------------------- guitars
    E("nylon_guitar", "guitars", "E2", "B5", "Classical / Spanish nylon-string guitar.",
      "Fingerpicking with `pick()`; bossa nova.", "guitar", ["guitar"]),
    E("steel_guitar", "guitars", "E2", "B5", "Acoustic steel-string guitar: folk, pop, country.",
      "Strum patterns like 'D-DU-UDU'.", "guitar", ["acoustic_guitar", "bouzouki"]),
    E("twelve_string", "guitars", "E2", "B5", "Twelve-string acoustic, jangly and wide.", "", "guitar"),
    E("jazz_guitar", "guitars", "E2", "B5", "Hollow-body jazz guitar, warm and round.", "Four-to-the-bar comping.", "guitar"),
    E("clean_guitar", "guitars", "E2", "D6", "Clean electric guitar.", "Arpeggios and funk.", "guitar", ["electric_guitar"]),
    E("funk_guitar", "guitars", "E2", "D6", "Bright funk electric.", "16th-note muted strums 'DUxUDUxU'.", "guitar"),
    E("muted_guitar", "guitars", "E2", "D6", "Palm-muted electric.", "Chugging 8ths for rock/pop.", "guitar"),
    E("overdrive_guitar", "guitars", "E2", "D6", "Crunchy overdriven electric.", "Power chords (E5, A5).", "guitar"),
    E("distortion_guitar", "guitars", "E2", "D6", "Heavy distorted electric: rock and metal.",
      "Power chords and palm-muted riffs.", "guitar"),
    E("guitar_harmonics", "guitars", "E3", "E6", "Bell-like natural harmonics.", "", "melody"),
    E("hawaiian_guitar", "guitars", "E2", "B5", "Lap steel guitar.", "Long slides between notes.", "melody"),
    E("ukulele", "guitars", "C4", "A5", "Four-string Hawaiian ukulele, happy and light.",
      "Fast strums 'DUDUDUDU'.", "guitar", ["uke", "banjo_uke"]),
    E("mandolin", "guitars", "G3", "A6", "Eight-string mandolin: bluegrass and Italian folk.",
      "Tremolo-picked long notes.", "melody"),
    E("banjo", "guitars", "C3", "D6", "Five-string banjo: bluegrass and country.", "Fast picked rolls.", "melody"),
    # ---------------------------------------------------------------- bass
    E("acoustic_bass", "bass", "E1", "G4", "Upright jazz bass.", "Walking bass lines.", "bass", ["upright_bass"]),
    E("fingered_bass", "bass", "E1", "G4", "Electric bass, fingered: the default for pop, rock, soul.", "", "bass", ["bass"]),
    E("picked_bass", "bass", "E1", "G4", "Electric bass with a pick, punchy.", "Rock 8ths.", "bass"),
    E("fretless_bass", "bass", "E1", "G4", "Fretless electric bass, singing and smooth.", "Slides between notes.", "bass"),
    E("slap_bass_1", "bass", "E1", "G4", "Slap and pop funk bass.", "", "bass"),
    E("slap_bass_2", "bass", "E1", "G4", "Brighter slap bass.", "", "bass"),
    E("synth_bass_1", "bass", "C1", "C4", "Analog synth bass.", "EDM and synthwave.", "bass"),
    E("synth_bass_2", "bass", "C1", "C4", "Rounder synth bass.", "", "bass"),
    E("acid_bass", "bass", "C1", "C4", "Squelchy TB-303 style acid bass.", "16th-note patterns.", "bass"),
    # ---------------------------------------------------------------- strings
    E("violin", "strings", "G3", "A7", "Solo violin: the singing voice of the orchestra.",
      "Legato melodies; trills; slides for expression.", "melody"),
    E("viola", "strings", "C3", "E6", "Solo viola, darker than the violin.", "Inner harmony lines.", "melody"),
    E("cello", "strings", "C2", "A5", "Solo cello, warm and human.", "Melodies in its tenor range (C3-A4).", "melody"),
    E("contrabass", "strings", "E1", "G4", "Orchestral double bass.", "Long bass notes, pizzicato in jazz.", "bass",
      ["double_bass"]),
    E("strings", "strings", "C2", "C7", "Full string ensemble: the cinematic pad.", "Chords of 2-4 beats.", "pad",
      ["string_ensemble", "orchestra"]),
    E("slow_strings", "strings", "C2", "C7", "String ensemble with a slow, soft attack.", "Long swells.", "pad"),
    E("tremolo_strings", "strings", "C2", "C7", "Strings bowing rapid tremolo: tension and suspense.", "", "pad"),
    E("pizzicato_strings", "strings", "C2", "C7", "Plucked strings: playful, sneaky.", "Short notes, beats=0.5.", "mallet"),
    E("harp", "strings", "C1", "G7", "Concert harp.", "Sweeping arpeggios (`arpeggio(..., pattern='updown')`).", "mallet", ["irish_harp"]),
    E("synth_strings_1", "strings", "C2", "C7", "80s synth strings.", "", "pad"),
    E("synth_strings_2", "strings", "C2", "C7", "Softer synth strings.", "", "pad"),
    E("orchestra_pad", "strings", "C2", "C7", "Strings and winds blended.", "", "pad"),
    E("full_orchestra", "strings", "C2", "C7", "Tutti orchestra in one sound.", "Big chords for trailers.", "pad"),
    E("orchestra_hit", "strings", "C3", "C6", "The 80s orchestral stab.", "One hit on the downbeat.", "hit"),
    # ---------------------------------------------------------------- brass
    E("trumpet", "brass", "F#3", "D6", "Bright trumpet: fanfares, jazz, mariachi.", "", "melody"),
    E("trumpet_2", "brass", "F#3", "D6", "A second trumpet tone.", "", "melody"),
    E("muted_trumpet", "brass", "F#3", "D6", "Harmon-muted trumpet, cool jazz.", "", "melody"),
    E("trombone", "brass", "E2", "F5", "Trombone: big, can slide.", "Use `slide` for glissandi.", "melody"),
    E("tuba", "brass", "D1", "F4", "Tuba: the brass bass.", "Oom-pah bass lines.", "bass"),
    E("french_horn", "brass", "B1", "F5", "French horn: noble, heroic, warm.", "Film themes.", "melody", ["horn"]),
    E("solo_horn", "brass", "B1", "F5", "Solo French horn tone.", "", "melody"),
    E("brass_section", "brass", "E2", "D6", "Brass section: punchy stabs and swells.", "Short chords.", "keys", ["brass"]),
    E("synth_brass_1", "brass", "C2", "C7", "80s synth brass (Jump).", "", "keys"),
    E("synth_brass_2", "brass", "C2", "C7", "Softer synth brass.", "", "keys"),
    # ---------------------------------------------------------------- woodwinds
    E("piccolo", "woodwinds", "D5", "C8", "Piccolo: the highest woodwind.", "Marches and bird-like flourishes.", "melody"),
    E("flute", "woodwinds", "C4", "C7", "Concert flute: airy and agile.", "Trills, fast runs.", "melody", ["bansuri", "dizi", "suling"]),
    E("recorder", "woodwinds", "C5", "D7", "Recorder, pure and simple.", "", "melody"),
    E("pan_flute", "woodwinds", "C4", "C7", "Pan pipes: Andes, breathy.", "", "melody", ["quena"]),
    E("blown_bottle", "woodwinds", "C4", "C6", "Air across a bottle.", "", "melody"),
    E("shakuhachi", "woodwinds", "D4", "D6", "Japanese bamboo flute, breathy and spiritual.", "Slow phrases, slides.",
      "melody", ["ney"]),
    E("whistle", "woodwinds", "C5", "C7", "Human whistling.", "", "melody"),
    E("ocarina", "woodwinds", "C4", "F6", "Ocarina, round and sweet.", "", "melody"),
    E("tin_whistle", "woodwinds", "D5", "B6", "Irish tin whistle.", "Jigs with grace notes.", "melody",
      ["irish_whistle", "penny_whistle"]),
    E("oboe", "woodwinds", "A#3", "A6", "Oboe: plaintive and pastoral.", "", "melody"),
    E("english_horn", "woodwinds", "E3", "B5", "Cor anglais, darker oboe.", "Melancholy solos.", "melody"),
    E("bassoon", "woodwinds", "A#1", "E5", "Bassoon: the woodwind bass, comic or tender.", "", "melody"),
    E("clarinet", "woodwinds", "D3", "A#6", "Clarinet: warm low, bright high.", "Klezmer and jazz.", "melody"),
    E("soprano_sax", "woodwinds", "G#3", "E6", "Soprano saxophone.", "Smooth jazz.", "melody"),
    E("alto_sax", "woodwinds", "C#3", "G#5", "Alto saxophone: jazz, pop, soul.", "", "melody", ["sax"]),
    E("tenor_sax", "woodwinds", "G#2", "E5", "Tenor saxophone, breathy and big.", "", "melody"),
    E("baritone_sax", "woodwinds", "C#2", "G#4", "Baritone saxophone: honking bass lines.", "", "melody"),
    E("woodwind_choir", "woodwinds", "C3", "C7", "Woodwind ensemble.", "", "pad"),
    # ---------------------------------------------------------------- voices
    E("choir_aahs", "voices", "C3", "C6", "Mixed choir singing 'aah'.", "Lush pads, slow chords.", "pad", ["choir"]),
    E("voice_oohs", "voices", "C3", "C6", "Soft 'ooh' voices.", "", "pad", ["voice"]),
    E("synth_voice", "voices", "C3", "C6", "Synthesized vocal pad.", "", "pad"),
    # ---------------------------------------------------------------- synth leads
    E("square_lead", "synth_leads", "C3", "C7", "Square wave: retro game music.", "", "melody"),
    E("saw_lead", "synth_leads", "C3", "C7", "Sawtooth lead: EDM and synthwave.", "", "melody", ["synth_lead"]),
    E("calliope_lead", "synth_leads", "C3", "C7", "Calliope / fairground pipes.", "", "melody"),
    E("chiff_lead", "synth_leads", "C3", "C7", "Breathy chiff lead.", "", "melody"),
    E("charang_lead", "synth_leads", "C3", "C7", "Distorted guitar-like synth.", "", "melody"),
    E("voice_lead", "synth_leads", "C3", "C7", "Vocal synth lead.", "", "melody"),
    E("fifths_lead", "synth_leads", "C3", "C7", "Lead playing in parallel fifths.", "", "melody"),
    E("bass_lead", "synth_leads", "C2", "C6", "Bass + lead layer.", "", "melody"),
    E("sine_wave", "synth_leads", "C2", "C7", "Pure sine tone.", "Soft melodies, test tones.", "melody"),
    # ---------------------------------------------------------------- synth pads
    E("new_age_pad", "synth_pads", "C2", "C7", "Bell-like new-age pad.", "", "pad"),
    E("warm_pad", "synth_pads", "C2", "C7", "Warm analog pad.", "", "pad", ["pad"]),
    E("polysynth_pad", "synth_pads", "C2", "C7", "Polysynth chords, 80s.", "", "pad"),
    E("choir_pad", "synth_pads", "C2", "C7", "Synth choir pad.", "", "pad"),
    E("bowed_pad", "synth_pads", "C2", "C7", "Bowed glass pad.", "", "pad"),
    E("metallic_pad", "synth_pads", "C2", "C7", "Metallic shimmering pad.", "", "pad"),
    E("halo_pad", "synth_pads", "C2", "C7", "Halo, airy vocal pad.", "", "pad"),
    E("sweep_pad", "synth_pads", "C2", "C7", "Filter-sweep pad.", "", "pad"),
    E("solar_wind", "synth_pads", "C2", "C7", "Evolving ambient pad.", "", "pad"),
    # ---------------------------------------------------------------- world
    E("sitar", "world", "C3", "C6", "Indian sitar with sympathetic strings.",
      "Sargam with `sa=` on the Song; meend with `slide`.", "melody", ["sarod", "veena"]),
    E("tanpura", "world", "C2", "C4", "Indian drone lute (uses a sitar tone unless a tanpura library is installed).",
      "`song.tanpura()` + `.drone()` plays Pa-Sa-Sa-low Sa.", "drone", ["tambura"]),
    E("swarmandal", "world", "C3", "C7", "Indian zither strummed across the raga (harp tone).",
      "`.strum()` in a raga song.", "mallet"),
    E("santoor", "world", "D3", "E6", "Kashmiri hammered dulcimer (dulcimer tone or library).", "Fast tremolos.",
      "mallet", ["santur", "cimbalom", "yangqin", "psaltery"]),
    E("shehnai", "world", "C4", "C6", "Indian double-reed oboe for weddings (shanai tone).", "", "melody",
      ["shanai", "nadaswaram", "suona", "zurna"]),
    E("sarangi", "world", "C3", "C6", "Bowed Indian fiddle, vocal and sliding (fiddle tone or library).",
      "Slides between every note.", "melody"),
    E("erhu", "world", "D4", "D7", "Chinese two-string fiddle (fiddle tone or library).", "", "melody"),
    E("fiddle", "world", "G3", "E7", "Folk fiddle: Irish, country.", "Reels in 8th notes.", "melody", ["jews_harp"]),
    E("koto", "world", "C3", "C6", "Japanese 13-string zither.", "Pentatonic arpeggios.", "mallet",
      ["guzheng", "gayageum"]),
    E("taisho_koto", "world", "C4", "C6", "Taisho koto / bulbul tarang.", "", "melody", ["bulbul_tarang"]),
    E("shamisen", "world", "C3", "C6", "Japanese three-string lute.", "", "melody", ["pipa", "balalaika"]),
    E("bagpipe", "world", "G4", "A5", "Highland bagpipe with drones.", "Melodies in A mixolydian.", "melody",
      ["uilleann_pipes"]),
    E("oud", "world", "D2", "D5", "Arabic fretless lute (nylon guitar tone or library).", "", "melody"),
    E("duduk", "world", "E3", "C5", "Armenian apricot-wood oboe (english horn tone or library).", "", "melody"),
    E("didgeridoo", "world", "C2", "F2", "Australian drone (synth stand-in or library).", "One long low note.", "drone"),
    # ---------------------------------------------------------------- percussion (pitched)
    E("timpani", "percussion", "C2", "C4", "Orchestral kettle drums.", "Rolls with tremolo, hits on beat 1.", "hit"),
    E("taiko", "percussion", "C2", "C4", "Japanese taiko drum.", "Big accented hits.", "hit"),
    E("melodic_tom", "percussion", "C2", "C5", "Tuned tom.", "", "hit"),
    E("synth_drum", "percussion", "C2", "C5", "Electronic tom (Simmons).", "", "hit"),
    E("woodblock", "percussion", "C4", "C6", "Woodblock, a dry click.", "", "hit", ["log_drum"]),
    E("agogo", "percussion", "C4", "C6", "Brazilian agogo bells.", "", "hit"),
    E("reverse_cymbal", "percussion", "C4", "C4", "Reversed cymbal swell into a downbeat.", "End it on beat 1.", "fx"),
    E("concert_bass_drum", "percussion", "C2", "C3", "Orchestral bass drum.", "", "hit"),
    E("castanets_tone", "percussion", "C4", "C5", "Castanets.", "", "hit"),
    # ---------------------------------------------------------------- fx
    E("rain_fx", "fx", "C3", "C6", "Synth rain pad.", "", "fx"),
    E("soundtrack_fx", "fx", "C3", "C6", "Cinematic synth swell.", "", "fx"),
    E("crystal_fx", "fx", "C3", "C6", "Crystal bells.", "", "fx"),
    E("atmosphere_fx", "fx", "C3", "C6", "Atmospheric pad.", "", "fx"),
    E("brightness_fx", "fx", "C3", "C6", "Bright synth shimmer.", "", "fx"),
    E("goblins_fx", "fx", "C3", "C6", "Spooky goblin texture.", "", "fx"),
    E("echoes_fx", "fx", "C3", "C6", "Echoing synth.", "", "fx"),
    E("scifi_fx", "fx", "C3", "C6", "Sci-fi bleeps.", "", "fx"),
    E("fret_noise", "fx", "C4", "C4", "Guitar fret squeak.", "", "fx"),
    E("breath_noise", "fx", "C4", "C4", "Breath sound.", "", "fx"),
    E("seashore", "fx", "C4", "C4", "Ocean waves.", "", "fx"),
    E("bird_tweet", "fx", "C4", "C6", "Birdsong.", "", "fx"),
    E("telephone", "fx", "C4", "C4", "Telephone ring.", "", "fx"),
    E("helicopter", "fx", "C4", "C4", "Helicopter.", "", "fx"),
    E("applause", "fx", "C4", "C4", "Crowd applause.", "", "fx"),
    E("gunshot", "fx", "C4", "C4", "Gunshot.", "", "fx"),
    E("rain", "fx", "C4", "C4", "Real rain.", "Under lo-fi beats.", "fx"),
    E("thunder", "fx", "C4", "C4", "Thunder.", "", "fx"),
    E("wind", "fx", "C4", "C4", "Wind.", "", "fx"),
    E("stream", "fx", "C4", "C4", "Running stream.", "", "fx"),
    E("heartbeat", "fx", "C4", "C4", "Heartbeat.", "", "fx"),
    E("bubbles", "fx", "C4", "C4", "Bubbles.", "", "fx"),
]
CATALOG = {e.name: e for e in CATALOG_LIST}
ALIAS_OF = {a: e.name for e in CATALOG_LIST for a in e.aliases}

# Drum kits and drum names, for docs/instruments/drums.md
KIT_ABOUT = {
    "standard": "General acoustic kit, any style.", "room": "Acoustic kit in a live room: indie, lo-fi.",
    "power": "Big gated rock kit.", "electronic": "Synth drums (Simmons era).",
    "808": "Roland TR-808: hip-hop, trap, R&B.", "dance": "TR-909 style: house, techno.",
    "jazz": "Light jazz kit.", "brush": "Brushes on snare: jazz ballads.",
    "orchestra": "Orchestral percussion (concert bass drum, timpani, cymbals).", "sfx": "Sound-effect kit.",
}
DRUM_GROUPS = [
    ("Kick", ["kick", "kick2", "bass_drum"]),
    ("Snare & claps", ["snare", "snare2", "rim", "sidestick", "clap", "handclap"]),
    ("Hi-hats", ["hihat", "closed_hat", "pedal_hihat", "open_hat"]),
    ("Toms", ["tom_hi", "tom_himid", "tom_lomid", "tom_lo", "tom_floor_hi", "tom_floor_lo"]),
    ("Cymbals", ["crash", "crash2", "ride", "ride_bell", "china", "splash"]),
    ("Latin & hand percussion", ["bongo_hi", "bongo_lo", "conga_hi", "conga_lo", "conga_mute", "timbale_hi",
                                 "timbale_lo", "agogo_hi", "agogo_lo", "cowbell", "claves", "block_hi", "block_lo",
                                 "guiro_short", "guiro_long", "cuica_mute", "cuica_open", "surdo", "surdo_mute"]),
    ("Shakers & small percussion", ["tambourine", "shaker", "maracas", "cabasa", "triangle", "triangle_mute",
                                    "jingle", "bell_tree", "castanets", "vibraslap", "whistle_short", "whistle_long"]),
]


def _midi(n: str) -> int:
    import re
    m = re.match(r"^([A-G])(#|b)?(-?\d)$", n)
    base = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}[m.group(1)]
    return 12 * (int(m.group(3)) + 1) + base + {"#": 1, "b": -1, None: 0}[m.group(2)]


def lookup(name: str) -> Entry | None:
    n = name.lower().split(":")[-1]
    return CATALOG.get(n) or CATALOG.get(ALIAS_OF.get(n, ""))


def range_of(name: str):
    e = lookup(name)
    return (_midi(e.low), _midi(e.high)) if e else None


NAMES = "C C# D D# E F F# G G# A A# B".split()


def _nm(k: int) -> str:
    return f"{NAMES[k % 12]}{k // 12 - 1}"


def example(e: Entry) -> str:
    """A complete, runnable Python script that shows this instrument in its natural range."""
    lo, hi = _midi(e.low), _midi(e.high)
    root = lo + (-lo) % 12                         # first C at or above the lowest note
    while root + 12 <= hi and root + 7 < (lo + hi) // 2 - 3:
        root += 12                                 # move toward the middle of the range
    o = root // 12 - 1
    var = e.name.split("_")[0] if e.name.split("_")[0].isidentifier() else "part"
    if var in ("acoustic", "electric", "synth", "slap", "new", "full", "solo", "church", "music", "tubular",
               "steel", "pan", "blown", "tin", "english", "soprano", "alto", "tenor", "baritone", "french",
               "brass", "choir", "voice", "square", "saw", "sine", "warm", "halo", "sweep", "bowed",
               "metallic", "bright", "honky", "drawbar", "percussive", "rock", "reed", "italian",
               "concert", "reverse", "melodic", "bird", "orchestra", "slow", "tremolo", "pizzicato",
               "muted", "nylon", "twelve", "jazz", "clean", "funk", "overdrive", "distortion", "guitar",
               "hawaiian", "fingered", "picked", "fretless", "acid", "taisho", "solar", "rain", "fret",
               "breath", "castanets", "bell", "piano", "trumpet", "woodwind"):
        var = {"guitars": "guitar", "bass": "bass", "strings": "strings", "brass": "brass", "woodwinds": "wind",
               "voices": "choir", "synth_leads": "lead", "synth_pads": "pad", "keyboards": "keys",
               "mallets": "mallet", "organs": "organ", "world": "part", "percussion": "drum",
               "fx": "sfx"}.get(e.family, "part")

    def fit(k):
        while k > hi and k - 12 >= lo:
            k -= 12
        while k < lo:
            k += 12
        return _nm(k)

    tune = " ".join(fit(root + d) for d in (0, 2, 4, 7, 9, 7, 4, 2))
    head = ['from tonicmusic import *', '', f'song = Song("{e.name.replace("_", " ").title()} demo", tempo=96)']
    make = f'{var} = song.instrument("{e.name}")'
    if e.name == "tanpura":
        head[-1] = 'song = Song("Tanpura demo", sa="C", raga="yaman", taal="teental", tempo=60)'
        body = ['tanpura = song.tanpura(tuning="pa")', '', 'with song.section("drone", cycles=1):',
                '    tanpura.drone()']
    elif e.name == "swarmandal":
        head[-1] = 'song = Song("Swarmandal demo", sa="C", raga="yaman", taal="teental", tempo=80)'
        body = [make, '', 'with song.section("alaap", cycles=2):', f'    {var}.strum()          # glissando on every sam']
    elif e.name in ("sitar", "sarangi", "shehnai", "santoor"):
        head[-1] = f'song = Song("{e.name.title()} demo", sa="C#", raga="yaman", tempo=80)'
        body = [make, f'{var}.play("N, R G M", beats=0.5).play("P", beats=2)      # sargam: Sa is C#',
                f'{var}.slide("G", "M", beats=1).play("G R", beats=0.5).play("S", beats=3)']
    elif e.kind == "keys":
        body = [make, 'for name in ["C major", "A minor", "F major", "G major"]:',
                f'    {var}.chord(name, beats=2, octave={o})',
                f'{var}.play("{tune}", beats=0.5)']
    elif e.kind == "guitar":
        chords = '["C", "G", "A minor", "F"]' if "uk" in e.name else '["G", "C", "D", "G"]'
        body = [make, f'for name in {chords}:', f'    {var}.strum(name, pattern="D-DU-UDU", beats=4)',
                f'{var}.pick("A minor", pattern="p i m a m i p i", beats=4)']
    elif e.kind == "bass":
        body = [make, f'{var}.bassline(["C", "A minor", "F", "G"], pattern="root-fifth", octave={o})',
                f'{var}.bassline(["C", "A minor", "F", "G"], pattern="walking", octave={o})']
    elif e.kind == "mallet":
        body = [make, f'{var}.arpeggio("C major", beats=0.25, octave={o}, times=2)',
                f'{var}.arpeggio("A minor", beats=0.25, octave={o}, times=2, pattern="updown")',
                f'{var}.play("{fit(root + 7)} {fit(root + 4)}", beats=0.5).play("{fit(root)}", beats=2)']
    elif e.kind == "pad":
        body = [make, f'{var}.chord("C major", beats=8, octave={o})',
                f'{var}.chord("A minor", beats=8, octave={o})']
    elif e.kind == "drone":
        body = [make, f'{var}.play("{fit(root)}", beats=8, style="legato")']
    elif e.kind == "hit":
        body = [make, f'{var}.play("{fit(root)}", beats=1, loud="f").rest(1).play("{fit(root + 7)}", beats=2)',
                f'{var}.play("{fit(root)} {fit(root)} {fit(root)}", beats=0.5, style="accent").rest(2.5)']
    elif e.kind == "fx":
        body = [make.replace('")', '", volume=0.5)'), f'{var}.play("{fit(root)}", beats=8)']
    else:   # melody
        body = [make, f'{var}.play("{tune}", beats=0.5)', f'{var}.play("{fit(root)}", beats=2, style="legato")']
    return "\n".join(head + body + ["", "song.render()"]) + "\n"
