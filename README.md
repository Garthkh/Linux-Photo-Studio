# Linux Photo Studio — Epson Edition

**Version 0.1.0 — Release Candidate 3**

*Proudly developed on Linux. Created for everyone.*

Linux Photo Studio (LPS) is a dedicated photographic printing
and creative layout application, initially developed and tested
with the Epson Expression Home XP-4200 printer.

## Application preview

![Linux Photo Studio RC3](docs/screenshots/LPS_Main_Page_RC3.png)

[View the complete application screenshot gallery](docs/SCREENSHOTS.md)

## Application studios

- Photo Print
- Photo Layout
- Business Card Studio
- Free Layout Studio
- Printer Test Page

## Features

- Photographic printing and preview.
- Borderless printing where supported by the printer and driver.
- Multiple photographic layout templates.
- Business card design, saving, opening and printing.
- Free-form creative layouts.
- Shared image and thumbnail browsing.
- Background colours, patterns and user-supplied images.
- Editable text with font, colour and positioning controls.
- PDF output and physical printing.
- Cutting guides for applicable layouts.
- Printer capability discovery through CUPS.
- Printer diagnostic and test pages.

## Creative applications

LPS can be used for photographic prints, business cards,
greeting cards, collages, family albums, genealogy pages,
scrapbooks, travel journals and photographic portfolios.

## What's new in RC3

- Consolidated common printing engine.
- Improved printer discovery and capability handling.
- Shared text editing and creative layout services.
- Improved borderless media translation.
- Shared crop-mark generation.
- Improved printer readiness handling.
- Common Ubuntu and macOS application foundation.
- Reduced runtime dependency requirements.
- Permanent automated build verification.
- Updated Debian packaging using system dependencies.

## Installation and platform status

| Platform or method | Status |
| --- | --- |
| Ubuntu Debian package | RC3-3 built; final acceptance pending |
| Native Linux installation | RC3 installer prepared; validation pending |
| Intel macOS | Development tested; replacement installer pending |
| Apple Silicon macOS | Future validation |
| Windows | Future development |
| Flatpak | Deferred |

Release assets will be published following their applicable
distribution and acceptance reviews.

## Reference environment

- Ubuntu 26.04.1 LTS
- Python 3.14.4
- PySide6 Essentials 6.12.0 for native development
- CUPS 2.4.16
- Epson Expression Home XP-4200

The Debian package uses compatible Ubuntu system libraries.

## Documentation

- [Installation](docs/INSTALLATION.md)
- [Debian package](docs/DEBIAN.md)
- [macOS build policy](macos/BUILD_NOTES.md)
- [Flatpak development status](docs/FLATPAK.md)
- [Developer documentation](docs/DEVELOPMENT.md)
- [Application architecture](docs/ARCHITECTURE.md)
- [Known issues](docs/KNOWN_ISSUES.md)
- [Permanent build policy](BUILD_POLICY.md)
- [Third-party components](docs/THIRD_PARTY_NOTICES.md)
- [Artwork licensing register](docs/ARTWORK_LICENSING_REGISTER.md)
- [Release history](CHANGELOG.md)

Expanded user and developer manuals are in preparation.

## Development direction

LPS uses a modular architecture intended to support future
manufacturer-specific editions while retaining a common
application foundation.

Keep it common — keep it modular — keep it simple —
keep it portable.

The Epson Edition remains focused on Epson printers.
Printing through other compatible CUPS queues does not
constitute formal support for other manufacturers.

## Release status

RC3 is a pre-release development milestone.

Feedback from Linux users and testing with additional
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

The Tux penguin is acknowledged in the artwork licensing register.

Linux Photo Studio is not affiliated with, endorsed by
or sponsored by Seiko Epson Corporation.

## Developer

Garth Kay-Hards

*Proudly developed on Linux. Created for everyone.*
