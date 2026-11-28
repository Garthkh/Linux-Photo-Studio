Linux Photo Studio — Epson Edition
Version 0.1.0 RC2 — Public Beta
=================================

REFERENCE ENVIRONMENT

Ubuntu 26.04.1 LTS
Python 3.14.4
PySide6 6.12.0
CUPS 2.4.16
Epson Expression Home XP-4200

INSTALLATION

See docs/INSTALLATION.md for system prerequisites
and detailed installation instructions.

An internet connection is required to download
the Python dependencies.

From the extracted release directory, run:

    bash install.sh

Existing installations are not overwritten.

Start Linux Photo Studio from the Applications menu
or run:

    ~/.local/share/linux-photo-studio/launch.sh

PRINTER REQUIREMENTS

Configure and test your printer through the Linux
printing system before starting the application.

Recognised CUPS printer queue names:

    EPSON_XP_4200_Series_USB
    XP-4200

Other printer models and queue names have not
been formally validated.

The installer does not change printer configuration.

APPLICATION MODULES

- Photo Print
- Photo Layout
- Business Card Studio
- Free Layout Studio
- Printer Test Page

LICENCE

GNU General Public License version 3 (GPL-3.0-only).

See LICENSE and docs/THIRD_PARTY_NOTICES.md.

Linux Photo Studio is an independent project and
is not affiliated with Seiko Epson Corporation.

RELEASE STATUS

This is a public beta release candidate.

Feedback, bug reports and printer compatibility
testing are welcomed.

Debian and Flatpak distributions are planned
for a subsequent release phase.

Developer: Garth Kay-Hards
