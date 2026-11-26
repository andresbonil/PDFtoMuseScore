"""OMR regression benchmark runner.

  bench/run.sh [--candidates a,b] [--items substr] [--jobs N] [--save-baseline]
               [--threshold 0.03] [--fail-on-regression] [--rerun]

Engine outputs are cached per (item, candidate) under bench/cache/runs/, keyed by the
input file hash and a hash of the code each candidate depends on; scores are cached
by output hash + metric code hash. Writes bench/results/results.csv and summary.md.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import shutil
import statistics as st
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import candidates as C  # noqa: E402
import common  # noqa: E402

HERE = Path(__file__).resolve().parent
PY = sys.executable
RUNS = common.CACHE / "runs"
EVAL_TIMEOUT = 600

COLS = ["item", "piece", "variant", "degraded", "real_scan", "has_gt", "candidate", "status", "fail_reason",
        "seconds", "n_outputs", "full_f1", "pitch_f1", "rhythm_f1", "full_precision", "full_recall",
        "ser", "omr_ned", "omr_ned_notes", "gt_notes", "pred_notes", "staves_gt", "staves_pred",
        "staves_matched", "parts_gt", "parts_pred", "measures_gt", "measures_pred",
        "bad_measures_pred", "bad_measures_gt", "metric_error"]


def h(*parts) -> str:
    x = hashlib.sha256()
    for p in parts:
        x.update(p.read_bytes() if isinstance(p, Path) else str(p).encode())
    return x.hexdigest()[:16]


METRIC_HASH = h(HERE / "metric.py", HERE / "eval_one.py")


# ------------------------------------------------------------ engine run ---
def run_engine(item: dict, cand: str, rerun: bool) -> dict:
    d = common.DATASET / "pieces" / item["piece"]
    inp = d / item["input"]
    key = h(C.candidate_key(cand), item["input_sha"])
    work = RUNS / item["id"] / cand
    meta_f = work / "run.json"
    if not rerun and meta_f.exists():
        meta = json.loads(meta_f.read_text())
        if meta.get("key") == key:
            meta["cached"] = True
            return meta
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)
    fn = C.CANDIDATES[cand][0]
    t0 = time.monotonic()
    meta = {"key": key, "item": item["id"], "candidate": cand, "outputs": []}
    try:
        outs = fn(inp, work)
        meta.update(status="ok", outputs=[str(p.relative_to(work)) for p in outs])
    except C.Failure as e:
        meta.update(status=e.kind, fail_reason=str(e)[:300])
    except Exception as e:  # harness bug or unexpected engine behaviour -> recorded, not fatal
        meta.update(status="error", fail_reason=f"{type(e).__name__}: {e}"[:300])
    meta["seconds"] = round(time.monotonic() - t0, 2)
    meta_f.write_text(json.dumps(meta, indent=1))
    meta["cached"] = False
    print(f"  ran {item['id']:28s} {cand:20s} {meta['status']:9s} {meta['seconds']:7.1f}s", flush=True)
    return meta


def score(item: dict, meta: dict) -> dict:
    if meta["status"] != "ok" or not item.get("gt"):
        return {}
    work = RUNS / item["id"] / meta["candidate"]
    outs = [work / o for o in meta["outputs"]]
    gt = common.DATASET / "pieces" / item["piece"] / item["gt"]
    key = h(METRIC_HASH, gt, *outs)
    f = work / "score.json"
    if f.exists():
        cached = json.loads(f.read_text())
        if cached.get("_key") == key:
            return cached
    r = common.run([PY, "-I", str(HERE / "eval_one.py"), str(gt), *map(str, outs)], EVAL_TIMEOUT)
    if r.timed_out:
        res = {"metric_error": "evaluation timed out"}
    else:
        try:
            res = json.loads(r.stdout.strip().splitlines()[-1])
        except Exception:
            res = {"metric_error": f"evaluator crashed: {r.stderr[-300:]}"}
    res["_key"] = key
    f.write_text(json.dumps(res, indent=1))
    return res


# --------------------------------------------------------- sanity checks ---
def sanity(manifest: list[dict]) -> list[dict]:
    """GT vs itself, and GT vs GT round-tripped through MuseScore (musicxml->mscz->musicxml)."""
    rows = []
    for piece in sorted({i["piece"] for i in manifest if i.get("gt")}):
        d = common.DATASET / "pieces" / piece
        gt = d / "gt.musicxml"
        sd = common.CACHE / "sanity" / piece
        sd.mkdir(parents=True, exist_ok=True)
        rt = sd / "roundtrip.musicxml"
        stamp = sd / "gt.sha"
        if not rt.exists() or not stamp.exists() or stamp.read_text() != h(gt):
            r1 = common.mscore(["-o", str(sd / "rt.mscz"), str(gt)])
            r2 = common.mscore(["-o", str(rt), str(sd / "rt.mscz")])
            if r1.returncode != 0 or r2.returncode != 0:
                rows.append({"piece": piece, "error": "MuseScore round trip failed"})
                continue
            stamp.write_text(h(gt))
        row = {"piece": piece}
        for name, other in (("self", gt), ("roundtrip", rt)):
            r = common.run([PY, "-I", str(HERE / "eval_one.py"), str(gt), str(other)], EVAL_TIMEOUT)
            res = json.loads(r.stdout.strip().splitlines()[-1])
            for k in ("full_f1", "pitch_f1", "rhythm_f1", "ser", "omr_ned", "omr_ned_notes"):
                row[f"{name}_{k}"] = res.get(k)
        rows.append(row)
    return rows


# ------------------------------------------------------------- reporting ---
def fmean(xs):
    xs = [x for x in xs if x is not None and not (isinstance(x, float) and math.isnan(x))]
    return st.mean(xs) if xs else float("nan")


def fsd(xs):
    xs = [x for x in xs if x is not None]
    return st.stdev(xs) if len(xs) > 1 else 0.0


def build_rows(manifest, metas) -> list[dict]:
    rows = []
    for item in manifest:
        for cand, meta in metas.get(item["id"], {}).items():
            sc = meta.get("_score", {})
            row = {k: "" for k in COLS}
            row.update(item=item["id"], piece=item["piece"], variant=item["variant"],
                       degraded=int(item["degraded"]), real_scan=int(item["real_scan"]), has_gt=int(bool(item.get("gt"))), candidate=cand,
                       status=meta["status"], fail_reason=meta.get("fail_reason", ""),
                       seconds=meta["seconds"], n_outputs=len(meta.get("outputs", [])))
            for k in COLS:
                if k in sc and sc[k] is not None:
                    row[k] = round(sc[k], 4) if isinstance(sc[k], float) else sc[k]
            if meta["status"] == "ok" and sc.get("metric_error"):
                row["status"] = "unparseable"
            rows.append(row)
    return rows


def add_app_auto(rows: list[dict]) -> list[dict]:
    """Derived candidate = what the app does: homr_raw, and Audiveris(clean) if homr fails."""
    by = {(r["item"], r["candidate"]): r for r in rows}
    out = []
    for item in sorted({r["item"] for r in rows}):
        a, b = by.get((item, "homr_raw")), by.get((item, "audiveris_clean"))
        if not a:
            continue
        if a["status"] == "ok" or not b:
            r = dict(a)
        else:
            r = dict(b)
            r["seconds"] = round(float(a["seconds"]) + float(b["seconds"]), 2)
            r["fail_reason"] = "homr failed -> Audiveris fallback; " + r.get("fail_reason", "")
        r["candidate"] = "app_auto"
        out.append(r)
    return rows + out


def val(r, k, fail):
    """Metric value with hard failures counted as `fail` (0 for F1, 1 for error rates)."""
    if r["status"] != "ok":
        return fail
    v = r.get(k, "")
    return float(v) if v != "" else None


def subset_stats(rs: list[dict]) -> dict:
    ok = [r for r in rs if r["status"] == "ok"]
    s = {"n": len(rs), "fail": len(rs) - len(ok)}
    for k in ("full_f1", "pitch_f1", "rhythm_f1"):
        s[k] = fmean([val(r, k, 0.0) for r in rs])
        s[k + "_sd"] = fsd([val(r, k, 0.0) for r in rs])
    for k in ("ser", "omr_ned", "omr_ned_notes"):
        s[k] = fmean([min(val(r, k, 1.0), 1.0) if val(r, k, 1.0) is not None else None for r in rs])
    bad = sum(int(r["bad_measures_pred"]) for r in ok if r["bad_measures_pred"] != "")
    tot = sum(int(r["measures_pred"]) * max(int(r["staves_pred"]), 1) for r in ok if r["measures_pred"] != "")
    s["bad_measures"] = bad
    s["bad_measure_pct"] = 100 * bad / tot if tot else float("nan")
    s["staves_ok"] = sum(1 for r in ok if r["staves_pred"] == r["staves_gt"])
    s["parts_ok"] = sum(1 for r in ok if r["parts_pred"] == r["parts_gt"])
    s["one_file"] = sum(1 for r in ok if int(r["n_outputs"]) == 1)
    secs = [float(r["seconds"]) for r in rs]
    s["sec_median"] = st.median(secs) if secs else float("nan")
    return s


def paired(rows, a, b, subset) -> str:
    da = {r["item"]: val(r, "full_f1", 0.0) for r in rows if r["candidate"] == a and subset(r)}
    db = {r["item"]: val(r, "full_f1", 0.0) for r in rows if r["candidate"] == b and subset(r)}
    common_items = sorted(set(da) & set(db))
    diffs = [da[i] - db[i] for i in common_items if da[i] is not None and db[i] is not None]
    if not diffs:
        return "n/a"
    wins = sum(d > 0.005 for d in diffs)
    losses = sum(d < -0.005 for d in diffs)
    n = wins + losses
    # two-sided exact sign test
    p = min(1.0, 2 * sum(math.comb(n, k) for k in range(0, min(wins, losses) + 1)) / 2 ** n) if n else 1.0
    return (f"mean diff {st.mean(diffs):+.3f} (sd {fsd(diffs):.3f}, n={len(diffs)}); "
            f"wins/losses {wins}/{losses}; sign-test p={p:.2f}")


def fmt(x, nd=3):
    return "-" if x is None or (isinstance(x, float) and math.isnan(x)) else f"{x:.{nd}f}"


def compare_baseline(rows, baseline_csv: Path, thr: float, item_thr: float) -> tuple[list[str], int]:
    if not baseline_csv.exists():
        return ["No baseline saved yet (run with --save-baseline)."], 0
    with open(baseline_csv) as f:
        base = list(csv.DictReader(f))
    lines, nreg = [], 0
    bidx = {(r["item"], r["candidate"]): r for r in base}
    for cand in sorted({r["candidate"] for r in rows}):
        for name, sub in SUBSETS[:3]:
            now = [r for r in rows if r["candidate"] == cand and sub(r) and str(r["has_gt"]) == "1"]
            items = [r["item"] for r in now if (r["item"], cand) in bidx]
            if not items:
                continue
            m_now = fmean([val(r, "full_f1", 0.0) for r in now if r["item"] in items])
            m_base = fmean([val(bidx[(i, cand)], "full_f1", 0.0) for i in items])
            flag = ""
            if m_now < m_base - thr:
                flag, nreg = "**REGRESSION**", nreg + 1
            elif m_now > m_base + thr:
                flag = "improved"
            lines.append(f"| {cand} | {name} | {len(items)} | {m_base:.3f} | {m_now:.3f} | {m_now - m_base:+.3f} | {flag} |")
    item_lines = []
    for r in rows:
        b = bidx.get((r["item"], r["candidate"]))
        if not b or str(r["has_gt"]) == "0":
            continue
        vn, vb = val(r, "full_f1", 0.0), val(b, "full_f1", 0.0)
        if vn is not None and vb is not None and vn < vb - item_thr:
            item_lines.append(f"- {r['candidate']} on {r['item']}: {vb:.3f} -> {vn:.3f}")
        if b["status"] == "ok" and r["status"] != "ok":
            item_lines.append(f"- {r['candidate']} on {r['item']}: now fails ({r['status']})")
    out = [f"Baseline: `{baseline_csv}`; candidate-mean threshold {thr}, "
           f"per-item threshold {item_thr} (combined F1, failures = 0).", "",
           "| candidate | subset | items | baseline | now | diff | flag |", "|---|---|---|---|---|---|---|"] + lines
    out += ["", "Per-item drops:" if item_lines else "No per-item drops beyond threshold."] + item_lines
    return out, nreg


SUBSETS = [
    ("clean", lambda r: str(r["degraded"]) == "0"),
    ("synthetic phone photo", lambda r: str(r["degraded"]) == "1" and str(r["real_scan"]) == "0"),
    ("real phone photo", lambda r: str(r["real_scan"]) == "1"),
    ("all scan-like (synthetic + real)", lambda r: str(r["degraded"]) == "1"),
    ("all", lambda r: True),
]


def write_summary(manifest, rows, sanity_rows, base_lines, notes, suffix=""):
    cands = [c for c in list(C.CANDIDATES) + ["app_auto"] if any(r["candidate"] == c for r in rows)]
    scored = [r for r in rows if str(r["has_gt"]) == "1"]
    subsets = SUBSETS
    L = ["# OMR benchmark summary", "",
         f"Generated {time.strftime('%Y-%m-%d %H:%M')} by `bench/run.sh`. Raw rows: `results/results.csv`.", ""]
    L += ["## Dataset", "", "| item | kind | variant | source |", "|---|---|---|---|"]
    for it in manifest:
        L.append(f"| {it['id']} | {it['kind']} | {it['variant']} | {it['source']} |")
    L += ["", "Licences and degradation parameters: `dataset/manifest.json`.", ""]
    L += ["## Metric sanity checks", "",
          "| piece | GT vs GT: F1 / SER / OMR-NED | GT vs MuseScore round trip: F1 / pitch / rhythm / SER / OMR-NED |",
          "|---|---|---|"]
    for s in sanity_rows:
        if "error" in s:
            L.append(f"| {s['piece']} | {s['error']} | |")
            continue
        L.append(f"| {s['piece']} | {fmt(s['self_full_f1'])} / {fmt(s['self_ser'])} / {fmt(s['self_omr_ned'])} | "
                 f"{fmt(s['roundtrip_full_f1'])} / {fmt(s['roundtrip_pitch_f1'])} / {fmt(s['roundtrip_rhythm_f1'])} / "
                 f"{fmt(s['roundtrip_ser'])} / {fmt(s['roundtrip_omr_ned'])} |")
    ok_s = [s for s in sanity_rows if "error" not in s]
    if ok_s:
        L += ["", f"Mean: self F1 {fmean([s['self_full_f1'] for s in ok_s]):.4f}; "
              f"round-trip F1 {fmean([s['roundtrip_full_f1'] for s in ok_s]):.4f} "
              f"(min {min(s['roundtrip_full_f1'] for s in ok_s):.4f}); round-trip OMR-NED "
              f"{fmean([s['roundtrip_omr_ned'] for s in ok_s]):.4f}.", ""]
    L += ["## Results by candidate", "",
          "Combined = note-level F1 on (pitch, duration) tokens, LCS-aligned per staff; failures count as 0 "
          "(error rates as 1). Mean ± sd across items. OMR-NED: musicdiff, lower is better.", ""]
    for name, sub in subsets:
        rs_all = [r for r in scored if sub(r)]
        if not rs_all:
            continue
        L += [f"### {name}", "",
              "| candidate | n | fail | combined F1 | pitch F1 | rhythm F1 | SER | OMR-NED | OMR-NED notes | bad meas. % | staves ok | parts ok | 1 file | median s/page |",
              "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
        ranked = []
        for c in cands:
            s = subset_stats([r for r in rs_all if r["candidate"] == c])
            if s["n"]:
                ranked.append((s["full_f1"], c, s))
        for _, c, s in sorted(ranked, reverse=True):
            L.append(f"| {c} | {s['n']} | {s['fail']} | {fmt(s['full_f1'])} ± {fmt(s['full_f1_sd'], 2)} | "
                     f"{fmt(s['pitch_f1'])} | {fmt(s['rhythm_f1'])} | {fmt(s['ser'])} | {fmt(s['omr_ned'])} | "
                     f"{fmt(s['omr_ned_notes'])} | {fmt(s['bad_measure_pct'], 1)} | {s['staves_ok']}/{s['n'] - s['fail']} | "
                     f"{s['parts_ok']}/{s['n'] - s['fail']} | {s['one_file']}/{s['n'] - s['fail']} | {fmt(s['sec_median'], 1)} |")
        if len(ranked) > 1:
            ranked.sort(reverse=True)
            best = ranked[0][1]
            L += ["", f"Paired comparison of **{best}** against each other candidate (combined F1 per item):", ""]
            for _, c, _ in ranked[1:]:
                L.append(f"- vs {c}: {paired(scored, best, c, sub)}")
        L.append("")
    L += ["## Combined F1 per item", ""]
    L += ["| item | " + " | ".join(cands) + " |", "|---" * (len(cands) + 1) + "|"]
    for it in [i for i in manifest if i.get("gt")]:
        cells = []
        for c in cands:
            r = next((r for r in rows if r["item"] == it["id"] and r["candidate"] == c), None)
            cells.append("-" if r is None else (fmt(float(r["full_f1"])) if r["status"] == "ok" and r["full_f1"] != ""
                                                 else r["status"].upper()))
        L.append(f"| {it['id']} | " + " | ".join(cells) + " |")
    real = [r for r in rows if str(r["has_gt"]) == "0"]
    if real:
        L += ["", "## Real phone photo (no ground truth; smoke test only)", "",
              "| candidate | status | seconds | outputs |", "|---|---|---|---|"]
        for r in real:
            L.append(f"| {r['candidate']} | {r['status']} {r['fail_reason'][:80]} | {r['seconds']} | {r['n_outputs']} |")
    L += ["", "## Regression check against baseline", ""] + base_lines
    L += ["", "## Notes", ""] + notes
    (common.RESULTS / f"summary{suffix}.md").write_text("\n".join(L) + "\n")


NOTES = [
    "- Metric limitations: tokens ignore clefs, key/time signatures, ties, articulations, dynamics, lyrics, "
    "voice assignment and beaming except through their effect on pitch/duration; enharmonic spelling is "
    "ignored (MIDI pitch); LCS alignment is order-based, so a note recognised in the wrong measure but in "
    "the right sequence position still counts; staff matching is free (Hungarian), so swapped staff order "
    "is not penalised in F1 (it is in OMR-NED). Grace notes are excluded.",
    "- OMR-NED (musicdiff) compares parts in order and counts everything (incl. dynamics, lyrics, "
    "slurs), so it penalises things these engines never output; `OMR-NED notes` restricts it to notes/rests. "
    "When an engine writes several files only the first is scored by OMR-NED.",
    "- 'bad meas. %' = measures whose content length differs from the time signature, over all predicted "
    "staff-measures of successful runs; measures with no time signature at all count as bad (oemer writes "
    "none, hence 100%). Ground truths are not all 0: oneill_tune has 1 (pickup) and the Gallagher page 9; "
    "see bad_measures_gt in results.csv.",
    "- Bias warning for the real-photo subset: per the dataset README, each verified page.musicxml started "
    "as homr's own reading of the clean scan and was then checked and corrected by a person. Notes should be "
    "right, but encoding choices (3 single-staff parts, voice layout, measure splitting) follow homr's "
    "conventions, which favours homr-family engines, most likely the newest one (homr 0.7.1).",
    "- Runtimes are wall-clock per page including rasterising/cleaning, measured with several jobs in "
    "parallel; compare them only roughly.",
    "- `app_auto` is derived, not run: homr_raw, falling back to audiveris_clean when homr fails (as convert.sh).",
    "- Engines: homr 0.7.0 + src/homr_run.py and Audiveris 5.11.0 run from the built app bundle; "
    "`bench/pipeline/preprocess.js` is a copy of src/preprocess.js with an added `--dpi` option (identical at 300 dpi). "
    "homr 0.7.1 (stock CLI, no app wrapper), copisteria (copista-28m) and oemer 0.1.8 run from isolated envs in bench/envs/.",
    "- Synthetic photos are a model of phone capture (rotation, perspective, shadow, blur, downscale, noise, JPEG); "
    "they are not real photos. The `real phone photo` subset (3 pages, liebharc/sheet-music-photos, CC0, "
    "human-verified transcriptions) is the only real-capture evidence, and is small. Its ground truth stores "
    "voice and piano as 3 single-staff parts, so 'parts ok' is not meaningful there.",
    "- `realscan_p1__photo` (project test photo) has no ground truth: only success and runtime are reported.",
]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--candidates", default=",".join(C.CANDIDATES))
    ap.add_argument("--items", default="")
    ap.add_argument("--jobs", type=int, default=3)
    ap.add_argument("--rerun", action="store_true", help="ignore the engine-output cache")
    ap.add_argument("--save-baseline", action="store_true")
    ap.add_argument("--threshold", type=float, default=0.03)
    ap.add_argument("--item-threshold", type=float, default=0.10)
    ap.add_argument("--fail-on-regression", action="store_true")
    a = ap.parse_args()

    if not (common.DATASET / "manifest.json").exists():
        import build_dataset
        build_dataset.main([])
    manifest = json.loads((common.DATASET / "manifest.json").read_text())
    if a.items:
        manifest = [i for i in manifest if any(s in i["id"] for s in a.items.split(","))]
    cands, notes = [], list(NOTES)
    for c in a.candidates.split(","):
        ok, why = C.available(c)
        if ok:
            cands.append(c)
        else:
            notes.append(f"- Candidate {c} skipped: {why}")
            print("skip", c, why)

    print(f"{len(manifest)} items x {len(cands)} candidates", flush=True)
    jobs = [(it, c) for c in cands for it in manifest]
    metas: dict = {}
    with ThreadPoolExecutor(a.jobs) as ex:
        for (it, c), meta in zip(jobs, ex.map(lambda j: run_engine(j[0], j[1], a.rerun), jobs)):
            metas.setdefault(it["id"], {})[c] = meta
    print("scoring...", flush=True)
    with ThreadPoolExecutor(a.jobs * 2) as ex:
        flat = [(it, metas[it["id"]][c]) for it, c in jobs]
        for (it, meta), sc in zip(flat, ex.map(lambda j: score(*j), flat)):
            meta["_score"] = sc
    print("sanity checks...", flush=True)
    sanity_rows = sanity(manifest)

    rows = add_app_auto(build_rows(manifest, metas))
    # A filtered run must not overwrite the full results (or become the baseline).
    suffix = "-partial" if (a.items or a.candidates != ",".join(C.CANDIDATES)) else ""
    if suffix and a.save_baseline:
        print("--save-baseline ignored for a filtered run")
        a.save_baseline = False
    common.RESULTS.mkdir(parents=True, exist_ok=True)
    with open(common.RESULTS / f"results{suffix}.csv", "w", newline="") as f:
        w = csv.DictWriter(f, COLS)
        w.writeheader()
        w.writerows(rows)
    (common.RESULTS / "sanity.json").write_text(json.dumps(sanity_rows, indent=1))
    bdir = common.RESULTS / "baseline"
    base_lines, nreg = compare_baseline(rows, bdir / "results.csv", a.threshold, a.item_threshold)
    write_summary(manifest, rows, sanity_rows, base_lines, notes, suffix)
    if a.save_baseline:
        bdir.mkdir(exist_ok=True)
        shutil.copy2(common.RESULTS / "results.csv", bdir / "results.csv")
        shutil.copy2(common.RESULTS / "summary.md", bdir / "summary.md")
        print("baseline saved to", bdir)
    print("wrote", common.RESULTS / f"results{suffix}.csv", f"and summary{suffix}.md;", nreg, "regression(s) vs baseline")
    return 1 if (a.fail_on_regression and nreg) else 0


if __name__ == "__main__":
    sys.exit(main())
