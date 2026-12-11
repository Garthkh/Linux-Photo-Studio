# RC3 Distribution Licensing Review

Linux Photo Studio — Epson Edition
11 December 2026

## Application licensing

LPS is distributed under GPL-3.0-only.

The corresponding application source and build
scripts must accompany or be available with
the public release.

## Ubuntu Debian distribution

The Debian package uses operating system dependencies.

No Python interpreter, Qt runtime, PySide6,
Shiboken6 or CUPS libraries are bundled.

The package includes:

- GNU General Public License version 3
- Copyright information
- Third-party notices
- Permanent build policy

## Native Python distribution

Approved dependencies:

- pycups 2.0.4
- PySide6_Essentials 6.12.0
- Shiboken6 as a required dependency

The minimal isolated environment passed integrated
application testing.

Unnecessary Qt components are excluded under
the permanent build policy.

Automated verification is provided by
scripts/verify_build.py.

## Artwork and resources

See ARTWORK_LICENSING_REGISTER.md.

Project artwork provenance has been recorded.
Tux attribution and Epson non-affiliation notices
are retained.

Personal birthday card artwork has been removed
from the active application and publication source.

## Ubuntu validation completed

- Debian package build
- System dependency verification
- Preliminary package source comparison
- Package permission correction
- RC3-2 installation
- Installed file integrity verification

## Outstanding Ubuntu release requirements

- Rebuild without personal test artwork
- Include artwork licensing register
- Confirm corresponding source availability
- Verify final package contents
- Complete installed application acceptance test
- Generate final release checksums
- Record final distribution approval

## macOS distribution

Separate bundled runtime redistribution review
is required before public distribution.

## Flatpak distribution

Not approved for RC3 public distribution.

## Permanent release policy

No installer may be publicly distributed until
its applicable licensing and distribution review
has been completed.

Retain the review records for future releases.

Reopen settled investigations only when components,
licensing terms or distribution methods change.

## Current status

PUBLICATION HOLD — FINAL VERIFICATION PENDING
