# App candidates before / after the homr 0.7.1 upgrade

Before = `bench/results/baseline/` (app on homr 0.7.0, old wrapper). After = this folder
(app rebuilt 2026-11-15 on homr 0.7.1 with the adapted wrapper incl. grand-staff fix;
homr_raw runs 12:22:23-12:22:55, after the build finished 12:22:03).
Combined note F1, failures = 0. `app_auto` equals `homr_raw` (homr never failed).
The Audiveris fallback is unchanged (still the 300 dpi cleaned TIFF).

| candidate | clean (6) | synthetic photo (9) | real photo (3) |
|---|---|---|---|
| homr_raw / app_auto before | 0.986 | 0.973 | 0.710 |
| homr_raw / app_auto after  | 0.994 | 0.951 | 0.991 |
| audiveris_clean (unchanged) | 0.909 | 0.365 | 0.420 |

Items that moved by more than 0.05 (homr_raw):
- clara_trio__scanheavy 0.981 -> 0.621 (4 -> 2 staves, 3 -> 1 parts). Same result as stock 0.7.1:
  0.7.1 detects a spurious narrow staff above the first system, and the staff spacing
  is too ambiguous for the wrapper's regrouping to step in.
- smp_mister-gallagher-and-mister-shean-p1__photo 0.667 -> 0.981 (2 -> 3 staves)
- smp_taint-so-honey-taint-so-p1__photo 0.546 -> 0.998 (2 -> 3 staves)
- smp_taint-so-honey-taint-so-p3__photo 0.917 -> 0.993
- schoenberg19__scan 0.899 -> 0.993

`--fail-on-regression`: 0 regressions (it counts only candidate-mean drops > 0.03; synthetic
is -0.022). The per-item drop above is listed in summary.md but not counted.

## Wrapper variants on homr 0.7.1 (per item)

`homr_wrap_nogroup` = wrapper with regrouping off; `homr_wrap_nofix` = old regrouping without
grand-staff merge; `homr071_raw` = stock CLI. s = staves pred/gt, p = parts, o = output files.

```
item                                                     before_homr_raw                homr_raw         homr_wrap_nofix       homr_wrap_nogroup             homr071_raw
clara_trio__clean                                 0.981     s4/4 p3/3 o1  0.970     s4/4 p3/3 o1  0.970     s4/4 p3/3 o1  0.970     s4/4 p3/3 o1  0.970     s4/4 p3/3 o1
clara_trio__scan                                  0.976     s4/4 p3/3 o1  0.951     s4/4 p3/3 o1  0.951     s4/4 p3/3 o1  0.951     s4/4 p3/3 o1  0.951     s4/4 p3/3 o1
clara_trio__scanheavy                             0.981     s4/4 p3/3 o1  0.621     s2/4 p1/3 o1  0.621     s2/4 p1/3 o1  0.621     s2/4 p1/3 o1  0.621     s2/4 p1/3 o1
lindenbaum__clean                                 0.975     s3/3 p2/2 o1  1.000     s3/3 p2/2 o1  1.000     s3/3 p2/2 o1  1.000     s3/3 p2/2 o1  1.000     s3/3 p2/2 o1
lindenbaum__scan                                  0.975     s3/3 p2/2 o1  1.000     s3/3 p2/2 o1  1.000     s3/3 p3/2 o1  1.000     s3/3 p2/2 o1  1.000     s3/3 p2/2 o1
maple_leaf__clean                                 0.960     s2/2 p1/1 o1  0.996     s2/2 p1/1 o1  0.996     s2/2 p1/1 o1  0.996     s2/2 p1/1 o1  0.996     s2/2 p1/1 o1
maple_leaf__scan                                  0.958     s2/2 p1/1 o1  0.996     s2/2 p1/1 o1  0.996     s2/2 p1/1 o1  0.996     s2/2 p1/1 o1  0.996     s2/2 p1/1 o1
maple_leaf__scanheavy                             0.966     s2/2 p1/1 o1  0.996     s2/2 p1/1 o1  0.996     s2/2 p1/1 o1  0.996     s2/2 p1/1 o1  0.996     s2/2 p1/1 o1
mozart_k545__clean                                1.000     s2/2 p1/1 o1  1.000     s2/2 p1/1 o1  1.000     s2/2 p1/1 o1  1.000     s2/2 p1/1 o1  1.000     s2/2 p1/1 o1
mozart_k545__scan                                 1.000     s2/2 p1/1 o1  1.000     s2/2 p1/1 o1  1.000     s2/2 p1/1 o1  1.000     s2/2 p1/1 o1  1.000     s2/2 p1/1 o1
oneill_tune__clean                                1.000     s1/1 p1/1 o1  1.000     s1/1 p1/1 o1  1.000     s1/1 p1/1 o1  1.000     s1/1 p1/1 o1  1.000     s1/1 p1/1 o1
oneill_tune__scan                                 1.000     s1/1 p1/1 o1  1.000     s1/1 p1/1 o1  1.000     s1/1 p1/1 o1  1.000     s1/1 p1/1 o1  1.000     s1/1 p1/1 o1
oneill_tune__scanheavy                            1.000     s1/1 p1/1 o1  1.000     s1/1 p1/1 o1  1.000     s1/1 p1/1 o1  1.000     s1/1 p1/1 o1  1.000     s1/1 p1/1 o1
realscan_p1__photo                                  n/a         s/ p/ o1    n/a         s/ p/ o1    n/a         s/ p/ o1    n/a         s/ p/ o1    n/a         s/ p/ o1
schoenberg19__clean                               1.000     s2/2 p1/1 o1  1.000     s2/2 p1/1 o1  1.000     s2/2 p1/1 o1  1.000     s2/2 p1/1 o1  1.000     s2/2 p1/1 o1
schoenberg19__scan                                0.899     s2/2 p1/1 o1  0.993     s2/2 p1/1 o1  0.993     s2/2 p1/1 o1  0.993     s2/2 p1/1 o1  0.993     s2/2 p1/1 o1
smp_mister-gallagher-and-mister-shean-p1__photo   0.667     s2/3 p1/3 o1  0.981     s3/3 p2/3 o1  0.981     s3/3 p2/3 o1  0.981     s3/3 p2/3 o1  0.981     s3/3 p2/3 o1
smp_taint-so-honey-taint-so-p1__photo             0.546     s2/3 p1/3 o1  0.998     s3/3 p2/3 o1  0.998     s3/3 p2/3 o1  0.998     s3/3 p2/3 o1  0.998     s3/3 p2/3 o1
smp_taint-so-honey-taint-so-p3__photo             0.917     s3/3 p2/3 o1  0.993     s3/3 p2/3 o1  0.993     s3/3 p2/3 o1  0.993     s3/3 p2/3 o1  0.993     s3/3 p2/3 o1
MEAN clean                                                     0.986 n=6               0.994 n=6               0.994 n=6               0.994 n=6               0.994 n=6
MEAN synthetic                                                 0.973 n=9               0.951 n=9               0.951 n=9               0.951 n=9               0.951 n=9
MEAN real                                                      0.710 n=3               0.991 n=3               0.991 n=3               0.991 n=3               0.991 n=3
```
