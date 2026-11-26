"""Shared paths and helpers for the OMR benchmark."""
from __future__ import annotations

import os
import signal
import subprocess
import time
from dataclasses import dataclass
from pathlib import Path

BENCH = Path(__file__).resolve().parent.parent
PROJECT = BENCH.parent
RES = PROJECT / "build" / "Sheet Music to MuseScore.app" / "Contents" / "Resources"
MSCORE = Path("/Applications/MuseScore 4.app/Contents/MacOS/mscore")
HOMR_PY = RES / "homr" / "python" / "bin" / "python3"
HOMR_RUN = RES / "homr_run.py"
AUDIVERIS = RES / "engines" / "arm64" / "Audiveris.app" / "Contents" / "MacOS" / "Audiveris"
# Copy of src/preprocess.js with an added --dpi option (see bench/pipeline/README note in summary)
PREPROCESS = BENCH / "pipeline" / "preprocess.js"
OEMER_PY = BENCH / "envs" / "oemer" / "bin" / "python"
HOMR071 = BENCH / "envs" / "homr071" / "bin" / "homr"
COPISTERIA_PY = BENCH / "envs" / "copisteria" / "bin" / "python"

DATASET = BENCH / "dataset"
CACHE = BENCH / "cache"
RESULTS = BENCH / "results"

# Keep engine side-files inside bench/
ENGINE_HOME = CACHE / "engine-home"


@dataclass
class RunResult:
    returncode: int | None  # None = timed out
    seconds: float
    stdout: str
    stderr: str

    @property
    def timed_out(self) -> bool:
        return self.returncode is None


def run(cmd: list[str], timeout: float, env: dict | None = None, cwd: str | None = None) -> RunResult:
    """Run a command in its own process group; kill the whole group on timeout."""
    full_env = dict(os.environ)
    if env:
        full_env.update(env)
    t0 = time.monotonic()
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, stdin=subprocess.DEVNULL,
                         env=full_env, cwd=cwd, start_new_session=True, text=True, errors="replace")
    try:
        out, err = p.communicate(timeout=timeout)
        rc: int | None = p.returncode
    except subprocess.TimeoutExpired:
        try:
            os.killpg(p.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        out, err = p.communicate()
        rc = None
    return RunResult(rc, time.monotonic() - t0, out or "", err or "")


def mscore(args: list[str], timeout: float = 120) -> RunResult:
    # (Qt's "offscreen" platform is not bundled on macOS, so only the timeout protects us.)
    return run([str(MSCORE), *args], timeout)
