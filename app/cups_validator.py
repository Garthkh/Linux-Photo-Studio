"""Read-only validation of printer options advertised by CUPS."""

import subprocess


def get_printer_capabilities(printer):
    """Return supported CUPS options without changing printer settings."""

    if not isinstance(printer, str) or not printer.strip():
        raise ValueError("A printer name is required.")

    result = subprocess.run(
        ["lpoptions", "-p", printer, "-l"],
        capture_output=True,
        text=True,
        timeout=15,
        check=False,
    )

    if result.returncode != 0:
        raise RuntimeError(
            "Unable to read printer capabilities: "
            + (result.stderr.strip() or "Unknown CUPS error")
        )

    capabilities = {}

    for line in result.stdout.splitlines():
        if "/" not in line or ":" not in line:
            continue

        option_name = line.split("/", 1)[0].strip()
        values = line.split(":", 1)[1].split()

        capabilities[option_name] = {
            value.lstrip("*") for value in values
        }

    return capabilities


def validate_print_options(
    printer,
    media,
    paper_type,
    quality,
):
    """Check whether CUPS advertises the requested options."""

    capabilities = get_printer_capabilities(printer)

    requested = {
        "PageSize": media,
        "MediaType": paper_type,
        "cupsPrintQuality": quality,
    }

    errors = []

    for option, value in requested.items():
        supported = capabilities.get(option)

        if not supported:
            errors.append(
                f"Printer does not advertise the {option} option."
            )
        elif value not in supported:
            errors.append(
                f"Unsupported {option}: {value}"
            )

    return {
        "valid": not errors,
        "errors": errors,
        "printer": printer,
        "media": media,
        "paper_type": paper_type,
        "quality": quality,
    }
