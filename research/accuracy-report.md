# Recognition accuracy: research report

Date: 2026-11-15. Scope: the PDF/image to MusicXML to .mscz pipeline in `src/`. Nothing in `src/`, `build/`, `dist/` or `bench/` was changed.

Evidence tags used throughout:
- **[V]**: verified in a primary source I read (the repo source code, the installed package, official docs, or a paper/model card).
- **[3P]**: reported by a third party (reviews, forums, summaries).
- **[I]**: my own inference.

---

## 0. What the local artefacts show (read this first)

These observations come from `build/homr-test/` and from reading the installed homr 0.7.0 at `build/tools/homr-env/lib/python3.12/site-packages/homr`.

1. **The wrapper's regrouping drops piano grand staves [V].** `group_staffs()` in `src/homr_run.py` returns `MultiStaff(system, [])` and never calls `MultiStaff.create_grandstaffs(brace_dot)`. In homr, `find_braces_brackets_and_grand_staff_lines` ends with `_create_grandstaffs(...)` (`brace_dot_detection.py:165`), and `MultiStaff.create_grandstaffs` merges each brace-paired staff pair into one `Staff` with `is_grandstaff=True` (`model.py:297-311, 511-518`). The MusicXML generator then turns those into two-staff "Piano" parts (`music_xml_generator.py:117-124, 278-289`). In `app-run/log.txt`:
   - Page 1 was regrouped: "regrouped into 3 systems of 4 staves", then `[4, 4, 4]`. The output `x1/*.mscx` has **4 single-staff parts** ("Staff 1..4"). The piano was read as two unrelated staves.
   - Page 2 kept homr's grouping, `[3, 3, 3]`. The output `x2/*.mscx` has **3 parts: Staff 1, Staff 2, and a two-staff Piano**.
   - Because the part counts differ (4 vs 3), `main()` did not join the pages. The user got "part 1" and "part 2" as **two separate scores** for one piece.
   This is the single clearest accuracy and structure bug in the current pipeline.
2. **The time signature differs between pages [V]:** page 1 is 2/2 (`sigN 2`), page 2 is 3/4 (`sigN 3`). Either the piece really changes metre or one page is misread. Without ground truth I could not tell which [I]. Either way, the page join should not depend on it.
3. **homr resizes every page to 1920 px wide before doing anything else [V]** (`resize.py`, `main.py:114-116`: autocrop, then resize to 1920 width, then CLAHE). Each staff crop is then fitted into a 256 x 1280 canvas for the transformer (`transformer/configs.py` `max_height=256`, `max_width=1280`; `staff_parsing.py:62-117`). **So for homr, any page resolution above about 1920 px of width is discarded.** Rendering at 300 dpi (2550 px for Letter) costs nothing, but raising the dpi will not help homr [V/I].
4. **The "Removing tuplets from measure #N" lines are homr's own repair heuristic, not failures in themselves [V].** `_fix_over_eager_tuplets` in `transformer/vocabulary.py:573-585` strips tuplets from any measure shorter than the *median* measure duration of that staff. It compares against the median, not the time signature. When the median is wrong, or when a measure really contains triplets but is otherwise short, this can damage correct output [I].
5. **Raw vs cleaned input for homr [V, weak]:** `raw.txt` and `clean.txt` differ in 5 of 62 measures. A naive duration check of the dumps, which ignores `<backup>` and voices so it overstates errors, flags 8 of 104 staff-measures as wrong for raw and 12 for clean. The cleaned input introduced new rhythm errors (h became q in m5 and m6, a 16th misread in m15, a chord split in m8). This supports the current decision to give homr the untouched pages. It is one page, so it is weak evidence.
6. **Notehead height on this phone scan is 11.4 to 13.0 px at 1920 px width [V, log].** At the 300 dpi TIFF that Audiveris receives (about 2475 to 2550 px wide), that is roughly a 15 to 17 px interline [I: notehead height is about one interline]. That is **below Audiveris's documented 20 px target** (see change 5).

---

## 1. Ranked changes (highest expected gain per unit of effort first)

