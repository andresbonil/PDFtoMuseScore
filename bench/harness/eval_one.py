"""Score one engine output against ground truth; prints a JSON dict.
Usage: eval_one.py <gt.musicxml> <pred1> [<pred2> ...]
Runs in its own process so the runner can time it out (musicdiff can be slow)."""
import json
import sys
import warnings
from pathlib import Path

warnings.filterwarnings("ignore")
sys.path.insert(0, str(Path(__file__).resolve().parent))
import metric  # noqa: E402

gt, preds = Path(sys.argv[1]), [Path(p) for p in sys.argv[2:]]
try:
    res = metric.evaluate(gt, preds)
except Exception as e:  # unparseable engine output
    res = {"metric_error": f"{type(e).__name__}: {e}"}

# OMR-NED (musicdiff, Mayer et al. 2024). Only defined for one predicted file; with
# several we score the first and say so.
try:
    import musicdiff
    from musicdiff import DetailLevel
    for key, lvl in (("omr_ned", DetailLevel.Default), ("omr_ned_notes", DetailLevel.NotesAndRests)):
        m = musicdiff._diff_omr_ned_metrics(preds[0], gt, lvl)
        res[key] = None if m is None else float(m.omr_ned)
    res["omr_ned_first_file_only"] = len(preds) > 1
except Exception as e:
    res["omr_ned_error"] = f"{type(e).__name__}: {e}"
print(json.dumps(res, default=str))
