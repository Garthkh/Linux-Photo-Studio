# Linux Photo Studio — Permanent Build Policy

Established: 11 December 2026
Baseline: RC3

## Development principles

Keep it common.
Keep it modular.
Keep it simple.
Keep it portable.

All application changes and functional testing must
take place through the integrated main application.

## Approved Qt modules

- QtCore
- QtGui
- QtWidgets
- QtPrintSupport
- QtSvg

All five are provided by PySide6_Essentials.

Shiboken6 is installed as a required dependency.

## Excluded Python distributions

- PySide6 (full metapackage)
- PySide6_Addons
- PySide6_WebEngine
- PySide6_Pdf
- PyMuPDF
- fitz

## Excluded Qt modules

- QtWebEngine
- QtWebEngineCore
- QtWebEngineWidgets
- QtPdf
- QtPdfWidgets

## PDF functionality

PDF export remains supported through QtGui and
QtPrintSupport.

PDF background import is not a supported feature.

Supported background formats:
SVG, PNG, JPEG, WebP and BMP.

Unused PDF background rendering code is recorded
for future source cleanup.

## Packaging rules

Use system dependencies wherever appropriate.

Do not bundle unnecessary libraries.

Do not distribute development virtual environments,
Python caches, temporary files, backups or private
test material.

Include appropriate application licences and
third-party notices.

Maintain platform-specific packaging requirements
without unnecessarily duplicating application code.

## Verification rules

Validate the approved dependency baseline through
the complete integrated application.

Automate subsequent dependency and packaging checks.

Stop a distribution build if an excluded dependency
is detected.

Reconsider exclusions only when an approved new
feature or platform requirement justifies a change,
or an automated verification check fails.

Do not repeat completed dependency investigations
without a specific reason.

## Release principles

Preserve verified release packages.
Maintain checksums.
Retain GitHub release history.
Do not publish untested installers.

Proudly developed on Linux. Created for everyone.

## Distribution verification modes

System mode:
    python3 scripts/verify_build.py --mode system

Verify required modules in shared operating system
environments. Unrelated system libraries are permitted.

Isolated mode:
    python3 scripts/verify_build.py --mode isolated

Verify required modules and strictly enforce dependency
exclusions in dedicated distribution environments.

Isolated mode is the default.

Debian package contents and declared dependencies must
be checked separately from the shared system environment.

Never uninstall unrelated system libraries merely to
satisfy LPS distribution exclusions.

## Personal artwork and development test images

Personal photographs, greeting cards and unrelated test
artwork must remain outside the application source tree.

Only approved application artwork and purpose-designed
printer measurement graphics may be distributed.

The file test_print_4x6_borderless.png is specifically
excluded from public distributions.

This policy applies to all platforms and future editions.

## Mandatory Debian package permissions

Added 11 December 2026 following the RC3-3 startup failure.

Development file permissions must not be inherited blindly
by the installed application.

The Debian builder must enforce:

- Application and package directories: 755.
- Python source, artwork, templates and documentation: 644.
- Executable application launcher: 755.
- Any future executable or maintainer script must have its
  permissions explicitly assigned and verified.

The build must stop if permission verification fails.

Package integrity checks alone do not establish that an
ordinary user can read and execute the installed application.

Every new Debian package must be installed and launched
as an ordinary user from the desktop before release approval.

RC3-3 failed because lps_shared/text_editor.py inherited
mode 600 and became owned by root during installation.
The permanent packaging correction is introduced in RC3-4.