### 1. Restore grand-staff merging in the regrouped path (`src/homr_run.py`, `group_staffs`)
- **What:** replace `return [MultiStaff(system, []) for system in systems]` with `return [MultiStaff(system, []).create_grandstaffs(brace_dot) for system in systems]`. `brace_dot` is already a parameter of `group_staffs`.
  - Add a fallback for when no brace is found: in a system with 3 or more staves, merge the bottom two staves into a grand staff when they are a treble/bass pair and their gap is smaller than the gap above them. Call `Staff.merge` the same way `_merge_selected_pairs` does.
  - Also extend `_homr_grouping_is_consistent` to compare staff counts *after* grand-staff merging.
- **Why:** see section 0, item 1. homr's transformer is trained on grand-staff images (the GrandStaff dataset was added in run 234, per [Training.md](https://github.com/liebharc/homr/blob/main/Training.md) [V]). Reading piano staves separately loses the joint context. It also produces the wrong part structure and causes the page-join failure.
- **Expected gain:** large for ensemble-with-piano scores on structure: correct part count, piano as one part, pages joined. It is small to medium on note accuracy. Confidence high for structure, medium for notes.
- **Effort:** about 20 to 40 lines.
- **How to confirm:** benchmark metrics "part count correct", "single output file per input" and musicdiff OMR-NED on 2-melody + piano pages, before vs after.

### 2. Make the multi-page join robust (`src/homr_run.py`, `main`)
- **What:**
  - Join pages on staff structure, not on raw `len(voices)`. Use the number of parts after grand-staff merging, or map parts across pages by vertical order and clef.
  - When a page has fewer staves, which happens with hidden empty staves in ensemble scores, pad the missing parts with full-measure rests rather than starting a new score.
  - Never split because of a time-signature change.
  - Option: homr 0.7.1's `relieur.process_concat` matches parts by position and drops redundant attributes at page starts ([relieur.py](https://raw.githubusercontent.com/liebharc/homr/main/homr/relieur.py) [V]). It is a usable reference, but it silently ignores extra parts and has an apparent clef-line bug (it reads `line` from `sign`) [V, from reading the source summary].
- **Expected gain:** large on "one score per PDF", which is a frequent user-visible failure (section 0). Confidence high.
- **Effort:** medium (about 60 to 100 lines).
- **How to confirm:** multi-page ensemble PDFs; count output files and check per-part measure counts are equal.

