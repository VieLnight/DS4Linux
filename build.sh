#!/usr/bin/env bash
# One command: ./build.sh  ->  dist/DS4Linux-x86_64.AppImage
set -euo pipefail

APP=ds4linux
DIST=dist
BUILD=build
APPDIR="$BUILD/DS4Linux.AppDir"

say() { printf '\033[1;34m::\033[0m %s\n' "$*"; }
die() { printf '\033[1;31m!!\033[0m %s\n' "$*" >&2; exit 1; }

cd "$(dirname "$(readlink -f "$0")")"

# ---- host deps -----------------------------------------------------------
need=()
command -v python3 >/dev/null || need+=(python)
python3 -c 'import sys; sys.exit(sys.version_info < (3,10))' || die "python >= 3.10 required"
command -v curl >/dev/null || need+=(curl)
[ -e /usr/lib/libxkbcommon.so.0 ] || need+=(libxkbcommon)
if command -v pacman >/dev/null && [ ${#need[@]} -gt 0 ]; then
  say "installing host packages: ${need[*]}"
  sudo pacman -S --needed --noconfirm "${need[@]}"
fi
command -v fusermount >/dev/null || say "note: no fuse, run the AppImage with --appimage-extract-and-run"

# ---- python env ----------------------------------------------------------
say "creating build venv"
rm -rf "$BUILD" "$DIST"
python3 -m venv "$BUILD/venv"
# shellcheck disable=SC1091
. "$BUILD/venv/bin/activate"
pip install --quiet --upgrade pip
say "installing runtime deps"
pip install --quiet PySide6 evdev pyudev

say "running smoke test"
PYTHONPATH=src python tests/smoke_test.py

say "testing actual application startup"
set +e
QT_QPA_PLATFORM=offscreen PYTHONPATH=src \
  timeout 8s "$BUILD/venv/bin/python" -m ds4linux
STATUS=$?
set -e

if [ "$STATUS" -ne 0 ] && [ "$STATUS" -ne 124 ]; then
  die "Application startup failed (exit $STATUS)"
fi
say "application startup test passed"

say "testing actual application startup"
set +e
QT_QPA_PLATFORM=offscreen PYTHONPATH=src \
  timeout 8s "$BUILD/venv/bin/python" -m ds4linux
STATUS=$?
set -e

if [ "$STATUS" -ne 0 ] && [ "$STATUS" -ne 124 ]; then
  die "Application startup failed (exit $STATUS)"
fi
say "application startup test passed"

# ---- appdir --------------------------------------------------------------
say "assembling AppDir"
mkdir -p "$APPDIR/usr/bin" "$APPDIR/usr/lib/pyext" \
         "$APPDIR/usr/share/applications" \
         "$APPDIR/usr/share/icons/hicolor/scalable/apps" \
         "$APPDIR/usr/share/ds4linux/udev"

cp -r src/ds4linux "$APPDIR/usr/lib/pyext/"
find "$APPDIR/usr/lib/pyext" -name '__pycache__' -type d -exec rm -rf {} +

SITE="$(python -c 'import site; print(site.getsitepackages()[0])')"
say "bundling site-packages from $SITE"
cp -r "$SITE"/*.dist-info "$APPDIR/usr/lib/pyext/" 2>/dev/null || true
for pkg in PySide6 evdev pyudev shiboken6; do
  [ -d "$SITE/$pkg" ] && cp -r "$SITE/$pkg" "$APPDIR/usr/lib/pyext/"
done
find "$APPDIR/usr/lib/pyext" -name '*.pyc' -delete
find "$APPDIR/usr/lib/pyext" -name '__pycache__' -type d -exec rm -rf {} + || true

install -m755 appimage/AppRun "$APPDIR/AppRun"

# Desktop launcher resolves this executable through AppImage PATH.
cat > "$APPDIR/usr/bin/ds4linux" <<'EOF'
#!/bin/sh
exec "$APPDIR/AppRun" "$@"
EOF
chmod 755 "$APPDIR/usr/bin/ds4linux"

# AppStream metadata
mkdir -p "$APPDIR/usr/share/metainfo"
install -m644 packaging/ds4linux.appdata.xml \
  "$APPDIR/usr/share/metainfo/ds4linux.appdata.xml"

# Desktop launcher resolves this executable through AppImage PATH.
cat > "$APPDIR/usr/bin/ds4linux" <<'EOF'
#!/bin/sh
exec "$APPDIR/AppRun" "$@"
EOF
chmod 755 "$APPDIR/usr/bin/ds4linux"

# AppStream metadata
mkdir -p "$APPDIR/usr/share/metainfo"
install -m644 packaging/ds4linux.appdata.xml \
  "$APPDIR/usr/share/metainfo/ds4linux.appdata.xml"
install -m644 appimage/ds4linux.desktop "$APPDIR/ds4linux.desktop"
install -m644 appimage/ds4linux.desktop "$APPDIR/usr/share/applications/"
install -m644 appimage/ds4linux.svg "$APPDIR/ds4linux.svg"
install -m644 appimage/ds4linux.svg "$APPDIR/usr/share/icons/hicolor/scalable/apps/"
install -m644 packaging/60-ds4linux.rules packaging/modules-load.conf packaging/install-udev.sh \
        "$APPDIR/usr/share/ds4linux/udev/"

# ---- appimage ------------------------------------------------------------
mkdir -p "$DIST"
TOOL="$BUILD/appimagetool"
if [ ! -x "$TOOL" ]; then
  say "fetching appimagetool"
  curl -fsSL -o "$TOOL" \
    https://github.com/AppImage/appimagetool/releases/download/continuous/appimagetool-x86_64.AppImage
  chmod +x "$TOOL"
fi

say "building AppImage"
export ARCH=x86_64
"$TOOL" --appimage-extract-and-run "$APPDIR" "$DIST/DS4Linux-x86_64.AppImage" \
  || "$TOOL" "$APPDIR" "$DIST/DS4Linux-x86_64.AppImage"

chmod +x "$DIST/DS4Linux-x86_64.AppImage"
say "done: $DIST/DS4Linux-x86_64.AppImage"
cat <<'EOF'

Next:
  1) sudo ./dist/DS4Linux-x86_64.AppImage --appimage-extract-and-run   # once, to test
  2) extract udev rules:  ./build/DS4Linux.AppDir/usr/share/ds4linux/udev/install-udev.sh
  3) replug the controller, then run the AppImage normally
EOF
