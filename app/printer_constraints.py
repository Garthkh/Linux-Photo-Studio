"""Read-only printer option constraint validation using pycups."""

from pathlib import Path
import cups


def validate_constraints(printer, requested_options):
    """Validate advertised options and driver-declared conflicts."""

    if not isinstance(printer, str) or not printer.strip():
        raise ValueError("A printer name is required.")

    if not isinstance(requested_options, dict) or not requested_options:
        raise ValueError("Requested options must be a non-empty dictionary.")

    for name, value in requested_options.items():
        if not isinstance(name, str) or not name:
            raise ValueError("Invalid printer option name.")
        if not isinstance(value, str) or not value:
            raise ValueError("Invalid printer option value.")

    try:
        connection = cups.Connection()
        ppd_path = connection.getPPD(printer)
    except cups.IPPError as error:
        return {
            "valid": False,
            "errors": [
                f"Printer unavailable: {printer}. CUPS reports: {error}"
            ],
            "conflicts": None,
            "printer": printer,
        }

    if not ppd_path:
        return {
            "valid": False,
            "errors": [
                f"Unable to obtain printer configuration: {printer}"
            ],
            "conflicts": None,
            "printer": printer,
        }

    try:
        ppd = cups.PPD(ppd_path)
        ppd.markDefaults()

        errors = []

        for name, value in requested_options.items():
            option = ppd.findOption(name)

            if option is None:
                errors.append(
                    f"Printer does not advertise option: {name}"
                )
                continue

            advertised = {
                choice["choice"] for choice in option.choices
            }

            if value not in advertised:
                errors.append(
                    f"Unsupported {name}: {value}"
                )
                continue

            ppd.markOption(name, value)

        if errors:
            return {
                "valid": False,
                "errors": errors,
                "conflicts": None,
                "printer": printer,
            }

        conflicts = ppd.conflicts()

        if conflicts:
            errors.append(
                f"Printer driver reports {conflicts} "
                "conflicting option combination(s)."
            )

        return {
            "valid": not errors,
            "errors": errors,
            "conflicts": conflicts,
            "printer": printer,
        }

    finally:
        Path(ppd_path).unlink(missing_ok=True)


if __name__ == "__main__":
    print("\n========== NUMBER 5 — MISSION 013 ==========")
    print("STEP 42 — PRINTER CONSTRAINT VALIDATOR")
    print("=" * 55)

    printer = "XP-4200"

    tests = [
        (
            "Invalid: Borderless + Letterhead",
            {
                "PageSize": "T4X6FULL",
                "MediaType": "LETTERHEAD_HIGH",
            },
            False,
        ),
        (
            "Valid: Borderless + Epson Matte High",
            {
                "PageSize": "T4X6FULL",
                "MediaType": "PMMATT_HIGH",
            },
            True,
        ),
    ]

    for description, options, expected in tests:
        result = validate_constraints(printer, options)

        print("\nTEST:", description)
        print("Expected valid:", expected)
        print("Actual valid:", result["valid"])
        print("Conflicts:", result["conflicts"])
        print("Errors:", result["errors"])

        assert result["valid"] == expected, (
            f"FAILED: {description}"
        )

        print("RESULT: PASS")

    print("\nALL CONSTRAINT TESTS PASSED")
    print("NO PRINTER SETTINGS CHANGED")
    print("NO PRINT JOB SUBMITTED")
    print("=" * 55)
