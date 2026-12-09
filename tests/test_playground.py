"""The playground's Python side: starter songs, the prompt reader and web.build."""
import pytest

from tonicmusic import web
from tonicmusic.compose import MOODS, STYLES, make
from tonicmusic.prompt import read


def _have_generaluser():
    import glob
    import os
    from tonicmusic import paths
    return any(glob.glob(os.path.join(d, "generaluser", "*.sf2")) + glob.glob(os.path.join(d, "GeneralUser*.sf2"))
               for d in paths.soundfont_dirs())


needs_sounds = pytest.mark.skipif(not _have_generaluser(), reason="GeneralUser GS not installed (tonic setup)")


@needs_sounds
@pytest.mark.parametrize("style", STYLES)
@pytest.mark.parametrize("mood", MOODS)
def test_every_starter_song_builds(style, mood):
    r = web.build(make(style=style, mood=mood, seconds=30))
    assert r["ok"], (r.get("line"), r.get("error"))
    assert 25 <= r["seconds"] <= 48
    assert "natural range" not in r["log"]


@pytest.mark.parametrize("words, expect", [
    ("sad lo-fi with piano and rain, 30 seconds", dict(style="lofi", mood="sad", seconds=30, ambience="rain")),
    ("energetic rock, 140 bpm", dict(style="rock", mood="energetic", tempo=140)),
    ("calm raga yaman on bansuri, 1 minute", dict(style="indian", raga="yaman", seconds=60, lead="bansuri")),
    ("dark cinematic trailer with choir and horns", dict(style="cinematic", mood="dark")),
    ("happy folk song in G major", dict(style="folk", key="G major")),
    ("meditation with ocean waves, no drums", dict(style="ambient", drums=False, ambience="seashore")),
    ("song called Morning Coffee", dict(title="Morning Coffee")),
])
def test_prompt_reader(words, expect):
    c = read(words)
    for k, v in expect.items():
        assert getattr(c, k) == v, (k, getattr(c, k))
    assert c.notes


def test_unknown_words_still_make_a_song():
    c = read("asdf qwerty")
    assert c.style in STYLES and c.mood in MOODS and c.notes


@needs_sounds
def test_build_reports_the_line_of_a_mistake():
    r = web.build('from tonicmusic import *\nsong = Song("x")\np = song.instrument("piano")\np.play("H4")\n')
    assert not r["ok"] and r["line"] == 4
    r = web.build('from tonicmusic import *\nsong = Song("x"\n')
    assert not r["ok"] and r["line"] in (2, 3)


# ---- the playground AI's plumbing (no model needed)
from tonicmusic import ai  # noqa: E402


def test_extract_code_takes_the_fenced_song():
    reply = "Here you go:\n```python\nfrom tonicmusic import *\nsong = Song('x')\n```\nEnjoy!"
    code = ai.extract_code(reply)
    assert code.startswith("from tonicmusic import *") and code.rstrip().endswith("song.render()")
    assert "Enjoy" not in code


def test_extract_code_without_fence_or_import():
    code = ai.extract_code("song = Song('x')\n")
    assert code.startswith("from tonicmusic import *")


def test_messages_and_retry_shape():
    m = ai.messages("make it slower", "from tonicmusic import *\n")
    assert [x["role"] for x in m] == ["system", "user"] and "make it slower" in m[1]["content"]
    r = ai.retry("reply", 4, "'H4' is not a note")
    assert [x["role"] for x in r] == ["assistant", "user"] and "line 4" in r[1]["content"]


@needs_sounds
def test_check_reply_judges_requests():
    start = make(style="pop", mood="happy", seconds=20)
    slower = start.replace("tempo=112", "tempo=80")
    good = ai.check_reply(f"```python\n{slower}```", "tempo == 80", start)
    assert good["ok"] and good["done"]
    same = ai.check_reply(f"```python\n{start}```", "tempo == 80", start)
    assert same["ok"] and not same["done"]
    bad = ai.check_reply("```python\n" + start.replace('"C5', '"H5', 1) + "```")
    assert not bad["ok"] and bad["line"] and bad["retry"]
