# OMR benchmark summary

Generated 2026-11-15 12:28 by `bench/run.sh`. Raw rows: `results/results.csv`.

## Dataset

| item | kind | variant | source |
|---|---|---|---|
| oneill_tune__clean | solo single staff (fiddle tune, treble clef) | clean | music21 corpus: oneills1850/0001-0050.abc #3 (complete) |
| oneill_tune__scan | solo single staff (fiddle tune, treble clef) | scan | music21 corpus: oneills1850/0001-0050.abc #3 (complete) |
| oneill_tune__scanheavy | solo single staff (fiddle tune, treble clef) | scanheavy | music21 corpus: oneills1850/0001-0050.abc #3 (complete) |
| mozart_k545__clean | piano grand staff | clean | music21 corpus: mozart/k545 mm.1-8 |
| mozart_k545__scan | piano grand staff | scan | music21 corpus: mozart/k545 mm.1-8 |
| clara_trio__clean | ensemble: violin + cello over piano (4 staves) | clean | music21 corpus: schumann_clara/opus17 mm.9-15 |
| clara_trio__scan | ensemble: violin + cello over piano (4 staves) | scan | music21 corpus: schumann_clara/opus17 mm.9-15 |
| clara_trio__scanheavy | ensemble: violin + cello over piano (4 staves) | scanheavy | music21 corpus: schumann_clara/opus17 mm.9-15 |
| lindenbaum__clean | voice + piano, triplet tuplets | clean | music21 corpus: schubert/Lindenbaum.xml mm.3-10 |
| lindenbaum__scan | voice + piano, triplet tuplets | scan | music21 corpus: schubert/Lindenbaum.xml mm.3-10 |
| maple_leaf__clean | piano, key change (4->5 flats at m.51) + many accidentals | clean | music21 corpus: joplin/maple_leaf_rag.mxl mm.47-56 |
| maple_leaf__scan | piano, key change (4->5 flats at m.51) + many accidentals | scan | music21 corpus: joplin/maple_leaf_rag.mxl mm.47-56 |
| maple_leaf__scanheavy | piano, key change (4->5 flats at m.51) + many accidentals | scanheavy | music21 corpus: joplin/maple_leaf_rag.mxl mm.47-56 |
| schoenberg19__clean | piano, atonal: dense accidentals | clean | music21 corpus: schoenberg/opus19/movement2.mxl (complete) |
| schoenberg19__scan | piano, atonal: dense accidentals | scan | music21 corpus: schoenberg/opus19/movement2.mxl (complete) |
| smp_mister-gallagher-and-mister-shean-p1__photo | REAL phone photo, voice + piano (3 staves) | realphoto | liebharc/sheet-music-photos (github.com/liebharc/sheet-music-photos) scans/own-mister-gallagher-and-mister-shean-p1: photos/01.jpg + verified page.musicxml |
| smp_taint-so-honey-taint-so-p1__photo | REAL phone photo, voice + piano (3 staves) | realphoto | liebharc/sheet-music-photos (github.com/liebharc/sheet-music-photos) scans/own-taint-so-honey-taint-so-p1: photos/01.jpg + verified page.musicxml |
| smp_taint-so-honey-taint-so-p3__photo | REAL phone photo, voice + piano (3 staves) | realphoto | liebharc/sheet-music-photos (github.com/liebharc/sheet-music-photos) scans/own-taint-so-honey-taint-so-p3: photos/01.jpg + verified page.musicxml |
| realscan_p1__photo | real phone photo (2 staves, no ground truth) | realphoto | project file |

Licences and degradation parameters: `dataset/manifest.json`.

## Metric sanity checks

| piece | GT vs GT: F1 / SER / OMR-NED | GT vs MuseScore round trip: F1 / pitch / rhythm / SER / OMR-NED |
|---|---|---|
| clara_trio | 1.000 / 0.000 / 0.000 | 1.000 / 1.000 / 1.000 / 0.000 / 0.000 |
| lindenbaum | 1.000 / 0.000 / 0.000 | 1.000 / 1.000 / 1.000 / 0.000 / 0.000 |
| maple_leaf | 1.000 / 0.000 / 0.000 | 1.000 / 1.000 / 1.000 / 0.000 / 0.000 |
| mozart_k545 | 1.000 / 0.000 / 0.000 | 1.000 / 1.000 / 1.000 / 0.000 / 0.000 |
| oneill_tune | 1.000 / 0.000 / 0.000 | 1.000 / 1.000 / 1.000 / 0.000 / 0.000 |
| schoenberg19 | 1.000 / 0.000 / 0.000 | 1.000 / 1.000 / 1.000 / 0.000 / 0.000 |
| smp_mister-gallagher-and-mister-shean-p1 | 1.000 / 0.000 / 0.000 | 1.000 / 1.000 / 1.000 / 0.000 / 0.008 |
| smp_taint-so-honey-taint-so-p1 | 1.000 / 0.000 / 0.000 | 1.000 / 1.000 / 1.000 / 0.000 / 0.006 |
| smp_taint-so-honey-taint-so-p3 | 1.000 / 0.000 / 0.000 | 1.000 / 1.000 / 1.000 / 0.000 / 0.001 |

