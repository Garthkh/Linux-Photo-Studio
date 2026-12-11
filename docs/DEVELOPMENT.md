# Developer documentation — RC3

## Development principles

Keep it common.
Keep it modular.
Keep it simple.
Keep it portable.

Maintain one authoritative integrated application source.

Apply development changes within the integrated
application tree rather than disconnected module copies.

## Native development

From the repository root:

    python3.14 -m venv .venv
    source .venv/bin/activate
    python -m pip install -r requirements.txt
    python -m pip check
    python scripts/verify_build.py --mode isolated
    python app/main.py

The integrated application entry point is main.py.

All functional testing must use the integrated
application, including printing and PDF output.

## Development procedure

1. Preserve a verified backup.
2. Modify the relevant integrated module.
3. Verify shared functionality.
4. Test through main.py.
5. Verify PDF output and physical printing.
6. Update documentation and version history.
7. Commit verified changes.

## Dependencies

See BUILD_POLICY.md for approved dependencies,
permanent exclusions and automated verification.

Platform-specific requirements are maintained separately.

Do not reopen settled dependency investigations unless
a new approved feature or verified failure requires it.

## Cross-platform development

Keep application functionality common wherever possible.

Isolate unavoidable operating system and printer-specific
differences within appropriate modules.

Carry verified common improvements back to the
authoritative application source.

## Repository hygiene

Do not commit virtual environments, downloaded
dependencies, generated build directories, private
documents, personal artwork or development test prints.

## Packaging

See debian/build-deb.sh and macos/build-macos.sh.

The macOS build procedure requires platform validation.
Flatpak packaging is deferred.

All public distributions require applicable licensing,
content verification and acceptance testing.
