Linux Photo Studio — Epson Edition
Version 0.1.0 RC3 — Release Candidate
====================================

Proudly developed on Linux. Created for everyone.

REFERENCE ENVIRONMENT

Ubuntu 26.04.1 LTS
Python 3.14.4
PySide6 Essentials 6.12.0
CUPS 2.4.16
Epson Expression Home XP-4200

The Debian package uses compatible system libraries.

APPLICATION STUDIOS

- Photo Print
- Photo Layout
- Business Card Studio
- Free Layout Studio
- Printer Test Page

INSTALLATION

See docs/INSTALLATION.md and docs/DEBIAN.md.

Native installation requires Python 3.14 and an
internet connection to obtain approved dependencies.

From the extracted source directory:

    bash install.sh

Existing native installations are not overwritten.

Start Linux Photo Studio from the Applications menu
or run:

    ~/.local/share/linux-photo-studio/launch.sh

PRINTER REQUIREMENTS

Configure and test your Epson printer through the
operating system before using Linux Photo Studio.

RC3 discovers configured CUPS printer queues and
queries available printer capabilities.

The installer does not change printer configuration.

LICENCE

GNU General Public License version 3 (GPL-3.0-only).

See LICENSE, docs/THIRD_PARTY_NOTICES.md and
docs/ARTWORK_LICENSING_REGISTER.md.

Linux Photo Studio is independent and is not
affiliated with Seiko Epson Corporation.

RELEASE STATUS

RC3 is a pre-release development milestone.
Distribution assets require final release approval.

Intel macOS packaging is under development.
Apple Silicon and Windows validation are planned.
Flatpak distribution is deferred.

Feedback and Epson printer compatibility testing
are welcomed.

Developer: Garth Kay-Hards