Mean: self F1 1.0000; round-trip F1 1.0000 (min 1.0000); round-trip OMR-NED 0.0017.

## Results by candidate

Combined = note-level F1 on (pitch, duration) tokens, LCS-aligned per staff; failures count as 0 (error rates as 1). Mean ± sd across items. OMR-NED: musicdiff, lower is better.

### clean

| candidate | n | fail | combined F1 | pitch F1 | rhythm F1 | SER | OMR-NED | OMR-NED notes | bad meas. % | staves ok | parts ok | 1 file | median s/page |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| homr_wrap_nogroup | 6 | 0 | 0.994 ± 0.01 | 0.998 | 0.994 | 0.009 | 0.174 | 0.031 | 7.9 | 6/6 | 6/6 | 6/6 | 4.3 |
| homr_wrap_nofix | 6 | 0 | 0.994 ± 0.01 | 0.998 | 0.994 | 0.009 | 0.174 | 0.031 | 7.9 | 6/6 | 6/6 | 6/6 | 4.2 |
| homr_raw | 6 | 0 | 0.994 ± 0.01 | 0.998 | 0.994 | 0.009 | 0.174 | 0.031 | 7.9 | 6/6 | 6/6 | 6/6 | 4.0 |
| homr071_raw | 6 | 0 | 0.994 ± 0.01 | 0.998 | 0.994 | 0.009 | 0.174 | 0.031 | 7.9 | 6/6 | 6/6 | 6/6 | 4.3 |
| app_auto | 6 | 0 | 0.994 ± 0.01 | 0.998 | 0.994 | 0.009 | 0.174 | 0.031 | 7.9 | 6/6 | 6/6 | 6/6 | 4.0 |
| homr_raw_400 | 6 | 0 | 0.994 ± 0.01 | 0.997 | 0.995 | 0.010 | 0.173 | 0.030 | 7.9 | 6/6 | 6/6 | 6/6 | 4.6 |
| homr_raw_200 | 6 | 0 | 0.993 ± 0.01 | 0.999 | 0.993 | 0.011 | 0.174 | 0.031 | 7.9 | 6/6 | 6/6 | 6/6 | 3.7 |
| copisteria_raw | 6 | 0 | 0.967 ± 0.05 | 0.978 | 0.980 | 0.053 | 0.076 | 0.044 | 4.8 | 6/6 | 6/6 | 6/6 | 7.9 |
| homr_clean | 6 | 0 | 0.966 ± 0.07 | 0.982 | 0.967 | 0.052 | 0.191 | 0.051 | 9.7 | 6/6 | 6/6 | 6/6 | 8.0 |
| audiveris_raw | 6 | 0 | 0.911 ± 0.17 | 0.907 | 0.970 | 0.108 | 0.122 | 0.102 | 10.7 | 6/6 | 6/6 | 6/6 | 6.3 |
| audiveris_clean | 6 | 0 | 0.909 ± 0.18 | 0.901 | 0.959 | 0.114 | 0.123 | 0.102 | 13.1 | 6/6 | 6/6 | 6/6 | 13.3 |
| audiveris_clean_400 | 6 | 0 | 0.908 ± 0.18 | 0.900 | 0.971 | 0.114 | 0.121 | 0.100 | 12.3 | 6/6 | 6/6 | 6/6 | 21.4 |
| oemer_raw | 6 | 0 | 0.471 ± 0.25 | 0.660 | 0.646 | 0.635 | 0.655 | 0.589 | 100.0 | 4/6 | 4/6 | 6/6 | 193.1 |

Paired comparison of **homr_wrap_nogroup** against each other candidate (combined F1 per item):

- vs homr_wrap_nofix: mean diff +0.000 (sd 0.000, n=6); wins/losses 0/0; sign-test p=1.00
- vs homr_raw: mean diff +0.000 (sd 0.000, n=6); wins/losses 0/0; sign-test p=1.00
- vs homr071_raw: mean diff +0.000 (sd 0.000, n=6); wins/losses 0/0; sign-test p=1.00
- vs app_auto: mean diff +0.000 (sd 0.000, n=6); wins/losses 0/0; sign-test p=1.00
- vs homr_raw_400: mean diff +0.001 (sd 0.003, n=6); wins/losses 1/0; sign-test p=1.00
- vs homr_raw_200: mean diff +0.001 (sd 0.002, n=6); wins/losses 1/0; sign-test p=1.00
- vs copisteria_raw: mean diff +0.027 (sd 0.036, n=6); wins/losses 4/0; sign-test p=0.12
- vs homr_clean: mean diff +0.028 (sd 0.072, n=6); wins/losses 1/1; sign-test p=1.00
- vs audiveris_raw: mean diff +0.083 (sd 0.176, n=6); wins/losses 3/0; sign-test p=0.25
- vs audiveris_clean: mean diff +0.085 (sd 0.180, n=6); wins/losses 3/0; sign-test p=0.25
- vs audiveris_clean_400: mean diff +0.086 (sd 0.177, n=6); wins/losses 4/0; sign-test p=0.12
- vs oemer_raw: mean diff +0.524 (sd 0.241, n=6); wins/losses 6/0; sign-test p=0.03

