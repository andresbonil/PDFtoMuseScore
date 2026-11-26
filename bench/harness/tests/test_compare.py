import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import run  # noqa: E402


def row(item, cand, f1, status="ok", degraded=0, real=0):
    return {"item": item, "candidate": cand, "status": status, "full_f1": f1, "degraded": degraded,
            "real_scan": real, "has_gt": 1}


def write(path, rows):
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def test_flags_regression_and_new_failure(tmp_path):
    base = [row("a", "x", 0.9), row("b", "x", 0.9)]
    write(tmp_path / "b.csv", base)
    now = [row("a", "x", 0.9), row("b", "x", "", status="timeout")]
    lines, nreg = run.compare_baseline(now, tmp_path / "b.csv", 0.03, 0.10)
    text = "\n".join(lines)
    assert nreg == 1 and "REGRESSION" in text and "now fails (timeout)" in text


def test_no_flag_within_threshold(tmp_path):
    write(tmp_path / "b.csv", [row("a", "x", 0.90)])
    lines, nreg = run.compare_baseline([row("a", "x", 0.89)], tmp_path / "b.csv", 0.03, 0.10)
    assert nreg == 0
