# A 30-second rock track: distorted rhythm guitar, overdriven lead, bass and drums.
#
#   intro   2 bars  the riff alone, then a tom fill brings the band in
#   verse   8 bars  riff + bass + rock beat (a fill every 4th bar)
#   chorus  4 bars  big chords, lead guitar melody, crash-heavy beat
#   ending  2 bars  one last hit, held, with a snare roll
from tonicmusic import *

song = Song("Highway Riff", tempo=132, master="loud")

rhythm = song.instrument("distortion_guitar", "rhythm", volume=0.65, pan=-0.35)
lead   = song.instrument("overdrive_guitar", "lead", volume=0.6, pan=0.35, reverb=0.3)
bass   = song.instrument("picked_bass", volume=0.85)
drums  = song.drums("power")


def riff():
    """Two bars of E-minor power-chord riff: chugging eighths, then a turnaround."""
    for _ in range(4):
        rhythm.chord("E5", beats=0.5, octave=2)
    rhythm.chord("G5", beats=0.5, octave=2).chord("E5", beats=0.5, octave=2).chord("A5", beats=1, octave=2)
    for _ in range(4):
        rhythm.chord("E5", beats=0.5, octave=2)
    rhythm.chord("D5", beats=1, octave=3).chord("C5", beats=0.5, octave=3).chord("B5", beats=0.5, octave=2)


def bass_riff():
    """The bass doubles the riff's roots."""
    bass.play("E2 E2 E2 E2 G2 E2", beats=0.5).play("A2", beats=1)
    bass.play("E2 E2 E2 E2", beats=0.5).play("D2", beats=1).play("C2 B1", beats=0.5)


with song.section("intro"):
    riff()
    drums.rest(6).fill("toms", beats=2)                 # silent, then a tom fill into the verse

with song.section("verse", repeat=2):
    riff()
    riff()
    bass_riff()
    bass_riff()
    drums.groove("rock", bars=3).fill("rock", beats=4)

with song.section("chorus"):
    for c, octave in [("C5", 3), ("D5", 3), ("E5", 2), ("E5", 2)]:   # one chord per bar, chugging eighths
        for _ in range(8):
            rhythm.chord(c, beats=0.5, octave=octave)
    bass.bassline(["C", "D", "E", "E"], pattern="eighths", octave=2)
    lead.play("G4 A4 B4", beats=0.5).play("E5", beats=2.5)
    lead.play("D5 B4", beats=0.5).play("A4", beats=3)
    lead.play("A4 B4 D5", beats=0.5).slide("D5", "E5", beats=1).play("D5 B4", beats=0.5).play("A4", beats=0.5)
    lead.play("B4 G4", beats=1).play("E4", beats=2)
    drums.groove("punk", bars=3).fill("snare", beats=4)

with song.section("ending"):
    rhythm.chord("E5", beats=8, octave=2, loud="ff")
    lead.play("E5", beats=8, loud="f")
    bass.play("E2", beats=8)
    drums.fill("crash", beats=4).roll("snare", beats=4, start="p", end="ff")

song.render()