### synthetic phone photo

| candidate | n | fail | combined F1 | pitch F1 | rhythm F1 | SER | OMR-NED | OMR-NED notes | bad meas. % | staves ok | parts ok | 1 file | median s/page |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| homr_raw_400 | 9 | 0 | 0.989 ± 0.02 | 0.999 | 0.990 | 0.019 | 0.177 | 0.027 | 8.2 | 9/9 | 9/9 | 9/9 | 4.6 |
| homr_clean | 9 | 0 | 0.986 ± 0.02 | 0.994 | 0.986 | 0.026 | 0.177 | 0.031 | 9.9 | 9/9 | 9/9 | 9/9 | 7.4 |
| homr_raw_200 | 9 | 0 | 0.965 ± 0.07 | 0.969 | 0.983 | 0.048 | 0.196 | 0.055 | 8.9 | 9/9 | 9/9 | 9/9 | 4.1 |
| homr_wrap_nogroup | 9 | 0 | 0.951 ± 0.12 | 0.977 | 0.952 | 0.098 | 0.234 | 0.100 | 13.6 | 8/9 | 8/9 | 9/9 | 4.4 |
| homr_wrap_nofix | 9 | 0 | 0.951 ± 0.12 | 0.977 | 0.952 | 0.098 | 0.235 | 0.100 | 13.6 | 8/9 | 7/9 | 9/9 | 4.7 |
| homr_raw | 9 | 0 | 0.951 ± 0.12 | 0.977 | 0.952 | 0.098 | 0.234 | 0.100 | 13.6 | 8/9 | 8/9 | 9/9 | 3.9 |
| homr071_raw | 9 | 0 | 0.951 ± 0.12 | 0.977 | 0.952 | 0.098 | 0.234 | 0.100 | 13.6 | 8/9 | 8/9 | 9/9 | 4.7 |
| app_auto | 9 | 0 | 0.951 ± 0.12 | 0.977 | 0.952 | 0.098 | 0.234 | 0.100 | 13.6 | 8/9 | 8/9 | 9/9 | 3.9 |
| copisteria_raw | 9 | 0 | 0.762 ± 0.29 | 0.786 | 0.793 | 0.356 | 0.312 | 0.285 | 11.4 | 6/9 | 6/9 | 9/9 | 7.3 |
| audiveris_raw | 9 | 1 | 0.621 ± 0.31 | 0.734 | 0.629 | 0.471 | 0.463 | 0.455 | 43.6 | 7/8 | 6/8 | 7/8 | 4.4 |
| audiveris_clean_400 | 9 | 0 | 0.619 ± 0.24 | 0.761 | 0.664 | 0.500 | 0.565 | 0.557 | 57.9 | 6/9 | 7/9 | 7/9 | 14.5 |
| oemer_raw | 9 | 1 | 0.430 ± 0.25 | 0.526 | 0.631 | 0.665 | 0.854 | 0.828 | 100.0 | 6/8 | 6/8 | 8/8 | 178.1 |
| audiveris_clean | 9 | 2 | 0.365 ± 0.26 | 0.524 | 0.396 | 0.715 | 0.718 | 0.717 | 59.9 | 6/7 | 5/7 | 5/7 | 9.2 |

Paired comparison of **homr_raw_400** against each other candidate (combined F1 per item):

- vs homr_clean: mean diff +0.003 (sd 0.018, n=9); wins/losses 1/2; sign-test p=1.00
- vs homr_raw_200: mean diff +0.024 (sd 0.071, n=9); wins/losses 2/0; sign-test p=0.50
- vs homr_wrap_nogroup: mean diff +0.038 (sd 0.112, n=9); wins/losses 2/0; sign-test p=0.50
- vs homr_wrap_nofix: mean diff +0.038 (sd 0.112, n=9); wins/losses 2/0; sign-test p=0.50
- vs homr_raw: mean diff +0.038 (sd 0.112, n=9); wins/losses 2/0; sign-test p=0.50
- vs homr071_raw: mean diff +0.038 (sd 0.112, n=9); wins/losses 2/0; sign-test p=0.50
- vs app_auto: mean diff +0.038 (sd 0.112, n=9); wins/losses 2/0; sign-test p=0.50
- vs copisteria_raw: mean diff +0.227 (sd 0.288, n=9); wins/losses 9/0; sign-test p=0.00
- vs audiveris_raw: mean diff +0.368 (sd 0.310, n=9); wins/losses 9/0; sign-test p=0.00
- vs audiveris_clean_400: mean diff +0.370 (sd 0.244, n=9); wins/losses 9/0; sign-test p=0.00
- vs oemer_raw: mean diff +0.559 (sd 0.239, n=9); wins/losses 9/0; sign-test p=0.00
- vs audiveris_clean: mean diff +0.624 (sd 0.263, n=9); wins/losses 9/0; sign-test p=0.00

### real phone photo

