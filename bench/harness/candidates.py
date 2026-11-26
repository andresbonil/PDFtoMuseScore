"""Recognition candidates. Each candidate turns one input file (PDF or image) into
MusicXML file(s) inside a work directory, mirroring what src/convert.sh does.

Engines are run from the built app bundle (build/.../Contents/Resources), except
preprocess.js, which is the bench copy with an extra --dpi option (identical
behaviour at the default 300 dpi).
"""
from __future__ import annotations

import hashlib
import os
import shutil
from pathlib import Path

import common

TIMEOUT_PRE = 240
TIMEOUT_ENGINE = 600


def _file_hash(*paths: Path) -> str:
    h = hashlib.sha256()
    for p in paths:
        h.update(p.read_bytes() if isinstance(p, Path) and p.is_file() else str(p).encode())
    return h.hexdigest()[:12]


class Failure(Exception):
    def __init__(self, kind: str, msg: str):
        super().__init__(msg)
        self.kind = kind  # "timeout" | "error" | "no_output"


def _log(work: Path, name: str, r: common.RunResult) -> None:
    (work / f"{name}.log").write_text(
        f"rc={r.returncode} seconds={r.seconds:.1f}\n--- stdout\n{r.stdout[-20000:]}\n--- stderr\n{r.stderr[-20000:]}")


def _check(work: Path, name: str, r: common.RunResult) -> None:
    _log(work, name, r)
    if r.timed_out:
        raise Failure("timeout", f"{name} timed out after {r.seconds:.0f}s")
    if r.returncode != 0:
        raise Failure("error", f"{name} exited {r.returncode}: {r.stderr.strip()[-300:]}")


def is_pdf(p: Path) -> bool:
    return p.suffix.lower() == ".pdf"


def raw_pages(inp: Path, work: Path, dpi: int = 300) -> list[Path]:
    """Untouched page images: PDF rasterised at `dpi`; images copied (scaled by dpi/300)."""
    d = work / f"pages{dpi}"
    shutil.rmtree(d, ignore_errors=True)
    d.mkdir(parents=True)
    if is_pdf(inp):
        r = common.run(["/usr/bin/osascript", "-l", "JavaScript", str(common.PREPROCESS), "--dpi", str(dpi),
                        "--pages", str(inp), str(d)], TIMEOUT_PRE)
        _check(work, f"rasterise{dpi}", r)
    elif dpi == 300:
        shutil.copy2(inp, d / f"page-001{inp.suffix.lower()}")
    else:
        import cv2
        img = cv2.imread(str(inp))
        f = dpi / 300
        img = cv2.resize(img, None, fx=f, fy=f, interpolation=cv2.INTER_AREA if f < 1 else cv2.INTER_CUBIC)
        cv2.imwrite(str(d / "page-001.png"), img)
    pages = sorted(p for p in d.iterdir() if p.is_file())
    if not pages:
        raise Failure("error", "no pages rasterised")
    return pages


def cleaned_tiff(inp: Path, work: Path, dpi: int = 300) -> Path:
    out = work / f"clean{dpi}.tif"
    src = inp
    if not is_pdf(inp) and dpi != 300:
        src = raw_pages(inp, work, dpi)[0]
    args = ["/usr/bin/osascript", "-l", "JavaScript", str(common.PREPROCESS)]
    if dpi != 300:
        args += ["--dpi", str(dpi)]
    r = common.run(args + [str(src), str(out)], TIMEOUT_PRE)
    _check(work, f"preprocess{dpi}", r)
    if not out.exists() or out.stat().st_size == 0:
        raise Failure("error", "preprocess wrote nothing")
    return out


def split_tiff(tif: Path, work: Path) -> list[Path]:
    from PIL import Image, ImageSequence
    d = work / "cleanpages"
    shutil.rmtree(d, ignore_errors=True)
    d.mkdir()
    out = []
    with Image.open(tif) as im:
        for i, fr in enumerate(ImageSequence.Iterator(im)):
            p = d / f"page-{i + 1:03d}.png"
            import numpy as np
            arr = np.array(fr)  # cleaned PDFs come out as gray+alpha ("La"), PIL can't convert that
            if arr.ndim == 3:
                arr = arr[..., 0] if arr.shape[2] == 2 else np.array(fr.convert("RGB").convert("L"))
            Image.fromarray(arr.astype("uint8"), "L").save(p)
            out.append(p)
    return out


