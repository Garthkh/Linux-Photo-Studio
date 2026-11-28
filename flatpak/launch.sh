#!/bin/sh
set -e
cd /app/share/linux-photo-studio
exec python3 preview.py "$@"