| candidate | n | fail | combined F1 | pitch F1 | rhythm F1 | SER | OMR-NED | OMR-NED notes | bad meas. % | staves ok | parts ok | 1 file | median s/page |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| homr_raw_400 | 3 | 0 | 0.992 ± 0.01 | 0.999 | 0.992 | 0.012 | 0.121 | 0.036 | 1.8 | 3/3 | 0/3 | 3/3 | 6.8 |
| homr_wrap_nogroup | 3 | 0 | 0.991 ± 0.01 | 0.999 | 0.991 | 0.013 | 0.122 | 0.037 | 2.3 | 3/3 | 0/3 | 3/3 | 6.7 |
| homr_wrap_nofix | 3 | 0 | 0.991 ± 0.01 | 0.999 | 0.991 | 0.013 | 0.122 | 0.037 | 2.3 | 3/3 | 0/3 | 3/3 | 7.1 |
| homr_raw | 3 | 0 | 0.991 ± 0.01 | 0.999 | 0.991 | 0.013 | 0.122 | 0.037 | 2.3 | 3/3 | 0/3 | 3/3 | 7.7 |
| homr071_raw | 3 | 0 | 0.991 ± 0.01 | 0.999 | 0.991 | 0.013 | 0.122 | 0.037 | 2.3 | 3/3 | 0/3 | 3/3 | 6.7 |
| app_auto | 3 | 0 | 0.991 ± 0.01 | 0.999 | 0.991 | 0.013 | 0.122 | 0.037 | 2.3 | 3/3 | 0/3 | 3/3 | 7.7 |
| homr_raw_200 | 3 | 0 | 0.990 ± 0.01 | 0.995 | 0.993 | 0.014 | 0.122 | 0.037 | 2.3 | 3/3 | 0/3 | 3/3 | 7.6 |
| homr_clean | 3 | 0 | 0.989 ± 0.01 | 0.998 | 0.989 | 0.016 | 0.128 | 0.042 | 2.9 | 3/3 | 0/3 | 3/3 | 8.7 |
| copisteria_raw | 3 | 0 | 0.836 ± 0.23 | 0.861 | 0.884 | 0.263 | 0.487 | 0.443 | 26.9 | 1/3 | 1/3 | 3/3 | 6.8 |
| audiveris_raw | 3 | 1 | 0.573 ± 0.50 | 0.602 | 0.605 | 0.458 | 0.549 | 0.427 | 57.8 | 2/2 | 0/2 | 2/2 | 5.8 |
| audiveris_clean_400 | 3 | 0 | 0.522 ± 0.23 | 0.592 | 0.653 | 0.648 | 0.548 | 0.519 | 26.2 | 2/3 | 0/3 | 3/3 | 13.2 |
| audiveris_clean | 3 | 1 | 0.420 ± 0.37 | 0.474 | 0.523 | 0.684 | 0.651 | 0.617 | 60.8 | 2/2 | 0/2 | 2/2 | 8.4 |
| oemer_raw | 3 | 2 | 0.120 ± 0.21 | 0.159 | 0.189 | 1.000 | 0.971 | 0.975 | 100.0 | 0/1 | 0/1 | 1/1 | 203.3 |

Paired comparison of **homr_raw_400** against each other candidate (combined F1 per item):

- vs homr_wrap_nogroup: mean diff +0.001 (sd 0.002, n=3); wins/losses 0/0; sign-test p=1.00
- vs homr_wrap_nofix: mean diff +0.001 (sd 0.002, n=3); wins/losses 0/0; sign-test p=1.00
- vs homr_raw: mean diff +0.001 (sd 0.002, n=3); wins/losses 0/0; sign-test p=1.00
- vs homr071_raw: mean diff +0.001 (sd 0.002, n=3); wins/losses 0/0; sign-test p=1.00
- vs app_auto: mean diff +0.001 (sd 0.002, n=3); wins/losses 0/0; sign-test p=1.00
- vs homr_raw_200: mean diff +0.002 (sd 0.011, n=3); wins/losses 1/1; sign-test p=1.00
- vs homr_clean: mean diff +0.003 (sd 0.005, n=3); wins/losses 1/0; sign-test p=1.00
- vs copisteria_raw: mean diff +0.155 (sd 0.226, n=3); wins/losses 3/0; sign-test p=0.25
- vs audiveris_raw: mean diff +0.419 (sd 0.490, n=3); wins/losses 3/0; sign-test p=0.25
- vs audiveris_clean_400: mean diff +0.469 (sd 0.229, n=3); wins/losses 3/0; sign-test p=0.25
- vs audiveris_clean: mean diff +0.571 (sd 0.361, n=3); wins/losses 3/0; sign-test p=0.25
- vs oemer_raw: mean diff +0.872 (sd 0.206, n=3); wins/losses 3/0; sign-test p=0.25

### all scan-like (synthetic + real)

