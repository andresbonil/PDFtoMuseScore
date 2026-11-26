"""Runs the homr music-recognition engine on one or more page images and writes
MusicXML, with the staves of each system stacked as separate parts.

Usage: homr_run.py <out-dir> <title> <page1.png> [<page2.png> ...]
Prints "XML:<path>" for every MusicXML file written.
Exit codes: 0 ok, 3 nothing recognised.

Why this wrapper exists: homr decides which staves play together by looking for
braces/brackets. On ensemble scores (e.g. two melody staves above a piano) that
often fails, and the staves come out one after another instead of stacked. Here
we group staves into systems by the vertical spacing on the page instead.
"""

import os
import sys
import types

# Keep all runtime writes out of the (signed) application bundle.
os.environ.setdefault(
    "HOMR_COREML_MODEL_CACHE_DIR",
    os.path.expanduser("~/Library/Caches/SheetMusicToMuseScore/coreml"),
)

# homr only uses OCR to guess a title; we pass the file name instead (title
# detection is switched off), but homr.title_detection still imports the OCR
# package at load time, so it is replaced by an empty stand-in.
_stub = types.ModuleType("rapidocr")
_stub.RapidOCR = object  # type: ignore[attr-defined]
sys.modules.setdefault("rapidocr", _stub)

import dataclasses  # noqa: E402
import xml.etree.ElementTree as ET  # noqa: E402

from homr import main as hm  # noqa: E402
from homr.brace_dot_detection import _create_grandstaffs, _filter_for_tall_elements  # noqa: E402
from homr.brace_dot_detection import _trim_symbol_to_core_span  # noqa: E402
from homr.model import MultiStaff  # noqa: E402
from homr.music_xml_generator import XmlGeneratorArguments, generate_xml  # noqa: E402
from homr.onnx_providers import coreml_available  # noqa: E402
from homr.segmentation.config import segnet_path_onnx, segnet_path_onnx_fp16  # noqa: E402
from homr.staff_parsing import parse_staffs  # noqa: E402
from homr.system_repair import repair_systems  # noqa: E402
from homr.transformer.configs import Config  # noqa: E402

# This wrapper is written against homr 0.7.1. Stop at once, instead of silently
# running unpatched, if the functions it replaces or mirrors have moved.
_PATCHED = ("find_braces_brackets_and_grand_staff_lines", "detect_staffs_in_image")
_missing = [n for n in _PATCHED if not callable(getattr(hm, n, None))]
_fields = [f.name for f in dataclasses.fields(hm.ProcessingConfig)]
if _missing or len(_fields) != 9 or _fields[-1] != "title_detection":
    raise ImportError(f"homr_run.py does not match this homr version (missing {_missing}, "
                      f"ProcessingConfig fields {_fields})")


def log(*args: object) -> None:
    print(*args, file=sys.stderr, flush=True)


# ---------------------------------------------------------------- grouping ---
def _span(staffs):  # vertical extent of a group of staves
    return min(s.min_y for s in staffs), max(s.max_y for s in staffs)


def geometric_systems(staffs):
    """Split staves into systems at the unusually large vertical gaps.
    Returns None when the spacing gives no clear answer."""
    staffs = sorted(staffs, key=lambda s: s.min_y)
    if len(staffs) < 3:
        return None
    gaps = [float(staffs[i + 1].min_y - staffs[i].max_y) for i in range(len(staffs) - 1)]
    ordered = sorted(gaps)
    best_ratio, threshold = 0.0, None
    for small, large in zip(ordered, ordered[1:]):
        ratio = large / max(small, 1.0)
        if ratio > best_ratio:
            best_ratio, threshold = ratio, (max(small, 1.0) * large) ** 0.5
    if threshold is None or best_ratio < 1.4:
        return None  # evenly spaced staves: nothing to learn from spacing
    systems, current = [], [staffs[0]]
    for staff, gap in zip(staffs[1:], gaps):
        if gap > threshold:
            systems.append(current)
            current = [staff]
        else:
            current.append(staff)
    systems.append(current)
    if len({len(s) for s in systems}) != 1 or len(systems[0]) < 2:
        return None  # systems must all have the same number of staves
    return systems


