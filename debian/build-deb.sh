#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

VERSION="0.1.0~rc2-1"
ARCH="amd64"
NAME="linux-photo-studio"
BUILD="$ROOT/debian-build"
WHEELS="$BUILD/wheels"
PKG="$BUILD/${NAME}_${VERSION}_${ARCH}"
APP="$PKG/opt/linux-photo-studio"

if [[ "$(dpkg --print-architecture)" != "$ARCH" ]]; then
    echo "This build currently requires amd64."
    exit 1
fi

python3.14 --version

mkdir -p "$WHEELS"

python3.14 -m venv "$BUILD/build-venv"
PYTHON="$BUILD/build-venv/bin/python"

"$PYTHON" -m pip wheel \
    -r requirements.txt \
    --wheel-dir "$WHEELS"

if [[ -e "$PKG" ]]; then
    mv "$PKG" "${PKG}.backup.$(date +%Y%m%d-%H%M%S)"
fi

mkdir -p "$PKG/DEBIAN" \
    "$APP/python-libs" \
    "$PKG/usr/bin" \
    "$PKG/usr/share/applications" \
    "$PKG/usr/share/icons/hicolor/256x256/apps"

cp -a app/. "$APP/"
cp requirements.txt "$APP/"

# Install application licence and third-party acknowledgements.
DOC="$PKG/usr/share/doc/$NAME"
mkdir -p "$DOC"

install -m 644 LICENSE "$DOC/LICENSE"
install -m 644 docs/THIRD_PARTY_NOTICES.md "$DOC/THIRD_PARTY_NOTICES.md"


"$PYTHON" -m pip install \
    --no-index \
    --no-compile \
    --find-links="$WHEELS" \
    --target="$APP/python-libs" \
    -r requirements.txt

cat > "$PKG/usr/bin/linux-photo-studio" <<'LAUNCHER'
#!/bin/sh
set -e
export PYTHONPATH=/opt/linux-photo-studio/python-libs
export PYTHONDONTWRITEBYTECODE=1
export PYTHONNOUSERSITE=1
cd /opt/linux-photo-studio
exec /usr/bin/python3.14 preview.py "$@"
LAUNCHER

chmod 755 "$PKG/usr/bin/linux-photo-studio"

cat > "$PKG/usr/share/applications/linux-photo-studio-deb.desktop" <<'DESKTOP'
[Desktop Entry]
Type=Application
Name=Linux Photo Studio — Epson Edition (DEB)
Comment=Photo printing and creative layouts
Exec=/usr/bin/linux-photo-studio
Icon=linux-photo-studio
Terminal=false
Categories=Graphics;Photography;
StartupNotify=true
DESKTOP

cp flatpak/packaging/icons/256x256.png \
    "$PKG/usr/share/icons/hicolor/256x256/apps/linux-photo-studio.png"

SIZE="$(du -sk "$PKG" | cut -f1)"

cat > "$PKG/DEBIAN/control" <<CONTROL
Package: $NAME
Version: $VERSION
Architecture: $ARCH
Maintainer: Garth Kay-Hards
Section: graphics
Priority: optional
Installed-Size: $SIZE
Depends: python3.14, cups-client, libcups2t64, libgl1, libegl1, libxcb-cursor0
Description: Linux Photo Studio - Epson Edition
 Photographic printing and creative layout application.
 Includes Photo Print, Photo Layout, Business Card Studio,
 Free Layout Studio and Printer Test Page.
CONTROL

OUTPUT="$BUILD/${NAME}_${VERSION}_${ARCH}.deb"

dpkg-deb --root-owner-group --build "$PKG" "$OUTPUT"

echo "DEBIAN BUILD COMPLETE"
ls -lh "$OUTPUT"