| candidate | n | fail | combined F1 | pitch F1 | rhythm F1 | SER | OMR-NED | OMR-NED notes | bad meas. % | staves ok | parts ok | 1 file | median s/page |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| homr_raw_400 | 12 | 0 | 0.990 ± 0.02 | 0.999 | 0.990 | 0.017 | 0.163 | 0.029 | 5.2 | 12/12 | 9/12 | 12/12 | 5.0 |
| homr_clean | 12 | 0 | 0.987 ± 0.02 | 0.995 | 0.987 | 0.023 | 0.165 | 0.034 | 6.6 | 12/12 | 9/12 | 12/12 | 7.6 |
| homr_raw_200 | 12 | 0 | 0.971 ± 0.06 | 0.976 | 0.985 | 0.040 | 0.177 | 0.050 | 5.8 | 12/12 | 9/12 | 12/12 | 4.5 |
| homr_wrap_nogroup | 12 | 0 | 0.961 ± 0.11 | 0.982 | 0.962 | 0.077 | 0.206 | 0.085 | 8.5 | 11/12 | 8/12 | 12/12 | 5.0 |
| homr_wrap_nofix | 12 | 0 | 0.961 ± 0.11 | 0.982 | 0.962 | 0.077 | 0.207 | 0.085 | 8.5 | 11/12 | 7/12 | 12/12 | 4.8 |
| homr_raw | 12 | 0 | 0.961 ± 0.11 | 0.982 | 0.962 | 0.077 | 0.206 | 0.085 | 8.5 | 11/12 | 8/12 | 12/12 | 4.2 |
| homr071_raw | 12 | 0 | 0.961 ± 0.11 | 0.982 | 0.962 | 0.077 | 0.206 | 0.085 | 8.5 | 11/12 | 8/12 | 12/12 | 4.9 |
| app_auto | 12 | 0 | 0.961 ± 0.11 | 0.982 | 0.962 | 0.077 | 0.206 | 0.085 | 8.5 | 11/12 | 8/12 | 12/12 | 4.2 |
| copisteria_raw | 12 | 0 | 0.781 ± 0.27 | 0.804 | 0.816 | 0.333 | 0.356 | 0.325 | 19.3 | 7/12 | 7/12 | 12/12 | 7.0 |
| audiveris_raw | 12 | 2 | 0.609 ± 0.34 | 0.701 | 0.623 | 0.468 | 0.484 | 0.448 | 49.1 | 9/10 | 6/10 | 9/10 | 4.5 |
| audiveris_clean_400 | 12 | 0 | 0.595 ± 0.23 | 0.719 | 0.661 | 0.537 | 0.561 | 0.547 | 44.7 | 8/12 | 7/12 | 10/12 | 14.5 |
| audiveris_clean | 12 | 3 | 0.379 ± 0.27 | 0.511 | 0.428 | 0.707 | 0.701 | 0.692 | 60.2 | 8/9 | 5/9 | 7/9 | 9.1 |
| oemer_raw | 12 | 3 | 0.352 ± 0.27 | 0.434 | 0.520 | 0.749 | 0.883 | 0.865 | 100.0 | 6/9 | 6/9 | 9/9 | 184.6 |

Paired comparison of **homr_raw_400** against each other candidate (combined F1 per item):

- vs homr_clean: mean diff +0.003 (sd 0.016, n=12); wins/losses 2/2; sign-test p=1.00
- vs homr_raw_200: mean diff +0.019 (sd 0.062, n=12); wins/losses 3/1; sign-test p=0.62
- vs homr_wrap_nogroup: mean diff +0.029 (sd 0.097, n=12); wins/losses 2/0; sign-test p=0.50
- vs homr_wrap_nofix: mean diff +0.029 (sd 0.097, n=12); wins/losses 2/0; sign-test p=0.50
- vs homr_raw: mean diff +0.029 (sd 0.097, n=12); wins/losses 2/0; sign-test p=0.50
- vs homr071_raw: mean diff +0.029 (sd 0.097, n=12); wins/losses 2/0; sign-test p=0.50
- vs app_auto: mean diff +0.029 (sd 0.097, n=12); wins/losses 2/0; sign-test p=0.50
- vs copisteria_raw: mean diff +0.209 (sd 0.266, n=12); wins/losses 12/0; sign-test p=0.00
- vs audiveris_raw: mean diff +0.381 (sd 0.338, n=12); wins/losses 12/0; sign-test p=0.00
- vs audiveris_clean_400: mean diff +0.395 (sd 0.234, n=12); wins/losses 12/0; sign-test p=0.00
- vs audiveris_clean: mean diff +0.611 (sd 0.273, n=12); wins/losses 12/0; sign-test p=0.00
- vs oemer_raw: mean diff +0.637 (sd 0.263, n=12); wins/losses 12/0; sign-test p=0.00

### all

