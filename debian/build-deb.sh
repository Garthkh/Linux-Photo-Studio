#!/usr/bin/env bash
set -euo pipefail

REPO="$(cd "$(dirname "$0")/.." && pwd)"
PROJECT="$(dirname "$REPO")"
PACKAGING="${LPS_PACKAGE_OUTPUT:-$REPO/dist}"

VERSION="${1:-0.1.0~rc3-4}"
NAME="linux-photo-studio"
BASELINE="$REPO/debian/resources"
OUTPUT="$PACKAGING/${NAME}_${VERSION}_all.deb"

test -f "$BASELINE/DEBIAN/control"
test -f "$REPO/app/main.py"
test -f "$REPO/LICENSE"
mkdir -p "$PACKAGING"
test ! -e "$OUTPUT"

echo "===== VERIFY SYSTEM DEPENDENCIES ====="

/usr/bin/python3 "$REPO/scripts/verify_build.py" --mode system

STAGE="$(mktemp -d)"
trap 'rm -rf "$STAGE"' EXIT

echo "===== PREPARE PACKAGE STRUCTURE ====="

mkdir -p "$STAGE/DEBIAN"
mkdir -p "$STAGE/opt/linux-photo-studio"
mkdir -p "$STAGE/usr/share/doc/linux-photo-studio"

cp "$BASELINE/DEBIAN/control" "$STAGE/DEBIAN/control"
cp -a "$BASELINE/usr/." "$STAGE/usr/"

sed -i "s/^Version:.*/Version: $VERSION/" \
    "$STAGE/DEBIAN/control"

echo "===== COPY APPROVED APPLICATION SOURCE ====="

rsync -rt \
    --exclude='.git/' \
    --exclude='.venv/' \
    --exclude='venv/' \
    --exclude='__pycache__/' \
    --exclude='*.pyc' \
    --exclude='*.pyo' \
    --exclude='*.bak' \
    --exclude='*.BACKUP*' \
    --exclude='*.docx' \
    --exclude='test_print_4x6_borderless.png' \
    --exclude='test_prints/' \
    --exclude='requirements.txt' \
    "$REPO/app/" "$STAGE/opt/linux-photo-studio/"

echo "===== INCLUDE LICENSING DOCUMENTATION ====="

DOC="$STAGE/usr/share/doc/linux-photo-studio"

cp "$REPO/LICENSE" "$DOC/LICENSE"
cp "$REPO/docs/THIRD_PARTY_NOTICES.md" "$DOC/"
cp "$REPO/BUILD_POLICY.md" "$DOC/"
cp "$REPO/docs/ARTWORK_LICENSING_REGISTER.md" "$DOC/"

cat > "$DOC/copyright" <<'COPYRIGHT'
Package: Linux Photo Studio - Epson Edition
Copyright: Garth Kay-Hards
License: GPL-3.0-only

The complete GNU General Public License version 3
is included in the accompanying LICENSE file.

Third-party components retain their respective licences.
See THIRD_PARTY_NOTICES.md.
COPYRIGHT

echo "===== VERIFY PACKAGE CONTENTS ====="

UNWANTED="$(find "$STAGE" \
    \( -iname '*.so' \
    -o -iname '*.so.*' \
    -o -iname '*.whl' \
    -o -iname '*.dylib' \
    -o -iname '*.dll' \
    -o -name 'site-packages' \
    -o -name '__pycache__' \
    -o -name '.venv' \
    -o -iname '*webengine*' \) -print)"

if [ -n "$UNWANTED" ]; then
    printf '%s\n' "$UNWANTED"
    echo "ERROR: Unapproved bundled components"
    exit 1
fi

test -f "$STAGE/opt/linux-photo-studio/main.py"
test -x "$STAGE/usr/bin/linux-photo-studio"
test -f "$DOC/copyright"

echo "===== STANDARDISE PACKAGE PERMISSIONS ====="

find "$STAGE" -type d -exec chmod 755 {} +
find "$STAGE" -type f -exec chmod 644 {} +
chmod 755 "$STAGE/usr/bin/linux-photo-studio"

echo "===== VERIFY PACKAGE PERMISSIONS ====="

BAD_DIRS=$(find "$STAGE" -type d ! -perm 755 -print)

BAD_FILES=$(find "$STAGE" -type f \
    ! -path "$STAGE/usr/bin/linux-photo-studio" \
    ! -perm 644 -print)

if [ -n "$BAD_DIRS" ] || [ -n "$BAD_FILES" ]; then
    printf '%s\n' "$BAD_DIRS" "$BAD_FILES"
    echo "ERROR: Incorrect package permissions"
    exit 1
fi

test "$(stat -c '%a' "$STAGE/usr/bin/linux-photo-studio")" = 755

echo "PACKAGE PERMISSIONS VERIFIED"

echo "===== BUILD DEBIAN PACKAGE ====="

dpkg-deb --root-owner-group --build "$STAGE" "$OUTPUT"

echo "===== PACKAGE INFORMATION ====="

dpkg-deb --info "$OUTPUT"

echo "===== PACKAGE CHECKSUM ====="

sha256sum "$OUTPUT"

echo "===== DEBIAN BUILD COMPLETE ====="

ls -lh "$OUTPUT"
