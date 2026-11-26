"""Accuracy metric: engine MusicXML vs ground-truth MusicXML.

Representation
  Each score is split into staves (music21 turns a multi-staff part, e.g. piano, into
  one PartStaff per staff; homr emits one part per staff - both end up as staves).
  Each staff becomes a linear token stream, measure by measure; inside a measure,
  events are ordered by (onset, notes before rests, MIDI pitch). Voices are merged.
  Chords contribute one token per note. Grace notes and hidden rests are ignored.
  Durations are exact fractions of a quarter note (so triplets are 1/3, not 0.333).

Three token alphabets
  pitch  : "<midi>"              notes only                 -> pitch accuracy
  rhythm : "n:<dur>" / "r:<dur>" notes and rests            -> rhythm accuracy
  full   : "n:<midi>:<dur>" / "r:<dur>"                     -> combined score

Alignment and scores
  Predicted staves are matched one-to-one to ground-truth staves with the Hungarian
  algorithm (maximising summed similarity). For each matched pair the longest common
  subsequence (LCS) of tokens counts as correctly recognised symbols.
    precision = sum LCS / all predicted tokens (incl. unmatched/extra staves)
    recall    = sum LCS / all ground-truth tokens (incl. missed staves)
    F1        = harmonic mean     <- "accuracy" figures reported
  SER (symbol error rate, as in end-to-end OMR literature) = Levenshtein distance
  between matched full-token streams (+ all tokens of unmatched staves) / GT tokens.
  Bad measures: measures whose content length (highest time over voices) differs
  from the time signature's bar length, or that have no time signature at all.
  (Pickup bars and bars split at mid-measure repeats count too, so a ground truth
  can have a few; compare against bad_measures_gt.)
"""
from __future__ import annotations

import io
import re
import warnings
import zipfile
from fractions import Fraction
from pathlib import Path

warnings.filterwarnings("ignore")


# ------------------------------------------------------------ extraction ---
def _dur(ql) -> str:
    f = Fraction(ql).limit_denominator(192)
    return str(f)


def staff_events(part) -> list[dict]:
    """List of measures; each {'events': [...], 'len': Fraction, 'bar': Fraction|None}."""
    from music21 import chord, note, stream

    measures = []
    for m in part.getElementsByClass(stream.Measure):
        ev = []
        for el in m.recurse().notesAndRests:
            if el.duration.isGrace or el.quarterLength == 0:
                continue
            if isinstance(el, note.Rest) and getattr(el.style, "hideObjectOnPrint", False):
                continue
            off = Fraction(el.getOffsetInHierarchy(m)).limit_denominator(192)
            d = _dur(el.quarterLength)
            if isinstance(el, note.Rest):
                ev.append((off, 1, 0, ("r", d)))
            elif isinstance(el, chord.Chord):
                for p in el.pitches:
                    ev.append((off, 0, p.midi, ("n", p.midi, d)))
            elif isinstance(el, note.Note):
                ev.append((off, 0, el.pitch.midi, ("n", el.pitch.midi, d)))
        ev.sort(key=lambda e: e[:3])
        # Without any time signature music21 takes the bar length from the content, so
        # nothing could be checked; such measures are flagged (bar = "none").
        if m.timeSignature is None and m.getContextByClass("TimeSignature") is None:
            bar = "none"
        else:
            try:
                bar = Fraction(m.barDuration.quarterLength).limit_denominator(192)
            except Exception:
                bar = "none"
        measures.append({"events": [e[3] for e in ev],
                         "len": Fraction(m.highestTime).limit_denominator(192), "bar": bar})
    return measures


def tokens(measures: list[dict], kind: str) -> list[str]:
    out = []
    for m in measures:
        for e in m["events"]:
            if e[0] == "n":
                if kind == "pitch":
                    out.append(str(e[1]))
                elif kind == "rhythm":
                    out.append("n:" + e[2])
                else:
                    out.append(f"n:{e[1]}:{e[2]}")
            elif kind != "pitch":
                out.append("r:" + e[1])
    return out


def bad_measures(measures: list[dict]) -> int:
    return sum(1 for m in measures if m["bar"] == "none" or m["len"] != m["bar"])


def _xml_text(path: Path) -> str:
    if path.suffix.lower() == ".mxl":
        with zipfile.ZipFile(path) as z:
            names = [n for n in z.namelist() if n.endswith((".xml", ".musicxml"))
                     and not n.startswith("META-INF")]
            return z.read(names[0]).decode("utf-8", "replace")
    return path.read_text("utf-8", "replace")