VARIANT = Path(__file__).resolve().parent / "homr_variant.py"


def homr(pages: list[Path], work: Path, variant: str = "") -> list[Path]:
    """The app's homr_run.py from the bundle; `variant` runs it through homr_variant.py."""
    out = work / "homr"
    shutil.rmtree(out, ignore_errors=True)
    env = {"HOMR_COREML_MODEL_CACHE_DIR": str(common.CACHE / "homr-coreml")}
    script = [str(VARIANT), variant, str(common.HOMR_RUN.parent)] if variant else [str(common.HOMR_RUN)]
    r = common.run([str(common.HOMR_PY), "-I", "-B", *script, str(out), "score",
                    *map(str, pages)], TIMEOUT_ENGINE, env=env)
    _check(work, "homr", r)
    xs = [Path(l[4:]) for l in r.stdout.splitlines() if l.startswith("XML:")]
    if not xs:
        raise Failure("no_output", "homr produced no MusicXML")
    return xs


def audiveris(src: Path, work: Path) -> list[Path]:
    out = work / "omr"
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir()
    home = common.ENGINE_HOME
    home.mkdir(parents=True, exist_ok=True)
    env = {"JAVA_TOOL_OPTIONS": f"-Djava.awt.headless=true -Duser.home={home}"}
    r = common.run([str(common.AUDIVERIS), "-batch", "-export", "-output", str(out), "--", str(src)],
                   TIMEOUT_ENGINE, env=env)
    _check(work, "audiveris", r)
    xs = sorted(out.rglob("*.mxl"))
    if not xs:
        raise Failure("no_output", "Audiveris exported no .mxl")
    return xs


def oemer(pages: list[Path], work: Path) -> list[Path]:
    out = work / "oemer"
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir()
    xs = []
    for p in pages:
        r = common.run([str(common.OEMER_PY), "-I", "-m", "oemer.ete", "-o", str(out), str(p)],
                       TIMEOUT_ENGINE, cwd=str(out))
        _check(work, "oemer", r)
        xs += sorted(out.glob(p.stem + "*.musicxml"))
    if not xs:
        raise Failure("no_output", "oemer produced no MusicXML")
    return xs


def homr071(pages: list[Path], work: Path) -> list[Path]:
    """Stock homr 0.7.1 CLI (pip, bench env): no app wrapper, its own staff grouping."""
    xs = []
    env = {"HOMR_COREML_MODEL_CACHE_DIR": str(common.CACHE / "homr071-coreml")}
    for p in pages:
        r = common.run([str(common.HOMR071), "--no-title", str(p)], TIMEOUT_ENGINE, env=env)
        _check(work, "homr071", r)
        x = p.with_suffix(".musicxml")
        if x.exists():
            xs.append(x)
    if not xs:
        raise Failure("no_output", "homr 0.7.1 produced no MusicXML")
    return xs


def copisteria(pages: list[Path], work: Path) -> list[Path]:
    out = work / "copisteria"
    shutil.rmtree(out, ignore_errors=True)
    r = common.run([str(common.COPISTERIA_PY), "-m", "copisteria.pipeline", *map(str, pages), "--out", str(out)],
                   TIMEOUT_ENGINE, cwd=str(work))
    _check(work, "copisteria", r)
    xs = sorted(out.glob("*.musicxml"))
    if not xs:
        raise Failure("no_output", "copisteria produced no MusicXML")
    return xs


# ------------------------------------------------------------ candidates ---
def c_homr_raw(inp, work, dpi=300):
    return homr(raw_pages(inp, work, dpi), work)


def c_homr_clean(inp, work):
    return homr(split_tiff(cleaned_tiff(inp, work), work), work)


def c_audiveris_clean(inp, work, dpi=300):
    return audiveris(cleaned_tiff(inp, work, dpi), work)


def c_audiveris_raw(inp, work):
    return audiveris(inp, work)


def c_oemer_raw(inp, work):
    return oemer(raw_pages(inp, work, 300), work)


