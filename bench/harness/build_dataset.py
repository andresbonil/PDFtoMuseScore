"""Builds the benchmark dataset under bench/dataset/ (deterministic; reruns are no-ops
unless --force).

For each piece: excerpt from the music21 corpus -> MuseScore re-export (this is the
ground truth, so it matches exactly what MuseScore engraves) -> one-page PDF (clean
input) + 300 dpi PNG render -> synthetic phone-photo JPGs (fixed seeds).

Source files are copied verbatim into bench/data/music21-corpus/ for provenance.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common  # noqa: E402
from degrade import degrade  # noqa: E402

LIC_M21 = ("music21 bundled corpus (music21 is BSD-3; corpus/license.txt: encodings distributed "
           "with the encoders' permission, some restricted to non-commercial use). Composition is "
           "public domain.")

PIECES = [
    dict(id="oneill_tune", corpus="oneills1850/0001-0050.abc", number=3, measures=None,
         kind="solo single staff (fiddle tune, treble clef)",
         title="O'Neill's Music of Ireland (1903/1850 coll.) No.3 'The Little Heathy Hill'", heavy=True,
         licence=LIC_M21 + " Traditional tune; O'Neill collection 1903."),
    dict(id="mozart_k545", corpus="mozart/k545", measures=(1, 8),
         kind="piano grand staff", title="Mozart K.545 mvt 1, mm.1-8", heavy=False,
         licence=LIC_M21 + " Mozart (d.1791)."),
    dict(id="clara_trio", corpus="schumann_clara/opus17", measures=(9, 15),
         kind="ensemble: violin + cello over piano (4 staves)",
         title="Clara Schumann Piano Trio Op.17, mm.9-15", heavy=True,
         licence=LIC_M21 + " Clara Schumann (d.1896)."),
    dict(id="lindenbaum", corpus="schubert/Lindenbaum.xml", measures=(3, 10),
         kind="voice + piano, triplet tuplets", title="Schubert Der Lindenbaum, mm.3-10", heavy=False,
         licence=LIC_M21 + " Schubert (d.1828)."),
    dict(id="maple_leaf", corpus="joplin/maple_leaf_rag.mxl", measures=(47, 56),
         kind="piano, key change (4->5 flats at m.51) + many accidentals",
         title="Joplin Maple Leaf Rag, mm.47-56", heavy=True,
         licence=LIC_M21 + " Joplin (d.1917, pub. 1899)."),
    dict(id="schoenberg19", corpus="schoenberg/opus19/movement2.mxl", measures=None,
         kind="piano, atonal: dense accidentals", title="Schoenberg Op.19 No.2 (complete)",
         heavy=False, licence=LIC_M21 + " Schoenberg Op.19 (1911): public domain in the US; "
         "author d.1951 so public domain in 70-years-pma countries since 2022."),
]

SEEDS = {"scan": 1000, "scanheavy": 2000}


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()[:16]


def build_piece(pc: dict, force: bool) -> list[dict]:
    from music21 import corpus, metadata, stream

    d = common.DATASET / "pieces" / pc["id"]
    d.mkdir(parents=True, exist_ok=True)
    gt = d / "gt.musicxml"
    if force or not gt.exists():
        src_path = corpus.getWork(pc["corpus"])
        src_path = Path(src_path[0] if isinstance(src_path, list) else src_path)
        prov = common.BENCH / "data" / "music21-corpus"
        prov.mkdir(parents=True, exist_ok=True)
        if src_path.is_file():
            shutil.copy2(src_path, prov / src_path.name)
        s = corpus.parse(pc["corpus"], number=pc.get("number"))
        if isinstance(s, stream.Opus):
            s = s.scores[0]
        if pc["measures"]:
            s = s.measures(*pc["measures"])
        # drop the source's page/system breaks so MuseScore lays the excerpt out afresh
        from music21 import layout
        for el in list(s.recurse().getElementsByClass((layout.PageLayout, layout.SystemLayout))):
            el.activeSite.remove(el)
        s.metadata = metadata.Metadata()
        s.metadata.title = pc["title"]
        s.metadata.composer = ""
        excerpt = d / "excerpt_music21.musicxml"
        s.write("musicxml", fp=str(excerpt))
        r = common.mscore(["-o", str(gt), str(excerpt)])
        if r.returncode != 0 or not gt.exists():
            raise RuntimeError(f"mscore GT export failed for {pc['id']}: {r.stderr[-400:]}")
        for f in d.glob("render*.png"):
            f.unlink()
        r = common.mscore(["-r", "300", "-o", str(d / "render.png"), str(gt)])
        r2 = common.mscore(["-o", str(d / "clean.pdf"), str(gt)])
        if r.returncode != 0 or r2.returncode != 0:
            raise RuntimeError(f"render failed for {pc['id']}")
    pages = sorted(d.glob("render-*.png"))
    if len(pages) != 1:
        raise RuntimeError(f"{pc['id']}: renders to {len(pages)} pages, expected 1 (shorten the excerpt)")
    items = [dict(id=f"{pc['id']}__clean", piece=pc["id"], variant="clean", input="clean.pdf",
                  degraded=False, degradation=None)]
    variants = [("scan", 1.0)] + ([("scanheavy", 1.4)] if pc["heavy"] else [])
    for name, strength in variants:
        out = d / f"{name}.jpg"
        seed = SEEDS[name] + PIECES.index(pc)
        params_file = d / f"{name}.json"
        if force or not out.exists() or not params_file.exists():
            params = degrade(str(pages[0]), str(out), seed, strength)
            params["strength"] = strength
            params_file.write_text(json.dumps(params, indent=1))
        params = json.loads(params_file.read_text())
        items.append(dict(id=f"{pc['id']}__{name}", piece=pc["id"], variant=name, input=f"{name}.jpg",
                          degraded=True, degradation=params))
    for it in items:
        it.update(kind=pc["kind"], title=pc["title"], source=f"music21 corpus: {pc['corpus']}"
                  + (f" #{pc['number']}" if pc.get("number") else "")
                  + (f" mm.{pc['measures'][0]}-{pc['measures'][1]}" if pc["measures"] else " (complete)"),
                  licence=pc["licence"], gt="gt.musicxml", real_scan=False,
                  input_sha=sha(d / it["input"]), gt_sha=sha(gt))
    return items


SMP = "liebharc/sheet-music-photos (github.com/liebharc/sheet-music-photos)"
SMP_PAGES = [  # pages with a human-verified page.musicxml; downloaded into bench/data/sheet-music-photos/
    ("own-mister-gallagher-and-mister-shean-p1", "Mister Gallagher and Mister Shean (1922) p.1"),
    ("own-taint-so-honey-taint-so-p1", "'Taint So, Honey, 'Taint So (1928) p.1"),
    ("own-taint-so-honey-taint-so-p3", "'Taint So, Honey, 'Taint So (1928) p.3"),
]


def real_photo_items() -> list[dict]:
    items = []
    for sid, title in SMP_PAGES:
        src = common.BENCH / "data" / "sheet-music-photos" / sid
        if not (src / "page.musicxml").exists() or not (src / "01.jpg").exists():
            print("missing download", src, file=sys.stderr)
            continue
        meta = json.loads((src / "meta.json").read_text())
        d = common.DATASET / "pieces" / ("smp_" + sid.replace("own-", ""))
        d.mkdir(parents=True, exist_ok=True)
        for a, b in (("page.musicxml", "gt.musicxml"), ("01.jpg", "photo.jpg")):
            if not (d / b).exists():
                shutil.copy2(src / a, d / b)
        items.append(dict(id=d.name + "__photo", piece=d.name, variant="realphoto", input="photo.jpg",
                          degraded=True, degradation=None, kind="REAL phone photo, voice + piano (3 staves)",
                          title=title, source=f"{SMP} scans/{sid}: photos/01.jpg + verified page.musicxml",
                          licence=f"photo and transcription CC0-1.0 per repo metadata ({meta['source'].get('license')}); "
                                  f"printed edition {meta['source'].get('published')}; repo code MIT",
                          gt="gt.musicxml", real_scan=True, input_sha=sha(d / "photo.jpg"),
                          gt_sha=sha(d / "gt.musicxml")))
    return items


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args(argv)
    items = []
    for pc in PIECES:
        items += build_piece(pc, a.force)
        print("built", pc["id"], file=sys.stderr)
    items += real_photo_items()
    # Real phone scan from the project, no ground truth: runtime / failure smoke test only.
    real = common.PROJECT / "build" / "homr-test" / "raw" / "p1.jpg"
    if real.exists():
        d = common.DATASET / "pieces" / "realscan_p1"
        d.mkdir(parents=True, exist_ok=True)
        if not (d / "p1.jpg").exists():
            shutil.copy2(real, d / "p1.jpg")
        items.append(dict(id="realscan_p1__photo", piece="realscan_p1", variant="realphoto", input="p1.jpg",
                          degraded=True, degradation=None, kind="real phone photo (2 staves, no ground truth)",
                          title="project test photo build/homr-test/raw/p1.jpg", source="project file",
                          licence="project-owned test image", gt=None, real_scan=True,
                          input_sha=sha(d / "p1.jpg"), gt_sha=None))
    (common.DATASET / "manifest.json").write_text(json.dumps(items, indent=1))
    print(f"{len(items)} items -> {common.DATASET / 'manifest.json'}")


if __name__ == "__main__":
    main()
