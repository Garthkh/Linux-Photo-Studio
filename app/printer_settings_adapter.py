"""Translate GUI selections into verified Epson ESC/P-R options.

This module never submits print jobs.
"""

from pathlib import Path
from epson_module import uses_escpr

from printer_profiles import get_printer_profile
from media_translator import resolve_media
from printer_constraints import validate_constraints


def prepare_driver_settings(
    printer,
    paper,
    borderless,
    paper_type,
    quality,
):
    """Return validated driver options for the direct USB Epson queue."""

    if not uses_escpr(printer):
        raise ValueError("This adapter currently supports XP-4200 only.")

    profile = get_printer_profile(printer)

    if not profile or profile.get("driver") != "ESC/P-R":
        raise ValueError("No matching Epson ESC/P-R profile.")

    requested_media = paper + ("_borderless" if borderless else "")

    import cups

    connection = cups.Connection()
    ppd_path = connection.getPPD(printer)

    if not ppd_path:
        raise RuntimeError("Unable to retrieve printer configuration.")

    try:
        ppd = cups.PPD(ppd_path)
        page_option = ppd.findOption("PageSize")

        if page_option is None:
            raise RuntimeError("Printer does not advertise PageSize.")

        advertised = {
            choice["choice"] for choice in page_option.choices
        }
    finally:
        Path(ppd_path).unlink(missing_ok=True)

    media = resolve_media(printer, requested_media, advertised)

    if media is None:
        raise ValueError("Requested paper size is not supported.")

    combinations = profile["media_type_combinations"]
    media_type = combinations.get((paper_type, quality))

    if media_type is None:
        raise ValueError("Unsupported Epson paper/quality combination.")

    options = {
        "PageSize": media,
        "MediaType": media_type,
    }

    validation = validate_constraints(printer, options)

    if not validation["valid"]:
        raise ValueError("; ".join(validation["errors"]))

    return {
        "printer": printer,
        "media": media,
        "paper_type": media_type,
        "quality": quality,
        "driver_options": options,
        "validated": True,
    }
