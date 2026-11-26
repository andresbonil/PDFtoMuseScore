#!/bin/bash
# Converts one sheet-music PDF (or image) into MuseScore-readable files.
# Usage: convert.sh <input-file> <output-folder>
# Prints the path of every file it created, one per line, prefixed "OUT:".
# Exit codes: 0 ok, 2 engine missing, 3 no music recognised.
#
# Two recognition engines are bundled:
#   homr      - neural network, best on phone photos and scans (Apple Silicon only)
#   Audiveris - classic engine, used on Intel Macs or if homr finds nothing
# Set PDF2MSCZ_ENGINE=audiveris or =homr to force one.

set -u
IN="$1"
OUTDIR="$2"
HERE="$(cd "$(dirname "$0")" && pwd)"
ARCH="$(uname -m)"

NAME="$(basename "$IN")"; NAME="${NAME%.*}"
WORK="$(mktemp -d "${TMPDIR:-/tmp}/pdf2mscz.XXXXXX")"
LOG="$WORK/log.txt"
# Set PDF2MSCZ_LOG=/some/file to keep the engine log for troubleshooting
trap '[ -n "${PDF2MSCZ_LOG:-}" ] && cp "$LOG" "$PDF2MSCZ_LOG" 2>/dev/null; rm -rf "$WORK"' EXIT
RESULTS=()   # MusicXML / .mxl files produced by an engine

# ---------------------------------------------------------------- homr ---
run_homr() {
  local py="$HERE/homr/python/bin/python3"
  [ "$ARCH" = "arm64" ] && [ -x "$py" ] || return 1
  mkdir -p "$WORK/pages" "$WORK/homr"
  # homr works best on the untouched page images
  case "$(echo "${IN##*.}" | tr '[:upper:]' '[:lower:]')" in
    png|jpg|jpeg) cp "$IN" "$WORK/pages/page-001.${IN##*.}" ;;
    *) /usr/bin/osascript -l JavaScript "$HERE/preprocess.js" --pages "$IN" "$WORK/pages" 2>>"$LOG" || return 1 ;;
  esac
  local pages=()
  while IFS= read -r f; do pages+=("$f"); done < <(find "$WORK/pages" -type f | sort)
  [ ${#pages[@]} -gt 0 ] || return 1
  "$py" -I -B "$HERE/homr_run.py" \
      "$WORK/homr" "$NAME" "${pages[@]}" >"$WORK/homr.out" 2>>"$LOG" || return 1
  while IFS= read -r line; do
    case "$line" in XML:*) RESULTS+=("${line#XML:}") ;; esac
  done < "$WORK/homr.out"
  [ ${#RESULTS[@]} -gt 0 ]
}

# ----------------------------------------------------------- Audiveris ---
run_audiveris() {
  local engine
  case "$ARCH" in
    arm64) engine="$HERE/engines/arm64/Audiveris.app/Contents/MacOS/Audiveris" ;;
    *)     engine="$HERE/engines/x86_64/Audiveris.app/Contents/MacOS/Audiveris" ;;
  esac
  [ -x "$engine" ] || return 2
  # Clean up the pages first (even lighting, white paper, straighten curved staves).
  local src="$IN"
  mkdir -p "$WORK/clean" "$WORK/omr"
  if /usr/bin/osascript -l JavaScript "$HERE/preprocess.js" "$IN" "$WORK/clean/$NAME.tif" 2>>"$LOG" \
     && [ -s "$WORK/clean/$NAME.tif" ]; then
    src="$WORK/clean/$NAME.tif"
  fi
  JAVA_TOOL_OPTIONS="-Djava.awt.headless=true" \
    "$engine" -batch -export -output "$WORK/omr" -- "$src" >>"$LOG" 2>&1
  while IFS= read -r f; do RESULTS+=("$f"); done < <(find "$WORK/omr" -name '*.mxl' -type f | sort)
  [ ${#RESULTS[@]} -gt 0 ]
}

case "${PDF2MSCZ_ENGINE:-auto}" in
  homr)      run_homr ;;
  audiveris) run_audiveris ;;
  *)         run_homr || { RESULTS=(); run_audiveris; } ;;
esac
if [ ${#RESULTS[@]} -eq 0 ]; then
  tail -30 "$LOG" >&2
  exit 3
fi

# ------------------------------------------------ save as MuseScore files ---
MSCORE=""
for app in /Applications/MuseScore*.app "$HOME/Applications"/MuseScore*.app; do
  if [ -x "$app/Contents/MacOS/mscore" ]; then MSCORE="$app/Contents/MacOS/mscore"; fi
done

mkdir -p "$OUTDIR"
unique() { # avoid overwriting existing files
  local p="$1" base="${1%.*}" ext="${1##*.}" n=2
  while [ -e "$p" ]; do p="$base ($n).$ext"; n=$((n+1)); done
  echo "$p"
}

i=0
for xml in "${RESULTS[@]}"; do
  i=$((i+1))
  if [ ${#RESULTS[@]} -gt 1 ]; then stem="$NAME - part $i"; else stem="$NAME"; fi
  ext="${xml##*.}"   # mxl (Audiveris) or musicxml (homr); MuseScore opens both
  done_one=""
  if [ -n "$MSCORE" ]; then
    dest="$(unique "$OUTDIR/$stem.mscz")"
    if "$MSCORE" -o "$dest" "$xml" >/dev/null 2>&1 && [ -s "$dest" ]; then
      echo "OUT:$dest"; done_one=1
    fi
  fi
  if [ -z "$done_one" ]; then
    dest="$(unique "$OUTDIR/$stem.$ext")"
    cp "$xml" "$dest" && echo "OUT:$dest"
  fi
done
exit 0
