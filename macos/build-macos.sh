#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

if [ "$(uname -s)" != "Darwin" ]; then
    echo "ERROR: This build must run on macOS."
    exit 1
fi

ARCH="$(uname -m)"
STAMP="$(date +%Y%m%d_%H%M%S)"
BUILD="$ROOT/build/macos/${ARCH}_${STAMP}"
PYTHON="${LPS_PYTHON:-python3.14}"

mkdir -p "$BUILD"

echo "===== MACOS BUILD ENVIRONMENT ====="

sw_vers
echo "Architecture: $ARCH"
"$PYTHON" --version

echo "===== CREATE ISOLATED ENVIRONMENT ====="

"$PYTHON" -m venv "$BUILD/.venv"

PY="$BUILD/.venv/bin/python"

"$PY" -m pip install \
    -r "$ROOT/macos/requirements.txt"

"$PY" -m pip install pyinstaller

"$PY" -m pip check

echo "===== VERIFY APPROVED DEPENDENCIES ====="

"$PY" "$ROOT/scripts/verify_build.py" --mode isolated

echo "===== RECORD EXACT BUILD DEPENDENCIES ====="

"$PY" -m pip freeze > "$BUILD/BUILD_REQUIREMENTS.txt"

echo "===== VERIFY CLEAN APPLICATION SOURCE ====="

test -f "$ROOT/app/main.py"

test -z "$(find "$ROOT/app" \
    -name 'test_print_4x6_borderless.png' -print)"

echo "===== BUILD MACOS APPLICATION ====="

"$PY" -m PyInstaller \
    --noconfirm \
    --clean \
    --distpath "$BUILD/Dist" \
    --workpath "$BUILD/Work" \
    "$ROOT/macos/LPS.spec"

APP="$BUILD/Dist/Linux Photo Studio.app"

test -d "$APP"

echo "===== VERIFY APPLICATION CONTENTS ====="

test -z "$(find "$APP" \
    \( -iname '*webengine*' \
    -o -iname '*qtpdf*' \
    -o -name 'test_print_4x6_borderless.png' \) \
    -print)"

echo "===== RECORD BUNDLED FRAMEWORKS ====="

find "$APP" -name '*.framework' \
    | sort > "$BUILD/BUNDLED_FRAMEWORKS.txt"

cat "$BUILD/BUNDLED_FRAMEWORKS.txt"

echo "===== RECORD BUNDLED NATIVE LIBRARIES ====="

find "$APP" -type f \
    \( -name '*.dylib' -o -name '*.so' \) \
    | sort > "$BUILD/BUNDLED_LIBRARIES.txt"

echo "===== APPLICATION SIZE ====="

du -sh "$APP"

echo "===== MACOS BUILD COMPLETE ====="

echo "$APP"

echo "PUBLICATION HOLD: Licensing and acceptance testing pending."
