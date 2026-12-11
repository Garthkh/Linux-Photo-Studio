# Debian package installation

## Release Candidate 3

Package:

    linux-photo-studio_0.1.0~rc3-3_all.deb

Reference environment:

- Ubuntu 26.04.1 LTS
- Python 3.14
- Compatible Ubuntu PySide6 system packages
- CUPS 2.4.16

## Installation

When the approved package is published, download it
and verify its published checksum.

From the download directory:

    sudo apt install ./linux-photo-studio_0.1.0~rc3-3_all.deb

Open Linux Photo Studio - Epson Edition
from the Applications menu.

## Removal

    sudo apt remove linux-photo-studio

## Package architecture

- Application: /opt/linux-photo-studio
- Launcher: /usr/bin/linux-photo-studio
- Desktop launcher and application icon
- Licensing documents: /usr/share/doc/linux-photo-studio

The package uses operating system dependencies.
Python, Qt, PySide6, Shiboken6 and CUPS runtimes
are not bundled.

APT may download required system dependencies.

The package is architecture-independent, but
compatible system dependencies are required.

## Verification

11 December 2026:

- RC3-3 package successfully built.
- Package size approximately 9.6 MiB.
- Application contents verified against master source.
- Personal development artwork excluded.
- Licensing documentation included.
- Installation through APT successful.
- Installed package version verified.
- Installed file integrity verified.

Final installed application acceptance remains pending.

## Automated package build

From the repository root:

    bash debian/build-deb.sh

Default output directory:

    dist/

An alternative output directory may be specified
using LPS_PACKAGE_OUTPUT.

The builder verifies required system dependencies,
assembles approved application resources, includes
licensing documentation, checks package contents,
standardises permissions and generates a checksum.

See BUILD_POLICY.md for permanent build requirements.

## Compatibility

Other Linux distributions and hardware architectures
require independent validation.