| candidate | n | fail | combined F1 | pitch F1 | rhythm F1 | SER | OMR-NED | OMR-NED notes | bad meas. % | staves ok | parts ok | 1 file | median s/page |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| homr_raw_400 | 18 | 0 | 0.991 ± 0.01 | 0.998 | 0.992 | 0.015 | 0.166 | 0.030 | 5.9 | 18/18 | 15/18 | 18/18 | 4.8 |
| homr_clean | 18 | 0 | 0.980 ± 0.04 | 0.991 | 0.980 | 0.033 | 0.174 | 0.040 | 7.4 | 18/18 | 15/18 | 18/18 | 7.6 |
| homr_raw_200 | 18 | 0 | 0.978 ± 0.05 | 0.983 | 0.988 | 0.030 | 0.176 | 0.044 | 6.3 | 18/18 | 15/18 | 18/18 | 4.1 |
| homr_wrap_nogroup | 18 | 0 | 0.972 ± 0.09 | 0.988 | 0.973 | 0.054 | 0.195 | 0.067 | 8.3 | 17/18 | 14/18 | 18/18 | 4.9 |
| homr_wrap_nofix | 18 | 0 | 0.972 ± 0.09 | 0.988 | 0.973 | 0.054 | 0.196 | 0.067 | 8.3 | 17/18 | 13/18 | 18/18 | 4.8 |
| homr_raw | 18 | 0 | 0.972 ± 0.09 | 0.988 | 0.973 | 0.054 | 0.195 | 0.067 | 8.3 | 17/18 | 14/18 | 18/18 | 4.2 |
| homr071_raw | 18 | 0 | 0.972 ± 0.09 | 0.988 | 0.973 | 0.054 | 0.195 | 0.067 | 8.3 | 17/18 | 14/18 | 18/18 | 4.8 |
| app_auto | 18 | 0 | 0.972 ± 0.09 | 0.988 | 0.973 | 0.054 | 0.195 | 0.067 | 8.3 | 17/18 | 14/18 | 18/18 | 4.2 |
| copisteria_raw | 18 | 0 | 0.843 ± 0.23 | 0.862 | 0.870 | 0.239 | 0.263 | 0.231 | 16.3 | 13/18 | 13/18 | 18/18 | 7.2 |
| audiveris_raw | 18 | 2 | 0.710 ± 0.32 | 0.769 | 0.739 | 0.348 | 0.364 | 0.333 | 37.0 | 15/16 | 12/16 | 15/16 | 4.9 |
| audiveris_clean_400 | 18 | 0 | 0.699 ± 0.26 | 0.779 | 0.764 | 0.396 | 0.414 | 0.398 | 37.3 | 14/18 | 13/18 | 16/18 | 15.1 |
| audiveris_clean | 18 | 3 | 0.556 ± 0.35 | 0.641 | 0.605 | 0.510 | 0.508 | 0.495 | 45.3 | 14/15 | 11/15 | 13/15 | 10.1 |
| oemer_raw | 18 | 3 | 0.392 ± 0.26 | 0.509 | 0.562 | 0.711 | 0.807 | 0.773 | 100.0 | 10/15 | 10/15 | 15/15 | 188.3 |

Paired comparison of **homr_raw_400** against each other candidate (combined F1 per item):

- vs homr_clean: mean diff +0.011 (sd 0.041, n=18); wins/losses 3/2; sign-test p=1.00
- vs homr_raw_200: mean diff +0.013 (sd 0.050, n=18); wins/losses 4/2; sign-test p=0.69
- vs homr_wrap_nogroup: mean diff +0.019 (sd 0.079, n=18); wins/losses 2/1; sign-test p=1.00
- vs homr_wrap_nofix: mean diff +0.019 (sd 0.079, n=18); wins/losses 2/1; sign-test p=1.00
- vs homr_raw: mean diff +0.019 (sd 0.079, n=18); wins/losses 2/1; sign-test p=1.00
- vs homr071_raw: mean diff +0.019 (sd 0.079, n=18); wins/losses 2/1; sign-test p=1.00
- vs app_auto: mean diff +0.019 (sd 0.079, n=18); wins/losses 2/1; sign-test p=1.00
- vs copisteria_raw: mean diff +0.148 (sd 0.232, n=18); wins/losses 16/0; sign-test p=0.00
- vs audiveris_raw: mean diff +0.281 (sd 0.322, n=18); wins/losses 15/0; sign-test p=0.00
- vs audiveris_clean_400: mean diff +0.292 (sd 0.259, n=18); wins/losses 16/0; sign-test p=0.00
- vs audiveris_clean: mean diff +0.435 (sd 0.350, n=18); wins/losses 15/0; sign-test p=0.00
- vs oemer_raw: mean diff +0.599 (sd 0.255, n=18); wins/losses 18/0; sign-test p=0.00

## Combined F1 per item

