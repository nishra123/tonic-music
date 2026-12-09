# A full band arrangement using the instrument helpers: strummed guitar, fingerpicking, walking bass,
# drum grooves and fills, piano with inversions, string pad, flute ornaments.
from tonicmusic import *

song = Song("Sunday Drive", tempo=104, master="warm", humanize=0.3)

guitar  = song.instrument("steel_guitar", volume=0.7, pan=-0.3)
picking = song.instrument("nylon_guitar", "picking", volume=0.65, pan=0.3)
piano   = song.instrument("piano", volume=0.6, pan=0.1)
bass    = song.instrument("fingered_bass", volume=0.85)
strings = song.instrument("strings", volume=0.35, reverb=0.5)
flute   = song.instrument("flute", volume=0.6, pan=0.2, reverb=0.4)
drums   = song.drums(volume=0.85)

progression = ["G", "D", "E minor", "C"]

with song.section("intro"):
    for name in progression:
        picking.pick(name, pattern="p i m a m i m a", beats=4)
    strings.fade(0, 1)
    for name in progression:
        strings.chord(name, beats=4, octave=3)

with song.section("verse", repeat=2):
    for name in progression:
        guitar.strum(name, pattern="D-DU-UDU", beats=4)
    bass.bassline(progression, pattern="root-fifth")
    drums.groove("pop", bars=4, fill="toms")
    flute.rest(4).play("B5 A5 G5", beats=0.5).play("A5", beats=2.5)
    flute.rest(4).grace("A5", "G5", beats=1).play("E5", beats=3)

with song.section("chorus", repeat=2):
    for name in ["C", "G", "D", "E minor"]:
        guitar.strum(name, pattern="D-D-DUDU", beats=4, loud="f")
        piano.chord(name, beats=2, octave=4, inversion=1).chord(name, beats=2, octave=4, inversion=2)
    bass.bassline(["C", "G", "D", "E minor"], pattern="octave")
    drums.groove("rock", bars=3).fill("rock", beats=4)
    strings.chord("C", beats=8, octave=3).chord("D", beats=8, octave=3)
    flute.trill("D6", "E6", beats=2).play("B5 G5", beats=1).play("A5", beats=4).rest(8)

with song.section("outro"):
    picking.pick("G", pattern="p i m a", beats=4, times=2)
    piano.arpeggio("G major", beats=0.5, octave=4, pattern="updown", pedal=True, times=2)
    strings.chord("G", beats=8, octave=3)
    drums.roll("snare", beats=2, start="pp", end="mf").fill("crash", beats=6)
    song.fade(1, 0)

song.render(format="wav+flac+mp3")
