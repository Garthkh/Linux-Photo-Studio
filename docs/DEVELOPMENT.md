# Developer documentation

## Native development

From the repository root:

    python3.14 -m venv .venv
    source .venv/bin/activate
    pip install -r requirements.txt
    pip check
    python app/preview.py

The integrated application entry point is preview.py.
Do not substitute main.py when testing integrated printing.

## Development procedure

1. Preserve a verified backup.
2. Modify the relevant module.
3. Integrate it into the main application.
4. Test through the integrated application.
5. Verify printing and related shared functionality.
6. Update documentation and version history.
7. Commit the verified changes.

Avoid maintaining disconnected module versions.

## Dependencies

Pinned Python versions are recorded in requirements.txt.
Flatpak-specific requirements are documented in FLATPAK.md.

Generated build directories, virtual environments,
downloaded dependencies and personal test prints
must not be committed to GitHub.
