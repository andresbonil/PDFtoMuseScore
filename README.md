# Sheet Music to MuseScore

A macOS app that turns PDFs or photos of printed sheet music into scores you can
edit in [MuseScore](https://musescore.org). Drop a PDF on the app; it saves a
`.mscz` file (or MusicXML if MuseScore is not installed) next to the original.

**Download:** get the `.dmg` from the [Releases](../../releases) page. Install
and first-run instructions are in `READ ME FIRST.txt` inside the disk image
(the app is not notarized, so macOS asks you to allow it once under
System Settings > Privacy & Security).

## How it works

`src/convert.sh` runs one of two bundled open-source recognition engines and
converts the result with MuseScore's command line:

- **[homr](https://github.com/liebharc/homr) 0.7.1**, a neural engine, on Apple
  Silicon Macs. `src/homr_run.py` wraps it to group staves into systems by page
  layout (keeping piano grand staves together) and to join pages into one score.
- **[Audiveris](https://github.com/Audiveris/audiveris) 5.11.0** on Intel Macs,
  or when homr finds no music. Pages are cleaned first by `src/preprocess.js`.

`src/main.applescript` is the drag-and-drop app shell.

## Building

Requires an Apple Silicon Mac. `build.sh` downloads Audiveris itself; the homr
engine must be prepared once under `build/tools/` with
[uv](https://docs.astral.sh/uv/):

```sh
mkdir -p build/tools/uv-dl/uv-aarch64-apple-darwin
cp "$(command -v uv)" build/tools/uv-dl/uv-aarch64-apple-darwin/uv
UV_PYTHON_INSTALL_DIR=build/tools/python uv python install 3.12
uv venv --python build/tools/python/cpython-3.12.*-macos-aarch64-none/bin/python3 build/tools/homr-env
uv pip install --python build/tools/homr-env/bin/python "homr[cpu]==0.7.1"
build/tools/homr-env/bin/homr --init --no-title   # downloads the models
./build.sh                                        # -> dist/Sheet Music to MuseScore.dmg
```

## Accuracy benchmark

`bench/` holds a regression benchmark that compares recognition setups against
ground-truth MusicXML (note-level F1, OMR-NED, structural checks). Run
`bench/run.sh` (`--test` for unit tests, `--fail-on-regression` to compare
with `bench/results/baseline/`). The dataset pages are not in the repository;
`bench/harness/build_dataset.py` regenerates them from the music21 corpus, and
`bench/dataset/manifest.json` lists every source and its licence. Current
results are in `bench/results/`, and `research/accuracy-report.md` covers
options for improving accuracy further.

## License

GNU Affero General Public License v3.0; see `LICENSE`. The bundled engines,
homr and Audiveris, are also AGPL-3.0; their source code is at the links above.