def count_parts(path: Path) -> int:
    return len(re.findall(r"<score-part\b", _xml_text(path)))


def load(paths: list[Path]) -> tuple[list[list[dict]], int]:
    """Parse one or more MusicXML files into a list of staves (each a list of measures).
    Several files (multi-page / multi-movement output) are joined staff by staff."""
    from music21 import converter

    staves: list[list[dict]] = []
    parts = 0
    for p in paths:
        s = converter.parse(str(p), forceSource=True)
        parts = max(parts, count_parts(Path(p)))
        new = [staff_events(pt) for pt in s.parts]
        for i, st in enumerate(new):
            if i < len(staves):
                staves[i].extend(st)
            else:
                staves.append(st)
    return staves, parts


# ------------------------------------------------------------- alignment ---
def lcs(a: list, b: list) -> int:
    if not a or not b:
        return 0
    prev = [0] * (len(b) + 1)
    for x in a:
        cur = [0]
        for j, y in enumerate(b):
            cur.append(prev[j] + 1 if x == y else max(prev[j + 1], cur[j]))
        prev = cur
    return prev[-1]


def edit_distance(a: list, b: list) -> int:
    prev = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        cur = [i]
        for j, y in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (x != y)))
        prev = cur
    return prev[-1]


def _f1(match: int, npred: int, ngt: int) -> tuple[float, float, float]:
    p = match / npred if npred else (1.0 if ngt == 0 else 0.0)
    r = match / ngt if ngt else (1.0 if npred == 0 else 0.0)
    f = 2 * p * r / (p + r) if p + r else 0.0
    return p, r, f


KINDS = ("pitch", "rhythm", "full")


def compare(gt: list[list[dict]], pred: list[list[dict]]) -> dict:
    from scipy.optimize import linear_sum_assignment
    import numpy as np

    gtok = [{k: tokens(s, k) for k in KINDS} for s in gt]
    ptok = [{k: tokens(s, k) for k in KINDS} for s in pred]
    lc = {}
    sim = np.zeros((len(gt), len(pred)))
    for i, g in enumerate(gtok):
        for j, p in enumerate(ptok):
            for k in KINDS:
                lc[i, j, k] = lcs(g[k], p[k])
                sim[i, j] += _f1(lc[i, j, k], len(p[k]), len(g[k]))[2]
    pairs = []
    if len(gt) and len(pred):
        rows, cols = linear_sum_assignment(-sim)
        pairs = [(i, j) for i, j in zip(rows, cols) if sim[i, j] > 0]
    res: dict = {}
    for k in KINDS:
        m = sum(lc[i, j, k] for i, j in pairs)
        npred = sum(len(p[k]) for p in ptok)
        ngt = sum(len(g[k]) for g in gtok)
        p, r, f = _f1(m, npred, ngt)
        res[f"{k}_precision"], res[f"{k}_recall"], res[f"{k}_f1"] = p, r, f
    ngt = sum(len(g["full"]) for g in gtok)
    err = sum(edit_distance(gtok[i]["full"], ptok[j]["full"]) for i, j in pairs)
    mi, mj = {i for i, _ in pairs}, {j for _, j in pairs}
    err += sum(len(gtok[i]["full"]) for i in range(len(gt)) if i not in mi)
    err += sum(len(ptok[j]["full"]) for j in range(len(pred)) if j not in mj)
    res["ser"] = err / ngt if ngt else 0.0
    res["gt_notes"] = sum(len(g["pitch"]) for g in gtok)
    res["pred_notes"] = sum(len(p["pitch"]) for p in ptok)
    res["staves_gt"], res["staves_pred"] = len(gt), len(pred)
    res["staves_matched"] = len(pairs)
    res["measures_gt"] = max((len(s) for s in gt), default=0)
    res["measures_pred"] = max((len(s) for s in pred), default=0)
    res["bad_measures_pred"] = sum(bad_measures(s) for s in pred)
    res["bad_measures_gt"] = sum(bad_measures(s) for s in gt)
    return res


def evaluate(gt_path: Path, pred_paths: list[Path]) -> dict:
    gt, gparts = load([gt_path])
    pred, pparts = load(pred_paths)
    res = compare(gt, pred)
    res["parts_gt"], res["parts_pred"] = gparts, pparts
    return res


if __name__ == "__main__":
    import json
    import sys
    print(json.dumps(evaluate(Path(sys.argv[1]), [Path(p) for p in sys.argv[2:]]), indent=1, default=str))
