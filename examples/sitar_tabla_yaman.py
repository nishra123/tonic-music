# Raga Yaman for sitar and tabla - about 30 seconds
#
#   alaap  slow and free: sitar with meend (slides) over the tanpura drone, no tabla
#   gat    the composition in teental: tabla theka, then a sitar taan while the tabla plays a tihai
#
# Notes are sargam: S R G M P D N (M is tivra Ma in Yaman), N, = lower octave, S^ = upper octave.
from tonicmusic import *

song = Song("Yaman for Sitar and Tabla", sa="C#", raga="yaman", taal="teental",
            humanize=0.2, master="warm")

tanpura = song.tanpura(tuning="pa", volume=0.5)                 # the drone: Pa Sa Sa low-Sa
sitar   = song.instrument("sitar", volume=0.85, pan=-0.15, reverb=0.4)
tabla   = song.tabla()                                           # synthesized, dayan tuned to Sa (C#)

# ---- alaap: one slow cycle of 16 beats, no rhythm section
with song.section("alaap", tempo=80, cycles=1):
    tanpura.drone()
    sitar.play("N,", beats=2, loud="mp").slide("R", "G", beats=2, loud="mp")      # 4
    sitar.play("M D", beats=1, loud="mp").play("N", beats=2, loud="mp")           # 8
    sitar.slide("S^", "N", beats=2, loud="mp").play("D P", beats=1, loud="mp")    # 12
    sitar.play("M G R", beats=1, loud="p").play("S", beats=1, loud="p")           # 16

# ---- gat: two cycles of teental at a lively tempo
with song.section("gat", tempo=128, cycles=2):
    tanpura.drone()
    tabla.theka(cycles=1).tihai()          # cycle 1: theka; cycle 2: tihai landing on sam

    # cycle 1: the composition, one phrase per vibhag (4 beats each)
    sitar.play("N, R G M", beats=1, loud="mf")
    sitar.play("D N", beats=1).play("S^", beats=2)
    sitar.play("N D P M", beats=1)
    sitar.play("G R", beats=1).play("S", beats=2)

    # cycle 2: a fast taan in half beats, then rest on upper Sa while the tihai finishes
    sitar.play("N, R G M D N S^ N D P M G R S N, R", beats=0.5, loud="f")
    sitar.play("G M D N S^ N D P", beats=0.5, loud="f")
    sitar.play("S^", beats=4, loud="mf")

song.render()