| item | homr_raw | homr_clean | audiveris_clean | audiveris_raw | homr_raw_200 | homr_raw_400 | audiveris_clean_400 | homr071_raw | copisteria_raw | oemer_raw | homr_wrap_nogroup | homr_wrap_nofix | app_auto |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| oneill_tune__clean | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.991 | 1.000 | 0.981 | 0.673 | 1.000 | 1.000 | 1.000 |
| oneill_tune__scan | 1.000 | 1.000 | 0.585 | 0.734 | 1.000 | 1.000 | 0.683 | 1.000 | 0.991 | 0.553 | 1.000 | 1.000 | 1.000 |
| oneill_tune__scanheavy | 1.000 | 1.000 | 0.472 | 0.663 | 1.000 | 1.000 | 0.574 | 1.000 | 0.240 | 0.546 | 1.000 | 1.000 | 1.000 |
| mozart_k545__clean | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.992 | 0.815 | 1.000 | 1.000 | 1.000 |
| mozart_k545__scan | 1.000 | 1.000 | 0.235 | 0.530 | 1.000 | 1.000 | 0.351 | 1.000 | 0.362 | 0.780 | 1.000 | 1.000 | 1.000 |
| clara_trio__clean | 0.970 | 0.976 | 0.910 | 0.924 | 0.965 | 0.973 | 0.916 | 0.970 | 0.874 | 0.204 | 0.970 | 0.970 | 0.970 |
| clara_trio__scan | 0.951 | 0.970 | 0.684 | 0.825 | 0.954 | 0.960 | 0.898 | 0.951 | 0.877 | ERROR | 0.951 | 0.951 | 0.951 |
| clara_trio__scanheavy | 0.621 | 0.970 | 0.251 | 0.758 | 0.957 | 0.957 | 0.528 | 0.621 | 0.609 | 0.247 | 0.621 | 0.621 | 0.621 |
| lindenbaum__clean | 1.000 | 1.000 | 0.994 | 0.982 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.242 | 1.000 | 1.000 | 1.000 |
| lindenbaum__scan | 1.000 | 1.000 | 0.651 | 0.952 | 1.000 | 1.000 | 0.943 | 1.000 | 0.985 | 0.282 | 1.000 | 1.000 | 1.000 |
| maple_leaf__clean | 0.996 | 0.996 | 1.000 | 1.000 | 0.996 | 0.996 | 0.989 | 0.996 | 0.991 | 0.338 | 0.996 | 0.996 | 0.996 |
| maple_leaf__scan | 0.996 | 0.996 | 0.405 | 0.847 | 0.996 | 0.996 | 0.861 | 0.996 | 0.902 | 0.654 | 0.996 | 0.996 | 0.996 |
| maple_leaf__scanheavy | 0.996 | 0.996 | ERROR | 0.277 | 0.996 | 0.996 | 0.428 | 0.996 | 0.929 | 0.228 | 0.996 | 0.996 | 0.996 |
| schoenberg19__clean | 1.000 | 0.825 | 0.552 | 0.559 | 1.000 | 0.993 | 0.554 | 1.000 | 0.964 | 0.554 | 1.000 | 1.000 | 1.000 |
| schoenberg19__scan | 0.993 | 0.944 | ERROR | ERROR | 0.779 | 0.993 | 0.307 | 0.993 | 0.964 | 0.578 | 0.993 | 0.993 | 0.993 |
| smp_mister-gallagher-and-mister-shean-p1__photo | 0.981 | 0.975 | ERROR | ERROR | 0.992 | 0.984 | 0.309 | 0.981 | 0.568 | ERROR | 0.981 | 0.981 | 0.981 |
| smp_taint-so-honey-taint-so-p1__photo | 0.998 | 0.998 | 0.684 | 0.862 | 0.998 | 0.998 | 0.488 | 0.998 | 0.955 | ERROR | 0.998 | 0.998 | 0.998 |
| smp_taint-so-honey-taint-so-p3__photo | 0.993 | 0.993 | 0.577 | 0.857 | 0.979 | 0.993 | 0.770 | 0.993 | 0.986 | 0.359 | 0.993 | 0.993 | 0.993 |

## Real phone photo (no ground truth; smoke test only)

