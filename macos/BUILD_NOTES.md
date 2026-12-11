# LPS macOS Build Policy

## RC3 Intel macOS

Target architecture: x86_64
Test platform: macOS Ventura
Python baseline: 3.14.4
PySide6 baseline: 6.10.3

Use the common LPS application source.

Use an isolated build environment containing only
approved runtime dependencies and required build tools.

Use scripts/verify_build.py in isolated mode
before packaging.

The permanent PyInstaller specification must use
portable paths and explicit dependency exclusions.

Do not manually remove required indirect Qt frameworks.

Exclude personal artwork and development test files.

Include applicable licence documents, notices and
artwork acknowledgements.

Verify bundled runtime redistribution obligations,
corresponding source availability and applicable
library replacement requirements.

Record exact build-tool and runtime versions.

Test the complete installed application, including
PDF export and physical Epson printing.

Apple Silicon requires separate build validation.

PUBLICATION HOLD:
Bundled runtime licensing review and final
distribution validation remain outstanding.
