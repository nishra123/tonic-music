# 7. Indian classical music

Tonic understands Hindustani music: the tonic Sa, ragas, taals, sargam, tabla bols, and the accompaniment of a
riyaz (practice) app - tanpura, tabla theka, harmonium lehra, swarmandal - all as code you can edit.

## Sa, raga, taal, laya

```python
from tonicmusic import *

song = Song("Yaman", sa="C#", raga="yaman", taal="teental", tempo="madhya")
sitar = song.instrument("sitar")
sitar.play("N, R G M", beats=1).play("D N S^", beats=1).play("N D P", beats=1)

song.render()
```

| Song option | meaning |
|---|---|
| `sa="C#"` | the tonic (Sa). Any note: `"A"`, `"G#3"`. Fine tune in cents: `sa="C# +12"` |
| `raga="yaman"` | the raga: its swaras drive the lehra and swarmandal |
| `taal="teental"` | the rhythm cycle: one beat = one matra, sections round to whole avarts |
| `tempo="madhya"` | laya name or BPM |

**Laya names**: `ati_vilambit` 30, `vilambit` 45, `madhya_vilambit` 65, `madhya` 90, `madhya_drut` 120,
`drut` 160, `ati_drut` 260 BPM.

**Ragas (20)**: yaman, bhupali, hamsadhwani, bilawal, durga, bihag, khamaj, desh, kafi, bageshri, malkauns,
bhairav, ahir_bhairav, bhairavi, todi, marwa, puriya_dhanashri, darbari, kirwani, charukeshi.

**Taals (14)**: teental 16, tilwada 16, jhoomra 14, deepchandi 14, ada_chautaal 14, dhamar 14, ektaal 12,
chautaal 12, jhaptaal 10, sooltaal 10, keherwa 8, rupak 7, teevra 7, dadra 6.

List them with their aaroh/avroh and thekas: `tonic ragas`, `tonic taals`.

## Sargam

| write | swara |
|---|---|
| `S` | Sa |
| `r` / `R` | komal Re / shuddh Re |
| `g` / `G` | komal Ga / shuddh Ga |
| `m` / `M` | shuddh Ma / tivra Ma |
| `P` | Pa |
| `d` / `D` | komal Dha / shuddh Dha |
| `n` / `N` | komal Ni / shuddh Ni |
| `S^` / `N,` | upper octave (taar saptak) / lower octave (mandra saptak) |

Sargam works everywhere a note does: `play`, `slide` (meend), `trill`, chords.

```python
from tonicmusic import *

song = Song("Bhupali", sa="D", raga="bhupali", tempo=70)
bansuri = song.instrument("bansuri", reverb=0.5)

bansuri.play("S R G", beats=1).slide("G", "P", beats=2).play("D S^", beats=1).play("D P G R", beats=0.5)
bansuri.play("S", beats=4, style="legato")

song.render()
```

## Tabla

`song.tabla()` is a tabla synthesized in code: dayan tuned exactly to Sa, bayan below it. It plays bols:
`na ta tin tun ti te ra ri ki kit ka kat ke di ge ga ghe tu` and composites `dha` (na + ge), `dhin` / `dhi` / `din` (tin + ge), `dhe`.

```python
from tonicmusic import *

song = Song("Bols", sa="C#", taal="teental", tempo=90)
tabla = song.tabla()

tabla.play("dha dhin dhin dha  dha dhin dhin dha  dha tin tin ta  ta dhin dhin dha")

song.render()
```

With a taal on the Song, the tabla plays the theka by itself:

| call | plays |
|---|---|
| `tabla.theka()` | the theka for the whole section; sam and vibhags accented |
| `tabla.theka(cycles=4)` | 4 avarts |
| `tabla.theka(cycles=2, speed="dugun")` | double speed; `thah`, `dugun`, `tigun`, `chaugun` |
| `tabla.tihai()` | one avart ending in a tihai whose last dha lands on the next sam |

## Tanpura, harmonium, swarmandal

| call | plays |
|---|---|
| `song.tanpura(tuning="pa")` then `.drone()` | Pa-Sa-Sa-low Sa cycle; tuning `pa`, `ma`, `ni`, `komal_ni`; `pluck=1.1` seconds per string |
| `harmonium.lehra()` | a repeating nagma from the raga's aaroh/avroh, fitted to the taal |
| `swarmandal.strum()` | a glissando over the raga's swaras on every sam |

A generated part fills its section; a section's length is set by `cycles=` or by the longest written part.

## A complete riyaz track

```python
from tonicmusic import *

song = Song("Riyaz", sa="C#", raga="yaman", taal="teental", tempo="madhya", humanize=0.25, master="warm")

tanpura    = song.tanpura(tuning="pa")
harmonium  = song.instrument("harmonium", volume=0.55, pan=0.2, reverb=0.35)
swarmandal = song.instrument("swarmandal", volume=0.45, pan=0.35, reverb=0.6)
tabla      = song.tabla()

with song.section("vilambit", tempo="vilambit", cycles=2):
    tanpura.drone()
    swarmandal.strum()
    tabla.theka()

with song.section("madhya", tempo="madhya", accelerate=(3, 120)):   # +3 BPM every avart, up to 120
    tanpura.drone()
    harmonium.lehra()
    tabla.theka(cycles=7).tihai()

song.render()
```

`accelerate=(3, 120)` adds 3 BPM every avart until 120 - the gradual speed-up of a live performance.

The same from the command line, in one line (it also writes the `.ton` file it played so you can edit it):

```powershell
tonic riyaz --raga bhupali --taal jhaptaal --sa A --cents 8 --tempo 80 --accelerate 4 --max 160 --tihai --minutes 5
```

## Other Indian instruments

`sitar`, `sarod`, `veena`, `santoor`, `sarangi`, `shehnai`, `bansuri`, `harmonium`, `tanpura`, `swarmandal`,
`tabla`. Several use the closest General MIDI sound; install a world library for the real ones
([Sound libraries](08-sound-libraries.md)). See [world instruments](instruments/world.md).

Next: [Sound libraries](08-sound-libraries.md).
