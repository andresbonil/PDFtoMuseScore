"""Unit tests for the staff grouping in src/homr_run.py (the app's homr wrapper).

homr itself is not installed in the bench env, so its modules are replaced by small
fakes; the staves are plain objects with min_y/max_y. Set HOMR_RUN_UNDER_TEST to
test another copy of homr_run.py (e.g. an older version).
"""
import dataclasses
import importlib.util
import os
import sys
import types
from pathlib import Path

import pytest

WRAPPER = Path(os.environ.get("HOMR_RUN_UNDER_TEST",
                              Path(__file__).resolve().parents[3] / "src" / "homr_run.py"))


class FakeStaff:
    def __init__(self, min_y, height=40, grand=False, name=""):
        self.min_y, self.max_y, self.is_grandstaff, self.name = min_y, min_y + height, grand, name

    def merge(self, other):
        merged = FakeStaff(self.min_y, other.max_y - self.min_y, True, self.name + "+" + other.name)
        return merged

    def __repr__(self):
        return f"Staff({self.name} {self.min_y}-{self.max_y})"


class FakeBrace:
    def __init__(self, min_y, max_y):
        self.min_y, self.max_y = min_y, max_y


class FakeMultiStaff:
    """Like homr.model.MultiStaff: create_grandstaffs merges neighbouring staves that a
    brace spans, and leaves everything else alone."""

    def __init__(self, staffs, connections):
        self.staffs = sorted(staffs, key=lambda s: s.min_y)
        self.connections = connections

    def create_grandstaffs(self, brace_dot):
        out, i = [], 0
        while i < len(self.staffs):
            if i + 1 < len(self.staffs) and any(
                    b.min_y <= self.staffs[i].min_y + 5 and b.max_y >= self.staffs[i + 1].max_y - 5
                    for b in brace_dot):
                out.append(self.staffs[i].merge(self.staffs[i + 1]))
                i += 2
            else:
                out.append(self.staffs[i])
                i += 1
        return FakeMultiStaff(out, self.connections)


def _fake_homr(original_grouping, config_fields=9, drop=()):
    """Fake homr package; returns {module name: module}."""
    mods = {n: types.ModuleType(n) for n in (
        "homr", "homr.main", "homr.brace_dot_detection", "homr.model", "homr.music_xml_generator",
        "homr.onnx_providers", "homr.segmentation", "homr.segmentation.config", "homr.staff_parsing",
        "homr.system_repair", "homr.transformer", "homr.transformer.configs")}
    hm = mods["homr.main"]
    hm.find_braces_brackets_and_grand_staff_lines = original_grouping
    hm.detect_staffs_in_image = lambda path, config: None
    hm.detect_title = lambda debug, staff: None
    names = ["enable_debug", "enable_cache", "write_staff_positions", "read_staff_positions",
             "selected_staff", "transformer_use_gpu", "segnet_use_gpu", "coreml_encoder",
             "title_detection"][:config_fields]
    hm.ProcessingConfig = dataclasses.make_dataclass("ProcessingConfig", names)
    for name in drop:
        delattr(hm, name)
    mods["homr"].main = hm
    bd = mods["homr.brace_dot_detection"]
    bd._trim_symbol_to_core_span = lambda symbol: symbol
    bd._filter_for_tall_elements = lambda brace_dot, staffs: list(brace_dot)
    bd._create_grandstaffs = lambda staffs, brace_dot: [s.create_grandstaffs(brace_dot) for s in staffs]
    mods["homr.model"].MultiStaff = FakeMultiStaff
    mods["homr.music_xml_generator"].XmlGeneratorArguments = object
    mods["homr.music_xml_generator"].generate_xml = None
    mods["homr.onnx_providers"].coreml_available = lambda: False
    mods["homr.segmentation.config"].segnet_path_onnx = "x"
    mods["homr.segmentation.config"].segnet_path_onnx_fp16 = "x"
    mods["homr.staff_parsing"].parse_staffs = None
    mods["homr.system_repair"].repair_systems = lambda debug, staffs: staffs
    mods["homr.transformer.configs"].Config = object
    return mods


def load_wrapper(monkeypatch, original_grouping=None, **fake):
    calls = []

    def default_grouping(debug, staffs, brace_dot):
        calls.append(staffs)
        return [FakeMultiStaff([s], []) for s in staffs]  # homr found no braces at all

    for name, mod in _fake_homr(original_grouping or default_grouping, **fake).items():
        monkeypatch.setitem(sys.modules, name, mod)
    monkeypatch.setenv("HOMR_COREML_MODEL_CACHE_DIR", "/nonexistent")
    spec = importlib.util.spec_from_file_location("homr_run_under_test", WRAPPER)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def trio_page(systems=2):
    """Violin, cello, piano RH, piano LH; 20 px between staves, 120 px between systems."""
    staffs, y = [], 100
    for n in range(systems):
        for part in ("vn", "vc", "rh", "lh"):
            staffs.append(FakeStaff(y, name=f"{part}{n}"))
            y += 60
        y += 100
    return staffs


def piano_braces(staffs):
    rh = [s for s in staffs if s.name.startswith("rh")]
    lh = [s for s in staffs if s.name.startswith("lh")]
    return [FakeBrace(a.min_y - 2, b.max_y + 2) for a, b in zip(rh, lh)]


