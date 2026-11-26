"""Runs the app's homr_run.py with one part of its staff grouping switched off,
to compare wrapper variants in the benchmark. Not used by the app.

Usage: python3 -I homr_variant.py <nogroup|nofix> <dir of homr_run.py> <homr_run.py args...>
  nogroup  homr's own staff grouping only (the wrapper's spacing-based regrouping is off)
  nofix    the regrouping as before the grand-staff fix: regrouped systems get no grand staffs
"""
import sys

variant, here = sys.argv[1], sys.argv[2]
sys.path.insert(0, here)
import homr_run as w  # noqa: E402

if variant == "nogroup":
    w.hm.find_braces_brackets_and_grand_staff_lines = w._original_grouping
elif variant == "nofix":
    w._create_grandstaffs = lambda multi_staffs, braces: multi_staffs
else:
    sys.exit(f"unknown variant {variant}")
sys.argv = [w.__file__] + sys.argv[3:]
sys.exit(w.main())