### 3. Upgrade homr 0.7.0 to 0.7.1 (rebuild `build/tools/homr-env` and the bundled `src/homr/python`)
- **What's new:** 0.7.1 was released on PyPI on 2026-11-10 ([PyPI history](https://pypi.org/project/homr/#history) [V]).
  - It ships transformer `pytorch_model_509-2293bba…` (0.7.0 ships `396-f6feedb…`) and the same segnet `308` ([v0.7.1 configs.py](https://raw.githubusercontent.com/liebharc/homr/v0.7.1/homr/transformer/configs.py), [segmentation/config.py](https://raw.githubusercontent.com/liebharc/homr/v0.7.1/homr/segmentation/config.py) [V]).
  - The changelog lists "Improved accuracy", "Staff detection is more robust for phone photos", "The time signature is estimated per segment of a staff", plus PDF and multi-page input ([Changelog.md](https://github.com/liebharc/homr/blob/main/Changelog.md) [V]).
- **Code changes needed:**
  - `ProcessingConfig` gained a 9th field, `title_detection`, so pass `False` [V].
  - `detect_title` is now gated by that flag [V], so the `hm.detect_title` patch may become unnecessary. Keep the `rapidocr` stub until you confirm `homr.title_detection` does not import it at module level (not established).
  - `find_braces_brackets_and_grand_staff_lines` is still used in v0.7.1 [V], so the regrouping monkey-patch still applies.
- **Expected gain:** the maintainer's internal system-level test reports SER 5.2% for run 396 vs 4.4% for the commit-2293bba run. Training.md labels that run "512"; the file name says 509, a discrepancy I could not resolve. Polish-scores OMR-NED for that run is about 15.3% ([Training.md](https://github.com/liebharc/homr/blob/main/Training.md) [V, maintainer-measured on a non-public test set]). Relative gain is about 15%. Confidence medium: these are the maintainer's own numbers and not ensemble phone scans.
- **Effort:** low to medium (re-vendor the environment, fetch the new ONNX weights, re-sign the bundle).
- **How to confirm:** A/B on the same benchmark pages; also check it is no slower.
- **Watch for 0.7.2 / 0.8:** `main` already has transformer `566-ccd1cb3…` (adds beams; Polish 14.6%, SMB 13.0%) and "staff relation models" that replace the brace heuristic ([main configs.py](https://raw.githubusercontent.com/liebharc/homr/main/homr/transformer/configs.py), [main main.py](https://raw.githubusercontent.com/liebharc/homr/main/homr/main.py), Training.md [V]). That learned grouping may make the wrapper's regrouping obsolete. Benchmark it when released. The monkey-patch target will no longer exist, so the wrapper will break on that upgrade [V].

### 4. Add a consistency post-pass on homr's MusicXML (new `src/postprocess.py`, called from `homr_run.py` before `generate_xml` or on the written file)
Rules, in order of value [I unless noted]:
1. **Time signature:** take the majority across all staves of a page and system, and apply it to staves that disagree. homr 0.7.0 estimates the time signature per staff, and 0.7.1 per segment [V changelog].
2. **Key signature:** take the majority across staves in a system, allowing for transposing instruments only if part names are known (they are not, so treat a disagreeing staff as an error). Carry the key across pages.
3. **Measure duration vs time signature:** for each measure, sum durations per voice.
   - If it is under-full and contains tuplets, the tuplets are probably spurious, which is homr's own heuristic but anchored to the time signature instead of the median.
   - If it is under-full by exactly the amount a tuplet removal would restore, put the tuplet back. Since run 480 the maintainer has used "triplet restoration" [V Training.md].
   - Otherwise flag it. homr's repair compares to the median (section 0, item 4).
4. **Equal measure counts across parts within a system** (barlines are shared). If a part has one extra or one missing measure, merge or split at the barline the other staves agree on.
5. **Pickup/anacrusis** exemption for the first measure.

Implement with `xml.etree` or music21. music21 is already a dependency of musicdiff (see section 3).
- **Expected gain:** medium. It mainly removes "obviously wrong" measures that cause MuseScore to show corrupt bars. Confidence medium.
- **Effort:** medium (1 to 2 days).
- **How to confirm:** benchmark "% measures whose duration matches the time signature" plus OMR-NED (it should not get worse).

### 5. Scale the Audiveris input to an interline of about 20 px (`src/preprocess.js`, `clean`/`loadPages`)
- **Why:** Audiveris docs say "scan the image so that the resulting vertical distance between two staff lines is about 20 pixels", "300 DPI is generally good", and "400 DPI" for small symbols ([Scanning guide](https://audiveris.github.io/audiveris/_pages/guides/advanced/scanning/) [V]). The SCALE step "expects an interline value not too far from 20 pixels" ([SCALE step](https://audiveris.github.io/audiveris/_pages/explanation/steps/scale) [V]). Below 11 px it reports "picture resolution is too low (try 300 DPI)… NOT RELIABLE" (`ScaleBuilder.java`, `minInterline=11`, `maxInterline=100` ([source](https://raw.githubusercontent.com/Audiveris/audiveris/master/app/src/main/java/org/audiveris/omr/sheet/ScaleBuilder.java)) [V]). The test scan gives about 15 to 17 px at 300 dpi (section 0, item 6). Ensemble scores with 4 staves per system are typically smaller still [I].
- **What:** `straighten()` already computes per-strip row profiles of staff lines. Run an autocorrelation of the full-width row profile to estimate the interline, then resample by `20 / interline` and clamp to about 1.0 to 2.0x. For PDF input, simply render at `300 * 20 / interline` dpi.
- **Expected gain:** medium for the Audiveris path only. That path is the default on Intel and the fallback on Apple Silicon. Confidence medium.
- **Effort:** low to medium.
- **How to confirm:** run `PDF2MSCZ_ENGINE=audiveris` on the benchmark at a fixed 300 dpi vs interline-normalised input.
- **Do not do the same for homr:** it resizes to 1920 width regardless (section 0, item 3) [V].

### 6. Make Audiveris's preprocessing less aggressive (`src/preprocess.js`, `clean`)
- **Why:** Audiveris says "Prefer grayscale images…", "Audiveris will binarize the image by itself using a specific adaptive algorithm", and warns against "Line Art"-style processing ([Scanning guide](https://audiveris.github.io/audiveris/_pages/guides/advanced/scanning/) [V]).
- **What:** keep background flattening, since dividing by the estimated background is a standard and safe step [I]. The `CIToneCurve` (0.45 to 0.05, 0.85 to 0.95) is close to a hard threshold. It can thin staff lines and erase light stems or ledger lines, so A/B a gentler curve or none.
- **Expected gain:** small to medium, uncertain. Confidence low.
- **Effort:** low.
- **How to confirm:** Audiveris benchmark A/B. Also count Audiveris "no output" pages; the copisteria authors saw no output on 54 of 252 quartet scans ([copisteria card](https://huggingface.co/kobimusic/copisteria) [3P]).

### 7. Turn on relevant Audiveris processing switches (`src/convert.sh`, `run_audiveris`)
- **What:** pass `-constant org.audiveris.omr.sheet.ProcessingSwitches.implicitTuplets=true`. Consider `…disconnectedBracedParts=true` for ensemble scores (added in 5.10: "relaxes the requirement for internal barline connections between staves in the same part").
- **Sources:**
  - [Book parameters](https://audiveris.github.io/audiveris/_pages/guides/main/book_parameters) [V].
  - [ProcessingSwitch.java](https://raw.githubusercontent.com/Audiveris/audiveris/master/app/src/main/java/org/audiveris/omr/sheet/ProcessingSwitch.java) [V names].
  - CLI `-constant KEY=VALUE`, legacy `-option` ([CLI](https://audiveris.github.io/audiveris/_pages/guides/advanced/cli/) [V]).
  - The exact fully-qualified key string is **[I]**: it follows the 5.3-era `-constant org.audiveris.omr.sheet.ProcessingSwitches.drumNotation=true` example. Verify with one run (`-help`, or check `run.properties`).
- **Why:** Scoring Notes found that missing implied triplets were a major failure mode of classic engines ([Scoring Notes 2024](https://www.scoringnotes.com/reviews/scanning-the-current-omr-landscape/) [3P]).
- **Expected gain:** small to medium on music with implied triplets. Confidence low to medium.
- **Effort:** very low.
- **How to confirm:** a benchmark subset with triplets.

### 8. Benchmark copisteria as an alternative or second engine (new engine slot in `convert.sh`)
- **What it is:** Apache-2.0, PyTorch on CPU, about 15 s per page, MusicXML output, takes PDF/PNG/JPEG ("a 300 dpi scan is plenty; the reader scales the page itself") ([model card](https://huggingface.co/kobimusic/copisteria) [V card]).
- **Claimed accuracy:** OMR-NED (musicdiff) on scans: Lieder 17.7% vs homr 0.7 42.3%; Polish piano 34.4% vs homr 48.3% and Audiveris 62.6%.
- **Caveat:** homr's own Benchmark.md ranks homr *better* than copisteria on polish-scores (14.6 vs 20.8 native, 23.0 vs 26.4 musicdiff) ([Benchmark.md](https://github.com/liebharc/homr/blob/main/Benchmark.md) [V]). Both tables are produced by interested parties with different scorers. **Treat both as claims; only your benchmark settles it.**
- **Expected gain:** unknown, possibly large. Confidence low.
- **Effort:** medium (a separate Python environment with PyTorch; bundle size grows).
- **How to confirm:** same harness, same pages.

### 9. Use the native image for scanner PDFs (`src/preprocess.js`, `loadPages`)
- **What:** for PDFs whose page is a single embedded raster (typical of Adobe Scan [I]), extract that image at native pixels instead of re-rendering the MediaBox at a fixed 300 dpi. That avoids one resample and a JPEG re-render. For Audiveris, combine this with change 5.
- **Expected gain:** small. homr discards resolution above 1920 width anyway. Confidence low.
- **Effort:** medium in JXA (PDFKit does not expose images directly; CGPDF content-stream parsing is needed). **Low priority.**

### 10. Cross-engine voting (homr + Audiveris or copisteria)
- **Evidence:** multiple-sequence alignment and voting over 4 commercial recognisers gave fewer errors on average, but was significantly better than only 2 of the 4 single recognisers ([Bugge et al., ISMIR 2011](https://archives.ismir.net/ismir2011/paper/000093.pdf) [V abstract]).
- **Why it is weak here:** Audiveris is far weaker than homr on camera input ([copisteria table](https://huggingface.co/kobimusic/copisteria) [3P]). Two-engine majority voting has no tie-breaker [I].
- **Better use:** use a second engine only to fill measures that fail the duration check in change 4, and only once a second engine of comparable quality (for example copisteria) has been benchmarked.
- **Expected gain:** small. Confidence low.
- **Effort:** high. **Defer.**

### 11. Diagnostics, not a gain in itself
Expose homr `--debug`-style artefacts (`ProcessingConfig(enable_debug=True)`) behind `PDF2MSCZ_LOG`. That makes staff, grouping and brace failures visible when a user reports a bad page. Effort: low.

### Things evaluated and *not* recommended
- **Feeding homr the cleaned image:** the local trial says worse (section 0, item 5). homr applies its own CLAHE [V].
- **Raising the dpi for homr:** no effect beyond 1920 px width [V].
- **CoreML for the transformer encoder:** a speed-only option ("Only helps across many images") [V source comment]. No accuracy effect expected [I].

---

## 2. Candidate engines

| Name | Licence | Local on macOS arm64 | Output | Evidence of accuracy | Benchmark? |
|---|---|---|---|---|---|
| **homr 0.7.0 (current) / 0.7.1** | AGPL-3.0 [V METADATA] | Yes (ONNX Runtime, already bundled) [V] | MusicXML | Maintainer-measured: system-level SER 5.2% (run 396) to about 4.4% (2293bba, in 0.7.1); Polish OMR-NED about 15% [V, self-reported]. copisteria authors measured homr 0.7 at 42.3% (Lieder scans) and 48.3% (Polish) [3P] | **Yes**: the baseline, and 0.7.1 as A/B |
| **copisteria (copista-28m / 2m)** | Apache-2.0 [V card] | Probably: PyTorch on CPU, tested on Linux; Mac not stated [V/I] | MusicXML per page [V] | Self-reported OMR-NED: quartets scans 8.7%, Lieder scans 17.7%, Polish 34.4% [V card, vendor claim]. homr's benchmark shows it behind homr on Polish (20.8 vs 14.6) [V, competitor-measured] | **Yes**: strongest open challenger; also handles quartets/ensembles |
| **Audiveris 5.11** (current fallback) | AGPL-3.0 [I, known licence; not re-checked] | Yes (bundled) | .mxl | copisteria-measured OMR-NED: Lieder scans 51.8%, quartets scans 66.9% with 54/252 no output [3P] | **Yes**, as the fallback baseline, with changes 5 to 7 |
| **oemer 0.1.8** (Nov 2024) | MIT [V PyPI] | Yes (ONNX Runtime) [V PyPI] | MusicXML | homr Benchmark "smb, first 10": 38.0% native / 77.3% musicdiff vs homr 24.2 / 16.0 [V, competitor-measured] | Optional: cheap to add, but stale and weaker |
| **Transcoda** (May 2026, NeurIPS 2026) | Not established; "will make… publicly available upon publication" [3P] | Unknown (59M ConvNeXt-V2 + decoder; plausible on CPU) [I] | **kern | Paper: 18.46% OMR-NED synthetic, 63.97% Polish historical [V abstract via summaries]. homr bench: 23.8 (Polish) [V]; copisteria: Lieder scans 48.4% [3P] | No for now: availability unclear, piano/system focus |
| **LEGATO** (ICLR 2026) | Code MIT; weight licence not stated; encoder is Llama-3.2-11B-Vision-derived [V repo, 3P summary] | Impractical: tested on CUDA only, roughly 1B parameters [V repo / I] | ABC (to MusicXML via MuseScore script) [V repo] | Paper claims large TEDn/OMR-NED gains over SMT++ [V abstract]; copisteria lists 58.2% quartets scans [3P] | No: heavy, CUDA-oriented, ABC round-trip |
| **LEGATO 2** (Jul 2026) | n/a | Not released [3P copisteria card; arXiv page silent] | — | Paper claims SOTA [V abstract] | No: unavailable |
| **SMT / SMT++ (fp-smt)** | MIT on at least smt-camera-grandstaff [3P search] | Possible (HF Transformers, PyTorch) [I] | **kern | homr bench: 78% OMR-NED on Polish, crashes under musicdiff [V, competitor-measured] | No: pianoform/system-level research model, poor on real scans |
| **Soundslice** | Commercial SaaS (from $5/mo) [3P] | No (web upload) | MusicXML export [V vendor page via search] | Scoring Notes: "most accurate… of any service" on the Eroica part; conductor-score photo "unusable" [3P, qualitative] | Yes, manually, as a commercial reference on 10 to 20 pages; no API found |
| **Newzik (Maestria)** | Commercial ($49.99/yr) [3P] | No (iOS/Web) | MusicXML [3P] | Scoring Notes: saves significant time on all three tests [3P qualitative] | Optional manual reference |
| **PlayScore 2** | Commercial subscription [3P] | Yes, as an iPad app on M1+ Macs per one App Store listing; US listing says "not verified for macOS" [3P] | MusicXML (Pro) [3P] | Scoring Notes: good on piano, conductor score photo unusable [3P]; forum: triplets lost on MuseScore import [3P] | Optional manual reference |
| **SmartScore 64 NE** | Commercial ($399) [3P] | Yes (native macOS) [3P] | MusicXML | Scoring Notes: "no time saved" on 2 of 3, implied triplets not inferred [3P]; vendor "99+%" claim [vendor] | No, unless a commercial native-Mac option is wanted |
| **ScanScore Professional** | Commercial ($79/yr) [3P] | Yes (macOS) [3P] | MusicXML | Scoring Notes: triplets not recognised; "no time saved" on Moonlight [3P] | No |
| **PhotoScore Ultimate** | Commercial | macOS (old) | MusicXML | Not updated since the 2021 review per Scoring Notes 2024 [3P] | No |
| **MuseScore "Import PDF"** | Free web service | No (uploads to musescore.com) | MusicXML/mscz | Uses an older, non-configurable Audiveris per forum [3P] | No: strictly worse than the bundled Audiveris 5.11 [I] |
| **General vision LLMs (GPT/Gemini/Claude)** | Commercial APIs | No (cloud) | Text (could prompt for MusicXML/ABC/kern) | No measured full-page OMR numbers found. MuseAgent (arXiv 2601.11968) states GPT-4o/Gemini perform poorly on precise symbolic parsing [3P abstract-level]. LEGATO 2 says symbolic transcriptions *help* LLMs, implying they are weak alone [V abstract] | Not as a primary engine. A small experiment using an LLM to *review flagged measures* (change 4) against the image crop is the only plausible use [I]. Privacy: it uploads user scans |

---

## 3. Metric and dataset recommendations for `bench/`

### Metrics
1. **Primary: OMR-NED computed by musicdiff on MusicXML vs MusicXML.**
   - musicdiff is MIT and Python 3.12+ (music21 ≥10.5, converter21). Run it as `python3 -m musicdiff -o omrned file1.musicxml file2.musicxml`, plus a batch mode `--ml_training_evaluation --ground_truth_folder … --predicted_folder … --output_folder …` ([musicdiff](https://github.com/gregchapman-dev/musicdiff) [V]).
   - It is the metric the Sheet Music Benchmark introduced ([arXiv 2506.10488](https://arxiv.org/abs/2506.10488) [V title/authors]). homr ([Benchmark.md](https://github.com/liebharc/homr/blob/main/Benchmark.md)) and copisteria ([card](https://huggingface.co/kobimusic/copisteria)) also report it [V]. That makes your numbers comparable with published ones.
   - Score each page, then sum the edits over the set and divide by the total symbol count. Count no-output pages as 100%, as copisteria does.
   - Report the default detail level (`decoratednotesandrests`, `otherobjects`) and also a "notes and rests only" run (`-i notesandrests`).
2. **Cheap structural metrics.** These are what users notice first, and the bugs above show up here:
   - part count correct;
   - staves per part correct;
   - one output file per input;
   - measure count per part equals the ground truth;
   - % of measures whose voice durations match the time signature;
   - key and time signature correct per page.
3. **Optional: note-level precision/recall/F1** (onset, pitch, duration) after aligning measures with music21. It is easier to explain than NED and isolates pitch vs rhythm errors [I]. Use it as a secondary metric only, because no standard implementation was established.
4. **TEDn** (Hajič et al., ISMIR 2016; used by [Mayer et al. 2024](https://arxiv.org/abs/2403.13763) [V]) correlates with human correction effort. I could not find a maintained standalone implementation, so it is not recommended as the primary metric.
5. **Avoid SER as the headline metric.** It is encoding-specific (the Mayer et al. 2024 argument [V]). homr's SER figures are not comparable with anything else.

### Datasets (small, usable locally)
| Dataset | What | Licence | Fit |
|---|---|---|---|
| **liebharc/sheet-music-photos** ([repo](https://github.com/liebharc/sheet-music-photos)) | Public-domain pages (1805–1929), each with clean scan PDF, print PDF, `photos/` of real phone photos tagged curved/shadow/glare, `reference.musicxml` (homr's own unverified reading) and optional human-verified `page.musicxml` [V] | Code MIT; scans PD/CC0; transcriptions and photos CC0 [V] | **Best match to the input type.** Use only pages with the verified `page.musicxml`. `reference.musicxml` is homr output and would bias the benchmark toward homr. Photos are scaled to 1920 px [V], so Audiveris may need upscaling (change 5) |
| **Own ensemble set** (recommended) | Take 10–20 CC0 MusicXML scores (OpenScore Lieder or String Quartets, or PDMX pieces with 2 melody staves + piano), render to PDF with MuseScore, print, and capture with Adobe Scan and a raw phone camera | CC0 sources [I] | **Only way to test the ensemble + piano case and multi-page joins**, the pipeline's main failure. The ground truth is exact by construction |
| **polish-scores** (112 pages; used in homr Benchmark) | Historical Polish piano scans | Not established | Good comparability with homr's and copisteria's published figures. Ground truth covers notes, rests, beams and tuplets only [3P copisteria card] |
| **OLiMPiC scanned dev/test** ([arXiv 2403.13763](https://arxiv.org/abs/2403.13763), [handle](http://hdl.handle.net/11234/1-5419)) | 1,438 / 1,493 *systems* from IMSLP scans of OpenScore Lieder, ground truth in Linearized MusicXML (convert with the [olimpic-icdar24](https://github.com/ufal/olimpic-icdar24) tools) [V] | CC BY-SA [V] | System crops, not pages, so they don't exercise page layout or joining. Useful for isolating note accuracy |
| **Sheet Music Benchmark (PRAIG/SMB)** | 685 pages, **kern ground truth [V homr Benchmark / paper metadata] | Access-restricted on HF [V homr Benchmark] | Good but gated; kern requires converter21 |
| **homr `datasets` release** | Real camera photos of PD piano pieces split into *staff* images, for SER [V release page] | "creative commons" (variant not named) [V] | Staff-level only; no grand staff [V]. Low priority |

Suggested minimum benchmark: 10 verified sheet-music-photos pages, 10 own-made ensemble pages (including 3 multi-page PDFs), and 10 polish-scores pages. Run homr 0.7.0, homr 0.7.1, Audiveris (as-is, and with changes 5 to 7) and copisteria.

---

## 4. What I looked for and could not establish

- **homr input requirements:** no documented target resolution, staff size or preprocessing guidance beyond "preprocessing the image can improve the results" ([README](https://github.com/liebharc/homr) [V]). The 1920 px behaviour comes from source, not docs.
- **Model run naming:** whether the 0.7.1 transformer (`509-2293bba`) is the run Training.md lists as "512" with the same commit, and what its photo-specific accuracy is.
- **rapidocr import in 0.7.1:** whether `homr.title_detection` in 0.7.1 still imports `rapidocr` at module import time, which decides whether the stub is still needed.
- **Audiveris processing-switch key:** the exact fully-qualified `-constant` key for processing switches in 5.11 (inferred, not confirmed). Also the default values of `implicitTuplets` and `disconnectedBracedParts`.
- **Audiveris maximum pixel capacity:** its numeric value (the docs mention it but give no number).
- **Accuracy numbers on ensemble phone scans:** no independent, third-party measured figures for any engine. Every number in section 2 is self-reported or competitor-reported.
- **Commercial engines:** no APIs found for Soundslice, PlayScore or Newzik scanning, so they can only be benchmarked by hand. PlayScore 2's macOS status is contradictory across App Store listings.
- **Released models:** Transcoda and Legato 2 public weights and licences. Legato weight licence.
- **General LLMs:** no measured full-page OMR accuracy for current frontier VLMs (GPT, Gemini, Claude).
- **Benchmark tooling and data:** a maintained TEDn implementation; the licence and source of the polish-scores set.
- **The time-signature question:** whether the 2/2 vs 3/4 difference between the two test pages is a misread (no ground truth for that scan).
- **fp16 vs fp32 segnet:** whether the fp16 segnet (the only one bundled) differs in accuracy from fp32 on CPU.