CANDIDATES = {
    # name: (function, description, files whose change invalidates the cache)
    "homr_raw": (c_homr_raw, "homr on untouched pages, PDF at 300 dpi (app default)", []),
    "homr_clean": (c_homr_clean, "homr on preprocess.js-cleaned pages (TIFF frames saved as 8-bit gray PNG)", []),
    "audiveris_clean": (c_audiveris_clean, "Audiveris on preprocess.js cleaned TIFF (app fallback)", []),
    "audiveris_raw": (c_audiveris_raw, "Audiveris on the raw input file", []),
    "homr_raw_200": (lambda i, w: c_homr_raw(i, w, 200), "homr, PDF rasterised at 200 dpi / image x0.67", []),
    "homr_raw_400": (lambda i, w: c_homr_raw(i, w, 400), "homr, PDF rasterised at 400 dpi / image x1.33", []),
    "audiveris_clean_400": (lambda i, w: c_audiveris_clean(i, w, 400),
                            "Audiveris on cleaned TIFF at 400 dpi / image x1.33", []),
    "homr071_raw": (lambda i, w: homr071(raw_pages(i, w, 300), w),
                    "stock homr 0.7.1 CLI (bench env) on untouched pages, 300 dpi", []),
    "copisteria_raw": (lambda i, w: copisteria(raw_pages(i, w, 300), w),
                       "copisteria (copista-28m, CPU PyTorch, bench env) on untouched pages, 300 dpi", []),
    "oemer_raw": (c_oemer_raw, "oemer 0.1.8 (bench env, Python 3.11) on untouched pages", []),
    "homr_wrap_nogroup": (lambda i, w: homr(raw_pages(i, w, 300), w, "nogroup"),
                          "app homr_run.py with the spacing regrouping disabled (homr's own grouping)", []),
    "homr_wrap_nofix": (lambda i, w: homr(raw_pages(i, w, 300), w, "nofix"),
                        "app homr_run.py with the old regrouping (no grand-staff merge after regrouping)", []),
}


def _bundled_homr() -> str:
    """Version and model files of the homr engine in the app bundle."""
    site = common.HOMR_PY.parent.parent / "lib" / "python3.12" / "site-packages"
    names = sorted(p.name for p in site.glob("homr-*.dist-info")) + sorted(p.name for p in site.glob("homr/**/*.onnx"))
    return ",".join(names)


def candidate_key(name: str) -> str:
    """Changes when the engine or pipeline code a candidate depends on changes."""
    # The candidate's description acts as its version string: edit it when you change
    # how a candidate is run, and that candidate's cache is invalidated.
    deps = [common.PREPROCESS, CANDIDATES[name][1]]
    if name.startswith("homr"):
        deps += [common.HOMR_RUN, common.HOMR_PY.resolve(), _bundled_homr()]
    if name.startswith("homr_wrap"):
        deps += [VARIANT]
    if name.startswith("audiveris"):
        deps += [common.AUDIVERIS]
    if name.startswith("oemer"):
        deps += [common.OEMER_PY.parent.parent / "pyvenv.cfg"]
    if name.startswith("homr071"):
        deps += [common.HOMR071.parent.parent / "pyvenv.cfg"]
    if name.startswith("copisteria"):
        deps += [common.COPISTERIA_PY.parent.parent / "pyvenv.cfg"]
    return name + ":" + _file_hash(*deps)


def available(name: str) -> tuple[bool, str]:
    if name.startswith("homr") and not common.HOMR_PY.exists():
        return False, f"missing {common.HOMR_PY}"
    if name.startswith("audiveris") and not common.AUDIVERIS.exists():
        return False, f"missing {common.AUDIVERIS}"
    if name.startswith("oemer") and not common.OEMER_PY.exists():
        return False, f"missing {common.OEMER_PY}"
    if name.startswith("homr071") and not common.HOMR071.exists():
        return False, f"missing {common.HOMR071}"
    if name.startswith("copisteria") and not (common.BENCH / "envs" / "copisteria" / "lib" / "python3.12" / "models"
                                              / "small" / "v7_obj-recall-30m_best.pt").exists():
        return False, "copisteria env or model weights missing"
    return True, ""


os.environ.setdefault("PYTHONDONTWRITEBYTECODE", "1")
