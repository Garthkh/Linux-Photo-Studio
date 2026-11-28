# Installation

## Native Linux installation — RC2 public beta

### Tested reference environment

- Ubuntu 26.04.1 LTS
- Python 3.14.4
- PySide6 6.12.0
- CUPS 2.4.16
- Wayland desktop session
- Epson Expression Home XP-4200

### System requirements

Required Ubuntu packages include:

    sudo apt install python3-dev python3-venv \
        python3.14-dev python3.14-venv build-essential \
        libcups2-dev cups cups-client pkg-config \
        libgl1 libegl1 libxcb-cursor0

An internet connection is required during installation
to download the Python dependencies.

### Printer preparation

Configure your Epson printer through the Linux printing
system using a suitable driver for your printer model.

Verify that the printer can print a system test page
before starting Linux Photo Studio.

#### Printer queue names

RC2 currently uses printer profiles associated with
the following CUPS printer queue names:

- EPSON_XP_4200_Series_USB
- XP-4200

To display your configured printer queues, run:

    lpstat -p -d

Automatic recognition of alternative queue names
is not yet implemented.

The XP-4200 queue name selects the ESC/P-R printing
route in applicable modules. Queue naming alone
does not guarantee correct driver configuration.

## Installation

Extract the native release archive, open a terminal
in the extracted directory and run:

    chmod +x install.sh
    ./install.sh

The installer creates a user-local installation in:

    ~/.local/share/linux-photo-studio

An application launcher is created automatically.

The installer will not overwrite an existing installation.

### Starting Linux Photo Studio

Open Linux Photo Studio from the Applications menu.

Alternatively, run:

    ~/.local/share/linux-photo-studio/launch.sh

### Other installation methods

Debian and Flatpak installation methods have been
developed and tested but are reserved for Phase 2
of the public release programme.

Their build documentation is retained in the repository.
