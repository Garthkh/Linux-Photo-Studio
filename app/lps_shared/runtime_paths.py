"""Common cross-platform writable runtime directories."""

from pathlib import Path
from PySide6.QtCore import QStandardPaths


def print_output_dir():
    """Return a writable directory for generated print files."""
    location = QStandardPaths.writableLocation(
        QStandardPaths.StandardLocation.GenericCacheLocation
    )

    if not location:
        raise RuntimeError("No writable cache location available.")

    directory = Path(location) / "LinuxPhotoStudio" / "test_prints"
    directory.mkdir(parents=True, exist_ok=True)
    return directory
