# Lofi Rain as a Python script (same music as lofi_rain.ton)
from tonicmusic import *

song = Song("Lofi Rain", tempo=78, swing=0.55, swing_on=16, humanize=0.45, master="lofi")

keys = song.instrument("rhodes", "keys", volume=0.72, pan=-0.15, reverb=0.35, chorus=0.35)
bass = song.instrument("fingered_bass", "bass", volume=0.85, reverb=0.05)
pad  = song.instrument("warm_pad", "pad", volume=0.30, reverb=0.7)
rain = song.instrument("rain", volume=0.25, reverb=0.3)
lead = song.instrument("vibraphone", "lead", volume=0.6, pan=0.25, reverb=0.45)
beat = song.drums("room", "beat", volume=0.8, reverb=0.12)


def chords(loud="mp"):
    for name in ["Fmaj7", "Em7", "Dm9"]:
        keys.chord(name, beats=4, octave=3, loud=loud)
    keys.chord("G7sus4", beats=2, octave=3, loud=loud).chord("G7", beats=2, octave=3, loud=loud)


def bassline():
    for low, high in [("F2", "A2"), ("E2", "G2"), ("D2", "F2")]:
        bass.play(low, 1.5, loud="mf").play(low, 0.5).rest(1).play(high)
    bass.play("G2", 1.5).play("G2", 0.5).play("B2 D3")


def pad_chords():
    for notes in ["F3 C4", "E3 B3", "D3 A3", "G3 D4"]:
        pad.play(chord(notes), beats=4)


def groove(fill="----x-------x-o-"):
    beat.beat(kick="x-----x---x----- x-----x-x------- x-----x---x----- x-----x-x-----x-".replace(" ", ""),
              snare=("----x-------x---" * 3) + fill,
              hat=("x-o-x-o-x-o-x-o-" * 3) + "x-o-x-o-x-xox-o-")


with song.section("intro"):
    chords()
    rain.play("C4", beats=16)
    keys.fade(0.3, 1.0)

with song.section("loop"):
    chords(); bassline(); pad_chords(); groove()
    rain.play("C4", beats=16)

with song.section("melody"):
    chords(); bassline(); pad_chords(); groove(fill="----x-------xxxx")
    lead.rest(0.5).play("A4 C5 E5", 0.5).play("D5 C5").play("B4", 3).play("G4")
    lead.play("A4 C5 D5 F5", 0.5).play("E5 D5").play("D5", 2).rest(2)

with song.section("outro"):
    keys.chord("Fmaj7", beats=4, octave=3, loud="p").chord("Fmaj7", beats=4, octave=3, loud="p")
    song.fade(1, 0)

song.arrange("intro", "loop", "melody", "loop", "melody", "outro")
song.render()
