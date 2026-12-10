# Publishing Tonic as a Python library

What it takes to go from this folder to `pip install tonic-music` for anyone. Steps are in order; each says what
to change and why. Items marked **done** are in place and tested.

## Where things stand (2026-12-09)

- Package `tonicmusic` in `src/` (src layout), distribution name `tonic-music` 0.6.0, command `tonic`. **done**
- `python -m build` makes a 96 KB wheel (no sounds inside) and an sdist; `twine check` passes. The wheel installs
  into a clean virtualenv and renders a song there. **done**
- Sounds and tools live in per-user folders; `tonic setup` downloads them (pinned, SHA-256 checked) and
  `tonic doctor` checks everything. **done**
- Tests: `python -m pytest` (383 examples compile; manifest, user folders, download checksums). **done**
- Docs: `docs/` (guides + generated instrument pages + API reference via `tools/make_docs.py`). **done**
- External programs: FluidSynth, ffmpeg (both required), sfizz_render (only for `.sfz` libraries).

- Licence: Apache-2.0 (`LICENSE`, `NOTICE`). **done**

- Repository: https://github.com/nishra123/tonic-music (public), with authors / urls metadata. **done**
- CI (`.github/workflows/ci.yml`): Windows, macOS, Linux x Python 3.10-3.14, real FluidSynth + ffmpeg, `tonic setup`,
  `tonic doctor`, all tests including a real render; plus lint, generated-docs check, strict docs build, package
  build. All green. **done**
- Docs site: https://nishra123.github.io/tonic-music/ (mkdocs-material, deployed by `docs.yml`). **done**
- Release workflow (`release.yml`): a `v*` tag builds, publishes to TestPyPI, then to PyPI after the owner approves
  the `pypi` environment. Trusted publishing: no tokens. **done**
