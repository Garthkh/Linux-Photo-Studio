# Installation — RC3

## Reference environment

- Ubuntu 26.04.1 LTS
- Python 3.14.4
- PySide6 Essentials 6.12.0
- CUPS 2.4.16
- Wayland desktop session
- Epson Expression Home XP-4200

## Printer preparation

Configure your Epson printer using the operating system
and an appropriate printer driver.

Verify a system test page before using LPS.

Display configured CUPS printer queues with:

    lpstat -p -d

RC3 discovers configured queues and queries their
advertised capabilities.

The available media, quality and borderless options
depend on the printer and installed driver.

## Debian installation

See DEBIAN.md for the RC3-3 Debian package.

Use a published, verified release asset when available.

## Native Linux installation

Install the required system prerequisites:

    sudo apt install python3.14-dev python3.14-venv \
        build-essential libcups2-dev cups cups-client \
        pkg-config libgl1 libegl1 libxcb-cursor0 rsync

An internet connection is required to download
the approved Python dependencies.

Extract the source release and open a terminal
in the extracted directory.

Run:

    bash install.sh

The installer creates a user-local installation:

    ~/.local/share/linux-photo-studio

Existing native installations are not overwritten.

The installer creates a virtual environment, installs
approved dependencies and runs automated verification.

## Starting Linux Photo Studio

Open Linux Photo Studio from the Applications menu.

Alternatively, for a native installation:

    ~/.local/share/linux-photo-studio/launch.sh

Avoid simultaneous native and Debian installations
unless their desktop launchers are managed separately.

## Other platforms

Intel macOS packaging is undergoing final development
and redistribution review.

Apple Silicon and Windows require separate validation.

Flatpak distribution is deferred for RC3.

## Release verification

Verify published release checksums before installation.

The revised native installer requires final acceptance
testing before it is approved for public distribution.
