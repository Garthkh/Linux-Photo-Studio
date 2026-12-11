# Third-party components and acknowledgements

Linux Photo Studio — Epson Edition

## Software components

Linux Photo Studio uses the following third-party components:

- Python
- Qt
- PySide6
- Shiboken6
- CUPS / OpenPrinting
- pycups
- Freedesktop Platform and SDK
- Flatpak

These components retain their respective licences.

## VibePrint Studio

VibePrint Studio, developed by crenedecotret, was investigated
during the early stages of Linux Photo Studio development
and provided inspiration for the project.

VibePrint Studio is licensed under the GNU General Public
License, version 3.

https://github.com/crenedecotret/vibeprint

Linux Photo Studio was developed as a separate application
using Python, PySide6 and its own application architecture.

We gratefully acknowledge the inspiration provided by
the VibePrint Studio project.

## Artwork and graphics

The background patterns, application illustrations, branding,
icons and printer measurement graphics were developed
specifically for Linux Photo Studio under the creative
direction of Garth Kay-Hards, with AI-assisted generation
using OpenAI's ChatGPT.

## Tux — Linux penguin

The Linux Photo Studio printer test illustration is
an AI-assisted interpretation inspired by Tux, the
Linux mascot originally created by Larry Ewing
in 1996 using GIMP.

Acknowledgement and appreciation are extended to
Larry Ewing and the GIMP project.

Original artwork reference:

https://commons.wikimedia.org/wiki/File:Tux.png

## Epson trademark

Epson is a trademark of Seiko Epson Corporation.

Linux Photo Studio is an independent project and is not
affiliated with, endorsed by or sponsored by
Seiko Epson Corporation.

The Epson name identifies the intended printer compatibility.

## Distribution licensing

Linux Photo Studio is licensed under GPL-3.0-only.

The native installer obtains its Python dependencies
from their upstream distribution sources.

The RC3 Debian package uses operating system
dependencies and does not bundle Python, Qt, PySide6,
Shiboken6 or CUPS libraries.

The native Python installation uses the approved
dependencies recorded in requirements.txt and
BUILD_POLICY.md.

The Intel macOS distribution contains bundled
runtime components and requires a separate
redistribution review before public release.

The Flatpak packaging remains under development
and is not an approved RC3 distribution.

Collected upstream licence documents and source
references are retained in the licenses directory.

The application branding was created specifically
for Linux Photo Studio. No official Epson logo
artwork was incorporated.
