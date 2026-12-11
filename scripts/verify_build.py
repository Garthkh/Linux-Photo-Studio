#!/usr/bin/env python3
"""LPS permanent distribution dependency verification."""

import argparse
import importlib
import importlib.util
from importlib.metadata import distributions

REQUIRED_MODULES = (
    "cups",
    "shiboken6",
    "PySide6.QtCore",
    "PySide6.QtGui",
    "PySide6.QtWidgets",
    "PySide6.QtPrintSupport",
    "PySide6.QtSvg",
)

EXCLUDED_DISTRIBUTIONS = {
    "pyside6",
    "pyside6-addons",
    "pyside6-webengine",
    "pyside6-pdf",
    "pymupdf",
    "fitz",
}

EXCLUDED_MODULES = (
    "PySide6.QtWebEngine",
    "PySide6.QtWebEngineCore",
    "PySide6.QtWebEngineWidgets",
    "PySide6.QtPdf",
    "PySide6.QtPdfWidgets",
    "fitz",
    "pymupdf",
)

def normalise(name):
    return name.lower().replace("_", "-").replace(".", "-")

def main():
    parser = argparse.ArgumentParser(
        description="LPS distribution dependency verification"
    )
    parser.add_argument(
        "--mode",
        choices=("system", "isolated"),
        default="isolated",
    )
    args = parser.parse_args()
    errors = []

    print("Verification mode:", args.mode)

    print("===== LPS BUILD POLICY VERIFICATION =====")

    print("\nRequired modules:")
    for name in REQUIRED_MODULES:
        try:
            importlib.import_module(name)
            print(f"PASS: {name}")
        except Exception as error:
            errors.append(f"Required module {name}: {error}")

    if args.mode == "system":
        print("\nShared system libraries are permitted.")
        print("Distribution exclusions must be checked")
        print("against the finished Debian package.")

        if errors:
            for error in errors:
                print(f"FAIL: {error}")
            return 1

        print("\n===== SYSTEM DEPENDENCY VERIFICATION PASSED =====")
        return 0

    print("\nExcluded distributions:")
    installed = {
        normalise(d.metadata["Name"])
        for d in distributions()
        if d.metadata.get("Name")
    }

    for name in sorted(EXCLUDED_DISTRIBUTIONS):
        if name in installed:
            errors.append(f"Excluded distribution installed: {name}")
        else:
            print(f"PASS: {name} absent")

    print("\nExcluded modules:")
    for name in EXCLUDED_MODULES:
        try:
            present = importlib.util.find_spec(name) is not None
        except ModuleNotFoundError:
            present = False

        if present:
            errors.append(f"Excluded module available: {name}")
        else:
            print(f"PASS: {name} absent")

    if errors:
        print("\n===== BUILD VERIFICATION FAILED =====")
        for error in errors:
            print(f"FAIL: {error}")
        return 1

    print("\n===== BUILD DEPENDENCY VERIFICATION PASSED =====")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
