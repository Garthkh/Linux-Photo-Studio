# Linux Photo Studio — Epson Edition

**Version 0.1.0 — Release Candidate 2**

Linux Photo Studio (LPS) is a dedicated photographic printing
and creative layout application for Linux, initially developed
and tested with the Epson Expression Home XP-4200 printer.

## Application preview

![Linux Photo Studio RC2](docs/screenshots/LPS_Main_Page_RC2.png)

## Application modules

- Photo Print
- Photo Layout
- Business Card Studio
- Free Layout Studio
- Printer Test Page

## Features

- Photographic printing and preview
- Borderless printing where supported
- Multiple photographic layout templates
- Business card design and printing
- Free-form creative layouts
- Background colours and patterns
- User-supplied background images
- Printer capability detection through CUPS
- Printer diagnostic and test pages

## Installation options

### Phase 1 — Public beta

- Native Linux installation
- Source code distribution

### Phase 2 — Planned binary distributions

- Flatpak installation
- Debian (.deb) installation

All three installation methods have been tested on
Ubuntu 26.04.1 LTS.

The Debian and Flatpak distributions are being retained
for future release following completion of their
bundled dependency licensing review.

## Documentation

- [Installation](docs/INSTALLATION.md)
- [Debian package installation](docs/DEBIAN.md)
- [Flatpak build instructions](docs/FLATPAK.md)
- [Developer documentation](docs/DEVELOPMENT.md)
- [Application architecture](docs/ARCHITECTURE.md)
- [Known issues](docs/KNOWN_ISSUES.md)
- [Third-party components](docs/THIRD_PARTY_NOTICES.md)
- [Release history](CHANGELOG.md)

## Development direction

LPS uses a modular architecture intended to support future
manufacturer-specific editions while retaining a common
application foundation.

## Release status

Version 0.1.0 RC2 is a public beta release candidate.

Initially developed and tested with the Epson
Expression Home XP-4200 on Ubuntu 26.04.1 LTS.

Feedback from Linux users and testing with other
Epson printer models is welcomed.

## Licence

Linux Photo Studio is released under the GNU General Public
License, version 3 (GPL-3.0-only).

See [LICENSE](LICENSE) for the full licence text.

Third-party components and artwork retain their respective
licences and permissions.

See [Third-party components and acknowledgements](docs/THIRD_PARTY_NOTICES.md)
for further information.

## Acknowledgements

VibePrint Studio, developed by crenedecotret, provided
inspiration during the early development of Linux Photo Studio.

Linux Photo Studio is an independently developed application
using Python, PySide6 and its own application architecture.

Linux Photo Studio is not affiliated with, endorsed by
or sponsored by Seiko Epson Corporation.

## Developer

Garth Kay-Hards
