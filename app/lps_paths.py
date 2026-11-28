"""Shared writable application directories."""

import os
from pathlib import Path


def print_output_dir():
    base = Path(
        os.environ.get("XDG_DATA_HOME")
        or Path.home() / ".local" / "share"
    )
    output = base / "linux-photo-studio" / "test_prints"
    output.mkdir(parents=True, exist_ok=True)
    return output
