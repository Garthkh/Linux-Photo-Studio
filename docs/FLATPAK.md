# Flatpak development status

> **RC3 status: DEFERRED**
>
> The following instructions are retained as historical
> RC2 development documentation.
>
> They are not an approved RC3 build procedure.
> The current source entry point, dependency policy,
> packaging configuration and licensing requirements
> must be reconciled before Flatpak development resumes.

---

# Flatpak build instructions

## Reference environment

- Architecture: x86_64
- Flatpak: 1.16.6
- Flatpak Builder: 1.4.8
- Freedesktop Platform and SDK: 25.08
- Runtime Python: 3.13.18
- CUPS client source: 2.4.12

Install Flatpak and Flatpak Builder and configure Flathub.

From the repository root:

    flatpak install flathub org.freedesktop.Platform//25.08 \
        org.freedesktop.Sdk//25.08

    mkdir -p flatpak/dependencies

Download the pinned Python dependencies:

    flatpak run --share=network --filesystem="$PWD" \
        --command=sh org.freedesktop.Sdk//25.08 \
        -c 'python3 -m pip download -r "$1/requirements.txt" -d "$1/flatpak/dependencies"' \
        sh "$PWD"

Build:

    flatpak-builder --user --force-clean \
        --repo=lps-flatpak-repo build-dir \
        flatpak/io.github.Garthkh.LinuxPhotoStudio.yml

Register the local repository:

    flatpak --user remote-add --if-not-exists \
        --no-gpg-verify lps-local \
        "file://$PWD/lps-flatpak-repo"

Install:

    flatpak --user install lps-local \
        io.github.Garthkh.LinuxPhotoStudio

Launch:

    flatpak run io.github.Garthkh.LinuxPhotoStudio

## Printing

The Flatpak includes lp, lpstat, lpoptions and pycups.

CUPS socket access and network access are enabled.
Writable print output uses the XDG data directory.

## Branding

The manifest includes the desktop launcher, AppStream
metadata and application icons in five sizes.

The original local Flatpak build has been tested successfully.
The reorganised GitHub configuration requires a clean build
verification.
