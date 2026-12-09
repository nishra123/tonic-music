"""Tonic - write music as code.

    from tonicmusic import *

    song = Song("First Song", tempo=96)
    piano = song.instrument("piano")
    piano.chord("C major", beats=4)
    song.render()

The public API is what `from tonicmusic import *` gives: Song, chord, MusicError, about, find_instruments
and GROOVES. Everything else (the .ton engine in tonicmusic.engine) may change between versions.
"""
__version__ = "0.6.1"

from .api import GROOVES, MusicError, Song, about, chord, find_instruments  # noqa: E402

__all__ = ["Song", "chord", "MusicError", "about", "find_instruments", "GROOVES"]
