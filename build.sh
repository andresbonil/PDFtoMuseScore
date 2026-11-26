#!/bin/bash
# Builds "Sheet Music to MuseScore.app" and a drag-to-install DMG.
# Requires only tools that ship with macOS (osacompile, codesign, hdiutil).
set -euo pipefail
cd "$(dirname "$0")"

APPNAME="Sheet Music to MuseScore"
VER="5.11.0"   # Audiveris version
B=build
APP="$B/$APPNAME.app"
DIST=dist

# 1. Fetch + unpack the Audiveris recognition engine (both Mac chip types)
mkdir -p "$B/downloads"
for a in arm64 x86_64; do
  dmg="$B/downloads/Audiveris-$a.dmg"
  [ -f "$dmg" ] || curl -fSL -o "$dmg" "https://github.com/Audiveris/audiveris/releases/download/$VER/Audiveris-$VER-macosx-$a.dmg"
  if [ ! -d "$B/engines/$a/Audiveris.app" ]; then
    mnt=$(yes | hdiutil attach -nobrowse -readonly "$dmg" 2>/dev/null | grep /Volumes | tail -1 | awk -F'\t' '{print $NF}')
    mkdir -p "$B/engines/$a"
    ditto "$mnt/Audiveris.app" "$B/engines/$a/Audiveris.app"
    hdiutil detach "$mnt" -quiet
  fi
done

# 2. Icon (SVG -> PNG via Quick Look -> .icns)
ICONSET="$B/AppIcon.iconset"; rm -rf "$ICONSET"; mkdir -p "$ICONSET"
qlmanage -t -s 1024 -o "$B" src/icon.svg >/dev/null 2>&1
for s in 16 32 128 256 512; do
  sips -z $s $s "$B/icon.svg.png" --out "$ICONSET/icon_${s}x${s}.png" >/dev/null
  d=$((s*2)); sips -z $d $d "$B/icon.svg.png" --out "$ICONSET/icon_${s}x${s}@2x.png" >/dev/null
done
iconutil -c icns "$ICONSET" -o "$B/AppIcon.icns"

# 3. Compile the AppleScript app and add resources
rm -rf "$APP"
osacompile -o "$APP" src/main.applescript
R="$APP/Contents/Resources"
cp "$B/AppIcon.icns" "$R/applet.icns"; cp "$B/AppIcon.icns" "$R/droplet.icns"
rm -f "$R/Assets.car"   # so our icon is used instead of the default
cp src/convert.sh src/preprocess.js "$R/"; chmod +x "$R/convert.sh"
mkdir -p "$R/engines"
ditto "$B/engines/arm64"  "$R/engines/arm64"
ditto "$B/engines/x86_64" "$R/engines/x86_64"

# 3b. homr engine (Apple Silicon): standalone Python + packages + models.
#     build/tools/ is created once with uv (see README-build notes at the bottom).
T="$B/tools"
PYSRC="$(ls -d "$T"/python/cpython-3.12.*-macos-aarch64-none | head -1)"
SITE="$T/homr-env/lib/python3.12/site-packages"
if [ -d "$PYSRC" ] && [ -d "$SITE/homr" ]; then
  H="$R/homr"; mkdir -p "$H"
  ditto "$PYSRC" "$H/python"
  PL="$H/python/lib/python3.12"
  rm -rf "$PL/test" "$PL/idlelib" "$PL/tkinter" "$PL/turtledemo" "$PL/ensurepip" \
         "$H/python/include" "$H/python/share" "$PL"/lib-dynload/_tkinter* \
         "$H/python/lib"/libtcl* "$H/python/lib"/libtk* "$H/python/lib"/tcl* "$H/python/lib"/tk* \
         "$H/python/lib"/itcl* "$H/python/lib"/thread* 2>/dev/null || true
  ditto "$SITE" "$PL/site-packages"
  # Not needed at run time: OCR (title guessing is disabled), installers, caches
  rm -rf "$PL/site-packages"/rapidocr* "$PL/site-packages"/shapely* "$PL/site-packages"/pyclipper* \
         "$PL/site-packages"/pip* "$PL/site-packages"/_virtualenv* \
         "$PL/site-packages"/homr/segmentation/*.coreml_cache
  cp src/homr_run.py "$R/"
  [ -e "$H/python/bin/python3" ] || ln -s python3.12 "$H/python/bin/python3"
else
  echo "NOTE: homr engine not found in $T - building with Audiveris only" >&2
fi
/usr/libexec/PlistBuddy -c "Set :CFBundleName $APPNAME" "$APP/Contents/Info.plist" 2>/dev/null || true
/usr/libexec/PlistBuddy -c "Add :CFBundleIdentifier string local.sheetmusic2musescore" "$APP/Contents/Info.plist" 2>/dev/null \
  || /usr/libexec/PlistBuddy -c "Set :CFBundleIdentifier local.sheetmusic2musescore" "$APP/Contents/Info.plist"
/usr/libexec/PlistBuddy -c "Add :CFBundleShortVersionString string 1.0" "$APP/Contents/Info.plist" 2>/dev/null || true
codesign --force --deep --sign - "$APP"

# 4. Disk image: app + Applications shortcut + instructions
STAGE="$B/dmg"; rm -rf "$STAGE"; mkdir -p "$STAGE"
ditto "$APP" "$STAGE/$APPNAME.app"
ln -s /Applications "$STAGE/Applications"
cp "src/READ ME FIRST.txt" "$STAGE/"
mkdir -p "$DIST"; rm -f "$DIST/$APPNAME.dmg"
hdiutil create -volname "$APPNAME" -srcfolder "$STAGE" -ov -format UDZO "$DIST/$APPNAME.dmg" >/dev/null
echo "Built: $DIST/$APPNAME.dmg ($(du -h "$DIST/$APPNAME.dmg" | cut -f1))"
