# Installation

## Native reference environment

- Ubuntu 26.04.1 LTS
- Python 3.14.4
- PySide6 6.12.0
- CUPS 2.4.16
- Wayland desktop session

Required Ubuntu packages include:

    sudo apt install python3-dev python3-venv \
        python3.14-dev python3.14-venv build-essential \
        libcups2-dev cups cups-client pkg-config \
        libgl1 libegl1 libxcb-cursor0

From the repository root:

    chmod +x install.sh
    ./install.sh

The installer creates a user-local installation and
desktop launcher.

Configure the printer through the Linux printing system
before starting LPS.

## Flatpak installation

The distributable Flatpak bundle is pending preparation.
See FLATPAK.md for local build and installation instructions.
