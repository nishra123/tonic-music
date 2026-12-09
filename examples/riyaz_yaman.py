# Riyaz in Raga Yaman, Teental, as a Python script (same music as riyaz_yaman.ton)
from tonicmusic import *

song = Song("Yaman Riyaz", sa="C#", raga="yaman", taal="teental", tempo="madhya",
            humanize=0.25, master="warm")

tanpura    = song.tanpura(tuning="pa", pluck=1.1)
harmonium  = song.instrument("harmonium", volume=0.55, pan=0.2, reverb=0.35)
swarmandal = song.instrument("swarmandal", volume=0.45, pan=0.35, reverb=0.6)
tabla      = song.tabla()
sitar      = song.instrument("sitar", volume=0.8, pan=-0.1, reverb=0.35)

# slow, free opening: one avart at vilambit laya
with song.section("alaap", tempo="vilambit", cycles=1):
    tanpura.drone()
    swarmandal.strum()
    soft = "p"
    sitar.play("N,", beats=2, loud=soft)
    sitar.slide("R", "G", beats=2, loud=soft)
    sitar.play("G M", beats=1, loud=soft).play("G R S", beats=2, loud=soft).rest(4)
    sitar.play("N, D,", beats=1, loud=soft).play("N, R G", beats=2, loud=soft)
    sitar.play("M G R S", beats=1, loud=soft).play("S", beats=4, loud=soft)

# the composition, getting faster every avart
with song.section("sthayi", tempo="madhya", accelerate=(3, 120)):
    tanpura.drone()
    harmonium.lehra()
    swarmandal.strum()
    tabla.theka(cycles=3).tihai()
    for _ in range(4):
        sitar.play("N, R G M", loud="mf").play("D N", beats=1).play("S^", beats=2)
        sitar.play("N D", beats=1).play("P", beats=2).play("M G R S")

# fast finish: tabla in double speed, sitar taans in eighth notes
with song.section("drut", tempo=140):
    tanpura.drone()
    harmonium.lehra()
    tabla.theka(cycles=3, speed="dugun").tihai()
    taan = "G M D N S^ N D P M G R S N, R"
    for _ in range(8):
        sitar.play(taan, beats=0.5, loud="f").play("G", beats=1, loud="f")

song.render()