- **Released: tonic-music 0.6.0 on PyPI (https://pypi.org/project/tonic-music/) and TestPyPI, 2026-12-09.**
  Verified: `pip install tonic-music` in a clean virtualenv, `tonic doctor`, example renders.
- **Released: tonic-music 0.6.1, 2026-12-11** (`tonicmusic.ai` for the playground AI, a bass fix for ambient /
  cinematic songs). Verified: installed from TestPyPI and PyPI in clean virtualenvs, `tonic doctor`.

### Next releases

Bump `__version__` in `src/tonicmusic/__init__.py`, commit, then `git tag vX.Y.Z && git push origin vX.Y.Z`
and approve the `pypi` deployment. A version on PyPI can never be replaced: fix forward with a new number.

### To publish 0.6.0 (owner's part, on the PyPI websites)

1. Create accounts on https://test.pypi.org and https://pypi.org (separate accounts; turn on 2FA).
2. On each site: Account settings -> Publishing -> "Add a new pending publisher" -> GitHub, with
   PyPI project name `tonic-music`, owner `nishra123`, repository `tonic-music`, workflow `release.yml`,
   environment `testpypi` (on TestPyPI) or `pypi` (on PyPI).
3. Push the tag: `git tag v0.6.0 && git push origin v0.6.0`. TestPyPI gets it at once; check it with
   `pip install -i https://test.pypi.org/simple/ --extra-index-url https://pypi.org/simple/ tonic-music` in a fresh
   virtualenv, then approve the waiting `pypi` deployment in the GitHub Actions run.

Note: Material for MkDocs reaches end of life on 2027-05-05; its successor (Zensical) reads the same `mkdocs.yml`.

## 1. Pick the name - **done**

- Distribution: `tonic-music` (`tonic` is taken on PyPI). Register it early (step 10) so nobody takes it.
- Import name: `tonicmusic` (`from tonicmusic import *`), so it cannot clash with the other `tonic` package.
  The command stays `tonic`. Every example, doc and test now uses `tonicmusic`.

## 2. Package layout - **done**

```text
tonic/                      (repository root)
  pyproject.toml  README.md  PACKAGING.md
  src/tonicmusic/
    __init__.py             __version__, and the public API: Song, chord, MusicError, about, find_instruments, GROOVES
    __main__.py             python -m tonicmusic  (same as the tonic command)
    cli.py                  the tonic command's entry point
    engine.py               the .ton language, rendering, mastering, CLI
    api.py                  the Python API
    catalog.py  riyaz.py  tabla_synth.py
    paths.py                user data / cache folders, tool lookup, open a file on any OS
    assets.py               tonic setup, tonic doctor
    data/sounds.json        the pinned sound manifest (shipped in the wheel)
  tests/  docs/  examples/  tools/
```

Relative imports throughout; the old `sys.path` / `sys.modules["tonic"]` tricks are gone. The version is read from
`tonicmusic/__init__.py`. The pre-0.6 top-level modules were removed from the repository root.

## 3. User folders - **done**

| what | where | override |
|---|---|---|
| sounds | `<data>/soundfonts/<library>/` | `TONIC_HOME` |
| sfizz (Windows) | `<data>/tools/sfizz/` | `TONIC_SFIZZ` |
| synthesized tabla | `<cache>/tabla/` | `TONIC_CACHE` |
| FluidSynth | PATH, then `<data>/tools/fluidsynth/` | `TONIC_FLUIDSYNTH` |

`<data>` is the OS user data folder (Windows `%LOCALAPPDATA%\tonic`, macOS `~/Library/Application Support/tonic`,
Linux `~/.local/share/tonic`), from `platformdirs`. Still read so older setups keep working: a source checkout's
own `soundfonts/` and `tools/`, and `~/.local/share/soundfonts/`. A library found in an earlier folder wins;
empty folders are skipped. `song.render(open=True)` uses `open` on macOS and `xdg-open` on Linux.

## 4. Sounds: `tonic setup` - **done**

```powershell
tonic setup                 # GeneralUser GS, 32 MB (always)
tonic setup --orchestra     # + VSCO 2 CE, 502 MB (+ sfizz 8 MB on Windows)
tonic setup --musescore     # + MuseScore General, 216 MB
tonic setup --all           # everything, about 760 MB
tonic setup --list          # the packs, sizes and licences
tonic setup --from D:\old\soundfonts    # copy matching files instead of downloading (offline installs)
```

- `data/sounds.json` pins each pack to an exact upstream version: GeneralUser GS at a fixed commit of its author's
  GitHub repository, MuseScore General 0.2 from the MuseScore mirror, VSCO 2 CE at a fixed commit of its SFZ
  branch (319 files), sfizz 1.2.3's release zip. Every file has a size and SHA-256. A download that does not match
  is deleted and the command stops with "checksum mismatch"; nothing half-written is left (files arrive as
  `.part` and are renamed only after the check). A second run keeps good files.
- Each pack's licence file is installed next to its sounds.
- Checked here: the files already on this machine match the manifest (`tonic doctor --verify`; the 319 VSCO files
  were also matched to the pinned commit's git hashes). A real `tonic setup` of GeneralUser + sfizz into an empty
  folder downloaded, verified and rendered a song (identical MIDI to before the move).
- Licences: GeneralUser GS (License v2.0) allows use in software and redistribution, but asks that sites do not link
  straight to **its author's website** downloads: either link to the website or provide your own copy. `tonic setup`
  uses the author's GitHub repository at a fixed commit. Before a public release, consider hosting a copy as a
  GitHub release asset of Tonic's own repository and pointing the manifest there (same checksum). MuseScore
  General is MIT, VSCO 2 CE is CC0, sfizz is BSD-2-Clause.
- To re-pin a pack: download the new files, compute sizes and SHA-256, update `sounds.json`, run the tests.

## 5. External programs: `tonic doctor` - **done**

`tonic doctor` shows Python, mido, FluidSynth, ffmpeg and sfizz (with paths and versions), the data and cache
folders, every library found, and every pack (installed where, or the `tonic setup` option that installs it). For
anything missing it prints the install command for the user's system:

| | Windows | macOS | Linux |
|---|---|---|---|
| ffmpeg | `winget install --id Gyan.FFmpeg` | `brew install ffmpeg` | `sudo apt install ffmpeg` |
| FluidSynth | win64 zip from github.com/FluidSynth/fluidsynth/releases, `bin` on PATH | `brew install fluid-synth` | `sudo apt install fluidsynth` |
| sfizz | `tonic setup --orchestra` | build from sfz.tools/sfizz | package manager or build |

`tonic doctor --verify` also checksums every installed sound file. Exit code 1 when something required is missing.

Later, optional: `tonic setup --tools` with static ffmpeg / FluidSynth builds for Windows (respect their LGPL/GPL
terms and link to the source), or the `pyfluidsynth` binding instead of the FluidSynth program.

## 6. macOS and Linux - partly done

Done: program names (`fluidsynth` / `fluidsynth.exe`), `open=True` on every OS, user folders per OS, install hints
per OS. Not yet run on macOS or Linux: step 7's CI will show what is left (paths with spaces, non-ASCII titles in
metadata, sfizz on those systems).

## 7. Tests and CI

- `python -m pytest` already runs `tests/test_examples.py` (383 examples) and `tests/test_packaging.py`. Add unit
  tests: note and duration parsing, chords and inversions, guitar voicings, groove lengths, sargam, errors.
- One render test that produces audio (a 4-bar song) and checks with `ffprobe`: the sample rate, bit depth and
  formats asked for, and loudness near -14 LUFS.
- GitHub Actions: Windows, macOS, Ubuntu x Python 3.10-3.13; install FluidSynth and ffmpeg in the job, run
  `tonic setup`, cache the data folder. Add `ruff` for linting.

## 8. Docs site

- `mkdocs` + `mkdocs-material` over `docs/` (it is already Markdown), with the generated `docs/reference.md` for the
  API. Run `python tools/make_docs.py` in CI and fail if the generated pages differ.
- Publish with GitHub Pages and link the site from `pyproject.toml` (`[project.urls]`).

## 9. Metadata, licence, versioning

- Licence: **Apache-2.0, done**. `LICENSE` holds the official text, `NOTICE` credits the third-party sounds and
  programs, and `pyproject.toml` has `license = "Apache-2.0"` and `license-files` (both files ship in the wheel).
  Keep `NOTICE` up to date when a pack is added to `sounds.json`.
- `pyproject.toml` already has readme, licence, keywords, classifiers and the dependencies (`mido`, `platformdirs`).
  Still to add: `authors` and `[project.urls]` (repository, docs, issues).
- Semantic versioning: `0.x` while the API may still change, `1.0` when it is frozen. Keep `CHANGELOG.md`.
- Treat the public API as `__all__` only. Everything else (the .ton engine internals) can change.

## 10. Build and publish

```powershell
python -m pip install build twine
python -m build                     # makes dist/*.whl and dist/*.tar.gz
python -m twine check dist/*
python -m twine upload --repository testpypi dist/*     # try it first
pip install -i https://test.pypi.org/simple/ --extra-index-url https://pypi.org/simple/ tonic-music
tonic doctor                        # in a fresh virtualenv; then tonic setup and run an example
python -m twine upload dist/*       # the real release
```

Better than tokens on a laptop: PyPI **trusted publishing** from a GitHub Actions workflow that runs on a version
tag (`v0.6.0`): build, test, publish.

## 11. After the first release

- A gallery with the rendered MP3s on the docs site, so people hear what the code makes.
- A Jupyter helper (`song.play()` showing an audio player in a notebook).
- Extension points: let users add instruments to the catalog and grooves to `GROOVES` from their own code.

## Suggested order of what is left

A GitHub repository (and `authors` / `[project.urls]`); then 7 (CI on three systems, which will finish 6); then 8;
then TestPyPI, fix what a clean install reveals, and publish 0.6.0 to PyPI.
