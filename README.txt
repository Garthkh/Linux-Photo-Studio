Linux Photo Studio — Epson Edition v0.1.0 RC2
PRIVATE INSTALLATION TEST — not cleared for public redistribution.
Tested development baseline: Ubuntu 26.04.1, Python 3.14.4, CUPS 2.4.16.
Prerequisites: python3.14, python3.14-venv, python3.14-dev, build-essential, libcups2-dev, cups, cups-client, libgl1, libegl1, libxcb-cursor0, pkg-config. Internet access for pip.
Run bash install.sh from extracted folder. Existing installations are not overwritten. Launch via Applications or ~/.local/share/linux-photo-studio/launch.sh.
The installer and dependency pins are reused from RC1. Source and assets are copied unchanged from the RC2 audit, using the RC1 file inventory plus current shared Python files.
Validated printer queue: EPSON_XP_4200_Series_USB. Other queues/models are not guaranteed. No printer configuration is changed by installer.
Generated print files are stored in the installed application directory/test_prints. Flatpak requires a writable output location and sandbox printing validation.
Python syntax checked; independent RC2 installation and printing not yet tested. Licensing, asset provenance, manual revision and public release approval pending.