| candidate | status | seconds | outputs |
|---|---|---|---|
| homr_raw | ok  | 7.58 | 1 |
| homr_clean | ok  | 17.1 | 1 |
| audiveris_clean | ok  | 16.2 | 1 |
| audiveris_raw | ok  | 10.56 | 1 |
| homr_raw_200 | ok  | 8.34 | 1 |
| homr_raw_400 | ok  | 7.05 | 1 |
| audiveris_clean_400 | ok  | 37.18 | 1 |
| homr071_raw | ok  | 6.56 | 1 |
| copisteria_raw | ok  | 10.52 | 1 |
| oemer_raw | error oemer exited 1: build_system.py", line 732, in gen_measure
    mm.align_symbols( | 126.16 | 0 |
| homr_wrap_nogroup | ok  | 7.76 | 1 |
| homr_wrap_nofix | ok  | 7.63 | 1 |
| app_auto | ok  | 7.58 | 1 |

## Regression check against baseline

Baseline: `/Users/andres/Desktop/Projects/PDFtoMuseScore/bench/results/baseline/results.csv`; candidate-mean threshold 0.03, per-item threshold 0.1 (combined F1, failures = 0).

| candidate | subset | items | baseline | now | diff | flag |
|---|---|---|---|---|---|---|
| app_auto | clean | 6 | 0.986 | 0.994 | +0.008 |  |
| app_auto | synthetic phone photo | 9 | 0.973 | 0.951 | -0.022 |  |
| app_auto | real phone photo | 3 | 0.710 | 0.991 | +0.281 | improved |
| audiveris_clean | clean | 6 | 0.909 | 0.909 | +0.000 |  |
| audiveris_clean | synthetic phone photo | 9 | 0.365 | 0.365 | +0.000 |  |
| audiveris_clean | real phone photo | 3 | 0.420 | 0.420 | +0.000 |  |
| audiveris_clean_400 | clean | 6 | 0.908 | 0.908 | +0.000 |  |
| audiveris_clean_400 | synthetic phone photo | 9 | 0.619 | 0.619 | +0.000 |  |
| audiveris_clean_400 | real phone photo | 3 | 0.522 | 0.522 | +0.000 |  |
| audiveris_raw | clean | 6 | 0.911 | 0.911 | +0.000 |  |
| audiveris_raw | synthetic phone photo | 9 | 0.621 | 0.621 | +0.000 |  |
| audiveris_raw | real phone photo | 3 | 0.573 | 0.573 | +0.000 |  |
| copisteria_raw | clean | 6 | 0.967 | 0.967 | +0.000 |  |
| copisteria_raw | synthetic phone photo | 9 | 0.762 | 0.762 | +0.000 |  |
| copisteria_raw | real phone photo | 3 | 0.836 | 0.836 | +0.000 |  |
| homr071_raw | clean | 6 | 0.994 | 0.994 | +0.000 |  |
| homr071_raw | synthetic phone photo | 9 | 0.951 | 0.951 | +0.000 |  |
| homr071_raw | real phone photo | 3 | 0.991 | 0.991 | +0.000 |  |
| homr_clean | clean | 6 | 0.948 | 0.966 | +0.018 |  |
| homr_clean | synthetic phone photo | 9 | 0.891 | 0.986 | +0.095 | improved |
| homr_clean | real phone photo | 3 | 0.708 | 0.989 | +0.281 | improved |
| homr_raw | clean | 6 | 0.986 | 0.994 | +0.008 |  |
| homr_raw | synthetic phone photo | 9 | 0.973 | 0.951 | -0.022 |  |
| homr_raw | real phone photo | 3 | 0.710 | 0.991 | +0.281 | improved |
| homr_raw_200 | clean | 6 | 0.987 | 0.993 | +0.007 |  |
| homr_raw_200 | synthetic phone photo | 9 | 0.959 | 0.965 | +0.006 |  |
| homr_raw_200 | real phone photo | 3 | 0.709 | 0.990 | +0.281 | improved |
| homr_raw_400 | clean | 6 | 0.986 | 0.994 | +0.008 |  |
| homr_raw_400 | synthetic phone photo | 9 | 0.926 | 0.989 | +0.063 | improved |
| homr_raw_400 | real phone photo | 3 | 0.709 | 0.992 | +0.283 | improved |
| oemer_raw | clean | 6 | 0.471 | 0.471 | +0.000 |  |
| oemer_raw | synthetic phone photo | 9 | 0.430 | 0.430 | +0.000 |  |
| oemer_raw | real phone photo | 3 | 0.120 | 0.120 | +0.000 |  |

Per-item drops:
- homr_raw on clara_trio__scanheavy: 0.981 -> 0.621
- app_auto on clara_trio__scanheavy: 0.981 -> 0.621

## Notes

- Metric limitations: tokens ignore clefs, key/time signatures, ties, articulations, dynamics, lyrics, voice assignment and beaming except through their effect on pitch/duration; enharmonic spelling is ignored (MIDI pitch); LCS alignment is order-based, so a note recognised in the wrong measure but in the right sequence position still counts; staff matching is free (Hungarian), so swapped staff order is not penalised in F1 (it is in OMR-NED). Grace notes are excluded.
- OMR-NED (musicdiff) compares parts in order and counts everything (incl. dynamics, lyrics, slurs), so it penalises things these engines never output; `OMR-NED notes` restricts it to notes/rests. When an engine writes several files only the first is scored by OMR-NED.
- 'bad meas. %' = measures whose content length differs from the time signature, over all predicted staff-measures of successful runs; measures with no time signature at all count as bad (oemer writes none, hence 100%). Ground truths are not all 0: oneill_tune has 1 (pickup) and the Gallagher page 9; see bad_measures_gt in results.csv.
- Bias warning for the real-photo subset: per the dataset README, each verified page.musicxml started as homr's own reading of the clean scan and was then checked and corrected by a person. Notes should be right, but encoding choices (3 single-staff parts, voice layout, measure splitting) follow homr's conventions, which favours homr-family engines, most likely the newest one (homr 0.7.1).
- Runtimes are wall-clock per page including rasterising/cleaning, measured with several jobs in parallel; compare them only roughly.
- `app_auto` is derived, not run: homr_raw, falling back to audiveris_clean when homr fails (as convert.sh).
- Engines: homr 0.7.0 + src/homr_run.py and Audiveris 5.11.0 run from the built app bundle; `bench/pipeline/preprocess.js` is a copy of src/preprocess.js with an added `--dpi` option (identical at 300 dpi). homr 0.7.1 (stock CLI, no app wrapper), copisteria (copista-28m) and oemer 0.1.8 run from isolated envs in bench/envs/.
- Synthetic photos are a model of phone capture (rotation, perspective, shadow, blur, downscale, noise, JPEG); they are not real photos. The `real phone photo` subset (3 pages, liebharc/sheet-music-photos, CC0, human-verified transcriptions) is the only real-capture evidence, and is small. Its ground truth stores voice and piano as 3 single-staff parts, so 'parts ok' is not meaningful there.
- `realscan_p1__photo` (project test photo) has no ground truth: only success and runtime are reported.