# ------------------------------------------------------- geometric_systems ---
def test_geometric_systems_splits_at_large_gaps(monkeypatch):
    w = load_wrapper(monkeypatch)
    staffs = trio_page()
    systems = w.geometric_systems(list(reversed(staffs)))  # input order must not matter
    assert [[s.name for s in sys_] for sys_ in systems] == [["vn0", "vc0", "rh0", "lh0"],
                                                           ["vn1", "vc1", "rh1", "lh1"]]


@pytest.mark.parametrize("ys", [
    [100, 200],                          # fewer than 3 staves
    [100, 200, 300, 400, 500],           # evenly spaced: nothing to learn
    [100, 160, 220, 400, 460, 640],      # systems of 3 and 2 (+1): unequal sizes
    [100, 300, 500, 700],                # unclear (equal gaps)
])
def test_geometric_systems_gives_up_when_unclear(monkeypatch, ys):
    w = load_wrapper(monkeypatch)
    assert w.geometric_systems([FakeStaff(y) for y in ys]) is None


def test_geometric_systems_pairs_and_mixed_sizes(monkeypatch):
    w = load_wrapper(monkeypatch)
    # alternating gaps 20/200 give two pairs; gaps 260/260/20 give systems of 1, 1 and 2
    assert len(w.geometric_systems([FakeStaff(y) for y in (100, 160, 400, 460)])) == 2
    assert w.geometric_systems([FakeStaff(y) for y in (100, 400, 700, 760)]) is None


# --------------------------------------------- _homr_grouping_is_consistent ---
def test_consistency_check(monkeypatch):
    w = load_wrapper(monkeypatch)
    staffs = trio_page()
    systems = w.geometric_systems(staffs)
    same = [FakeMultiStaff(s, []) for s in systems]
    assert w._homr_grouping_is_consistent(same, systems)
    # grand staffs already merged by homr: still one group per system with the same span
    merged = [FakeMultiStaff(s, []).create_grandstaffs(piano_braces(staffs)) for s in systems]
    assert w._homr_grouping_is_consistent(merged, systems)
    singles = [FakeMultiStaff([s], []) for s in staffs]
    assert not w._homr_grouping_is_consistent(singles, systems)
    # right number of groups but at the wrong place (one staff shifted into the next group)
    shifted = [FakeMultiStaff(staffs[:3], []), FakeMultiStaff(staffs[3:], [])]
    assert not w._homr_grouping_is_consistent(shifted, systems)


# ------------------------------------------------------------- group_staffs ---
def test_group_staffs_regroups_and_keeps_piano_as_grand_staff(monkeypatch):
    """Regression: regrouped systems must still get their grand staffs merged, or the
    piano comes out as two unrelated parts (and pages with different part counts are
    then written as separate files)."""
    w = load_wrapper(monkeypatch)
    staffs = trio_page()
    result = w.group_staffs(None, staffs, piano_braces(staffs))
    assert [[s.name for s in m.staffs] for m in result] == [["vn0", "vc0", "rh0+lh0"],
                                                           ["vn1", "vc1", "rh1+lh1"]]
    assert [[s.is_grandstaff for s in m.staffs] for m in result] == [[False, False, True]] * 2


def test_group_staffs_regroups_without_braces(monkeypatch):
    w = load_wrapper(monkeypatch)
    staffs = trio_page()
    result = w.group_staffs(None, staffs, [])
    assert [len(m.staffs) for m in result] == [4, 4]


def test_group_staffs_keeps_consistent_homr_grouping(monkeypatch):
    staffs = trio_page()
    homr_result = [FakeMultiStaff(staffs[:4], []), FakeMultiStaff(staffs[4:], [])]
    w = load_wrapper(monkeypatch, original_grouping=lambda d, s, b: homr_result)
    assert w.group_staffs(None, staffs, []) is homr_result


def test_group_staffs_keeps_homr_grouping_when_spacing_unclear(monkeypatch):
    staffs = [FakeStaff(y) for y in (100, 200, 300, 400, 500)]
    homr_result = [FakeMultiStaff([s], []) for s in staffs]
    w = load_wrapper(monkeypatch, original_grouping=lambda d, s, b: homr_result)
    assert w.group_staffs(None, staffs, []) is homr_result


def test_group_staffs_never_breaks_a_conversion(monkeypatch):
    staffs = trio_page()
    homr_result = [FakeMultiStaff([s], []) for s in staffs]
    w = load_wrapper(monkeypatch, original_grouping=lambda d, s, b: homr_result)
    monkeypatch.setattr(w, "geometric_systems", lambda s: 1 / 0)
    assert w.group_staffs(None, staffs, []) is homr_result


def test_patch_is_installed(monkeypatch):
    w = load_wrapper(monkeypatch)
    assert sys.modules["homr.main"].find_braces_brackets_and_grand_staff_lines is w.group_staffs


# ------------------------------------------------------ fail loudly on import ---
@pytest.mark.parametrize("fake", [{"drop": ("find_braces_brackets_and_grand_staff_lines",)},
                                  {"drop": ("detect_staffs_in_image",)},
                                  {"config_fields": 8}])
def test_import_fails_on_other_homr_version(monkeypatch, fake):
    with pytest.raises(ImportError):
        load_wrapper(monkeypatch, **fake)
