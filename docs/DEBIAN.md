# Debian package installation

## Release Candidate 2

Package: linux-photo-studio_0.1.0~rc2-1_amd64.deb

Reference environment:

- Ubuntu 26.04.1 LTS
- Architecture: amd64
- Python 3.14.4
- PySide6 6.12.0
- CUPS 2.4.16

## Installation

    sudo apt install ./linux-photo-studio_0.1.0~rc2-1_amd64.deb

Open Linux Photo Studio - Epson Edition (DEB)
from the Applications menu.

## Removal

    sudo apt remove linux-photo-studio

## Package architecture

- Application: /opt/linux-photo-studio
- Launcher: /usr/bin/linux-photo-studio
- Bundled Python libraries
- Desktop launcher and application icon
- Writable print output in the user XDG data directory

No Python dependency downloads are required during installation.

## Verification

28 November 2026:

- Debian package successfully built.
- Compressed package size: approximately 194 MiB.
- Installation through APT successful.
- Application launch and printing tested.
- Ubuntu desktop integration successful.

## Outstanding work

- Clean-system dependency verification.
- Independent Linux Mint testing.
- Epson Gutenprint driver compatibility testing.
- Final licensing and redistribution review.

## Automated package build

From the repository root, run:

    ./debian/build-deb.sh

The script prepares the Python build environment,
collects the pinned dependencies, assembles the
application and generates the Debian package.

Output directory: debian-build/

Automated build successfully verified on
Ubuntu 26.04.1 LTS, amd64, 28 November 2026.
