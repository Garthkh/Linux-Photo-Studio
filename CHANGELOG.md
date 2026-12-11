# Linux Photo Studio — Release History

## v0.1.0 RC3 — December 2026

### Application development

- Consolidated the common printing engine.
- Improved printer discovery and capability handling.
- Improved media translation for advertised borderless formats.
- Improved handling of non-blocking printer advisories.
- Consolidated shared thumbnail and background services.
- Added shared text editing services.
- Added shared crop-mark generation.
- Improved creative layout functionality.
- Retained Business Card project Save and Open.
- Consolidated the integrated application entry point in main.py.
- Established a common Ubuntu and Intel macOS source foundation.

### Packaging and development

- Established a permanent build and dependency policy.
- Reduced native dependencies to approved components.
- Added automated dependency verification.
- Removed unnecessary Qt components from native requirements.
- Replaced bundled Debian dependencies with system dependencies.
- Built and installed the RC3-3 Debian package.
- Verified packaged application contents against master source.
- Excluded personal development artwork.
- Added artwork provenance and licensing records.
- Prepared portable macOS build resources.

### Release status

Final distribution approval and acceptance testing remain
outstanding. The replacement Intel macOS installer is pending.

---

# v0.1.0 RC2
- Responsive two-column Free Layout gallery.
- Shared background and image selection in Business Card Studio.
- Centre inserted card images; reset both sides of new projects.
- Correct project-open status and RC2 About/version labels.

## 2026-11-28 — RC2 Flatpak development

- Successfully built and installed the Flatpak edition.
- Integrated CUPS command-line printing clients.
- Enabled printer discovery and capability detection.
- Corrected writable print-output directory handling.
- Verified printing from all five application modules.
- Added desktop launcher and AppStream metadata.
- Added application icons in five sizes.
- Successfully rebuilt and launched the branded Flatpak.
- Added developer and installation documentation.
- Added RC2 application screenshot.
- Prepared the GitHub Flatpak build configuration.

Outstanding: clean repository build verification,
native regression testing, final release packaging,
user manuals and licensing review.

## 2026-11-28 — Debian package

- Built amd64 Debian installation package.
- Bundled pinned Python dependencies.
- Successfully installed through APT.
- Verified application launch and printing.
- Added Debian installation documentation.
- Planned independent Linux Mint and Gutenprint testing.