def _homr_grouping_is_consistent(original, systems) -> bool:
    """True if homr's own grouping already has one group per system."""
    if len(original) != len(systems):
        return False
    if len({len(m.staffs) for m in original}) != 1:
        return False
    for multi, system in zip(sorted(original, key=lambda m: _span(m.staffs)[0]), systems):
        a, b = _span(multi.staffs), _span(system)
        tolerance = 0.25 * (b[1] - b[0])
        if abs(a[0] - b[0]) > tolerance or abs(a[1] - b[1]) > tolerance:
            return False
    return True


_original_grouping = hm.find_braces_brackets_and_grand_staff_lines


def group_staffs(debug, staffs, brace_dot):
    original = _original_grouping(debug, staffs, brace_dot)
    try:
        systems = geometric_systems(staffs)
        if systems is None:
            log("grouping: spacing unclear, keeping homr's grouping")
            return original
        if _homr_grouping_is_consistent(original, systems):
            log("grouping: homr's grouping matches the page layout")
            return original
        log(f"grouping: regrouped into {len(systems)} systems of {len(systems[0])} staves")
        # Merge piano staves into grand staffs, using the brace candidates the same
        # way homr's find_braces_brackets_and_grand_staff_lines does.
        braces = _filter_for_tall_elements([_trim_symbol_to_core_span(b) for b in brace_dot], staffs)
        return _create_grandstaffs([MultiStaff(system, []) for system in systems], braces)
    except Exception as e:  # never let the regrouping break a conversion
        log("grouping failed, keeping homr's grouping:", e)
        return original


hm.find_braces_brackets_and_grand_staff_lines = group_staffs


# --------------------------------------------------------------- pipeline ---
def recognise_page(path: str, config) -> list:
    # Same steps as homr's own process_image
    multi_staffs, image, debug, _, _, to_input_image = hm.detect_staffs_in_image(path, config)
    try:
        multi_staffs = repair_systems(debug, multi_staffs)
        transformer_config = Config()
        transformer_config.use_gpu_inference = False
        transformer_config.use_coreml_encoder = False
        return parse_staffs(debug, multi_staffs, image, selected_staff=-1, config=transformer_config,
                            page_to_input_image=to_input_image)
    finally:
        debug.clean_debug_files_from_previous_runs()


def main() -> int:
    out_dir, title, pages = sys.argv[1], sys.argv[2], sys.argv[3:]
    use_gpu = coreml_available() and os.path.exists(segnet_path_onnx_fp16)
    if not use_gpu and not os.path.exists(segnet_path_onnx):
        use_gpu = True  # only the fp16 model is bundled; homr falls back to CPU itself
    config = hm.ProcessingConfig(False, False, False, False, -1, False, use_gpu, False, False)

    # Recognise each page; consecutive pages with the same number of parts are
    # joined into one score.
    scores: list[list[list]] = []
    for page in pages:
        log("=== page", page)
        try:
            voices = recognise_page(page, config)
        except Exception as e:
            log("page failed:", e)
            continue
        voices = [v for v in voices if len(v) > 0]
        if not voices:
            continue
        if scores and len(scores[-1]) == len(voices):
            for joined, new in zip(scores[-1], voices):
                joined.extend(new)
        else:
            scores.append(voices)
    if not scores:
        return 3

    os.makedirs(out_dir, exist_ok=True)
    args = XmlGeneratorArguments(False, None, None)
    for index, voices in enumerate(scores):
        name = "score.musicxml" if len(scores) == 1 else f"score-{index + 1}.musicxml"
        path = os.path.join(out_dir, name)
        ET.ElementTree(generate_xml(args, voices, title)).write(path, encoding="unicode", xml_declaration=True)
        rename_parts(path, len(voices))
        print("XML:" + path, flush=True)
    return 0


def rename_parts(path: str, count: int) -> None:
    """homr calls every single-staff part "Voice"; number them when there are several."""
    if count < 2:
        return
    try:
        with open(path, encoding="utf-8") as f:
            xml = f.read()
        head, sep, tail = xml.partition("</part-list>")
        for n in range(1, count + 1):
            head = head.replace("<part-name>Voice</part-name>", f"<part-name>Staff {n}</part-name>", 1) \
                if "<part-name>Voice</part-name>" in head else head
        with open(path, "w", encoding="utf-8") as f:
            f.write(head + sep + tail)
    except Exception as e:
        log("could not rename parts:", e)


if __name__ == "__main__":
    sys.exit(main())
