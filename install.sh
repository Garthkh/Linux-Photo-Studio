#!/usr/bin/env bash
set -euo pipefail
src=$(cd -- "$(dirname -- "$0")" && pwd)
dest="$HOME/.local/share/linux-photo-studio"
entry="$HOME/.local/share/applications/linux-photo-studio.desktop"
if [[ -e "$dest" || -e "$entry" ]]; then echo "Existing installation found; refusing to overwrite."; exit 1; fi
python3.14 --version
mkdir -p "$dest"
trap 'echo "Installation incomplete. Inspect $dest before retrying." >&2' ERR
rsync -rt \
    --exclude='.venv/' \
    --exclude='venv/' \
    --exclude='__pycache__/' \
    --exclude='*.pyc' \
    --exclude='*.pyo' \
    --exclude='*.bak' \
    --exclude='*.BACKUP*' \
    --exclude='*.docx' \
    --exclude='test_prints/' \
    --exclude='test_print_4x6_borderless.png' \
    --exclude='requirements.txt' \
    "$src/app/" "$dest/"
cp "$src/requirements.txt" "$dest/"

mkdir -p "$dest/docs"
install -m 644 "$src/LICENSE" "$dest/LICENSE"
install -m 644 "$src/docs/THIRD_PARTY_NOTICES.md" "$dest/docs/THIRD_PARTY_NOTICES.md"
install -m 644 "$src/docs/ARTWORK_LICENSING_REGISTER.md" "$dest/docs/"
install -m 644 "$src/BUILD_POLICY.md" "$dest/docs/"

python3.14 -m venv "$dest/.venv"
"$dest/.venv/bin/python" -m pip install -r "$dest/requirements.txt"
"$dest/.venv/bin/python" -m pip check
"$dest/.venv/bin/python" "$src/scripts/verify_build.py" --mode isolated
cat > "$dest/launch.sh" <<'EOF'
#!/usr/bin/env bash
set -e
cd -- "$(dirname -- "$0")"
exec .venv/bin/python main.py "$@"
EOF
chmod +x "$dest/launch.sh"
mkdir -p "$(dirname "$entry")"
cat > "$entry" <<EOF
[Desktop Entry]
Type=Application
Name=Linux Photo Studio — Epson Edition
Exec="$dest/launch.sh"
Icon=$dest/assets/branding/LPS_Logo_Epson_Transparent.png
Terminal=false
Categories=Graphics;Photography;
EOF
chmod 644 "$entry"
desktop=$(xdg-user-dir DESKTOP 2>/dev/null || true)
if [[ -n "$desktop" && -d "$desktop" && "$desktop" != "$HOME" && ! -e "$desktop/linux-photo-studio.desktop" ]]; then
 cp "$entry" "$desktop/linux-photo-studio.desktop"
 chmod +x "$desktop/linux-photo-studio.desktop"
 gio set "$desktop/linux-photo-studio.desktop" metadata::trusted true 2>/dev/null || true
fi
echo "Installation complete. Open Linux Photo Studio from Applications."
