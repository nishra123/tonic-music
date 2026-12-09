from tonicmusic import *

song = Song("First Song", tempo=96, master="warm")

piano = song.instrument("piano", volume=0.75)
bass = song.instrument("fingered_bass", volume=0.8, octave=-1)
drums = song.drums()

progression = ["C major", "A minor", "F major", "G major"]

with song.section("intro"):
    for name in progression:
        piano.arpeggio(name, beats=0.5, times=2)

with song.section("verse", repeat=2):
    for name in progression:
        piano.chord(name, beats=4, loud="mp")
        root = chord(name, octave=3)[0]
        bass.play([root, root, root, root])
    drums.beat(kick="x-------x-x-----", snare="----x-------x---", hihat="x-x-x-x-x-x-x-x-", repeat=4)

with song.section("outro"):
    piano.chord("C major", beats=8, style="legato")
    song.fade(1, 0)

song.render()
