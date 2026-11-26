import sys
from fractions import Fraction
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import metric  # noqa: E402
from music21 import chord, duration, meter, note, stream  # noqa: E402

DATA = Path(__file__).resolve().parents[2] / "dataset" / "pieces"


def staff(measures, ts="4/4"):
    """measures: list of lists of (pitch|None|[pitches], quarterLength)."""
    p = stream.Part()
    for i, evs in enumerate(measures):
        m = stream.Measure(number=i + 1)
        if i == 0:
            m.append(meter.TimeSignature(ts))
        for pitch, ql in evs:
            if pitch is None:
                el = note.Rest(quarterLength=ql)
            elif isinstance(pitch, list):
                el = chord.Chord(pitch, quarterLength=ql)
            else:
                el = note.Note(pitch, quarterLength=ql)
            m.append(el)
        p.append(m)
    return metric.staff_events(p)


MEL = [[("C4", 1), ("D4", 1), ("E4", 1), ("F4", 1)], [("G4", 2), (None, 2)]]


def test_identical_is_perfect():
    r = metric.compare([staff(MEL)], [staff(MEL)])
    assert r["full_f1"] == r["pitch_f1"] == r["rhythm_f1"] == 1.0
    assert r["ser"] == 0.0 and r["bad_measures_pred"] == 0


def test_wrong_pitch_hits_pitch_not_rhythm():
    pred = [[("C4", 1), ("D#4", 1), ("E4", 1), ("F4", 1)], [("G4", 2), (None, 2)]]
    r = metric.compare([staff(MEL)], [staff(pred)])
    assert r["rhythm_f1"] == 1.0
    assert r["pitch_f1"] == pytest.approx(4 / 5)          # 4 of 5 notes right
    assert r["full_f1"] == pytest.approx(5 / 6)           # 5 of 6 tokens (incl. rest)
    assert r["ser"] == pytest.approx(1 / 6)


def test_wrong_duration_hits_rhythm_and_bad_measure():
    pred = [[("C4", 1), ("D4", 0.5), ("E4", 1), ("F4", 1)], [("G4", 2), (None, 2)]]
    r = metric.compare([staff(MEL)], [staff(pred)])
    assert r["pitch_f1"] == 1.0
    assert r["rhythm_f1"] < 1.0
    assert r["bad_measures_pred"] == 1 and r["bad_measures_gt"] == 0


def test_missing_staff_halves_recall_and_extra_staff_halves_precision():
    other = [[("C3", 4)], [("G2", 4)]]
    gt = [staff(MEL), staff(other, "4/4")]
    r = metric.compare(gt, [staff(MEL)])
    assert r["full_precision"] == 1.0
    assert r["full_recall"] == pytest.approx(6 / 8)
    assert r["staves_gt"] == 2 and r["staves_pred"] == 1
    r2 = metric.compare([staff(MEL)], gt)
    assert r2["full_recall"] == 1.0 and r2["full_precision"] == pytest.approx(6 / 8)


def test_staff_order_does_not_matter():
    other = [[("C3", 4)], [("G2", 4)]]
    r = metric.compare([staff(MEL), staff(other)], [staff(other), staff(MEL)])
    assert r["full_f1"] == 1.0


def test_chord_notes_and_triplets_are_exact():
    t = 1 / 3
    m = [[(["C4", "E4", "G4"], 2), ("C5", t), ("D5", t), ("E5", t), ("F5", 1)]]
    ev = staff(m)
    assert metric.tokens(ev, "full")[:3] == ["n:60:2", "n:64:2", "n:67:2"]
    assert "n:72:1/3" in metric.tokens(ev, "full")
    assert metric.bad_measures(ev) == 0


def test_lcs_and_edit_distance():
    assert metric.lcs(list("abcde"), list("abxde")) == 4
    assert metric.edit_distance(list("kitten"), list("sitting")) == 3
    assert metric.lcs([], list("ab")) == 0


def test_empty_prediction_scores_zero():
    r = metric.compare([staff(MEL)], [])
    assert r["full_f1"] == 0.0 and r["ser"] == 1.0


@pytest.mark.skipif(not (DATA / "mozart_k545" / "gt.musicxml").exists(), reason="dataset not built")
def test_real_gt_against_itself():
    gt = DATA / "mozart_k545" / "gt.musicxml"
    r = metric.evaluate(gt, [gt])
    assert r["full_f1"] == 1.0 and r["staves_gt"] == 2 and r["parts_gt"] == 1


def test_missing_time_signature_counts_as_bad():
    p = stream.Part()
    m = stream.Measure(number=1)
    m.append(note.Note("C4", quarterLength=7))
    p.append(m)
    assert metric.bad_measures(metric.staff_events(p)) == 1
