"""Printer profiles for Linux Photo Studio.

Prototype 004: Epson XP-4200 Series only.

Other printer brands may be added in future editions.
A profile does not authorise submission of print jobs.
"""

from copy import deepcopy


PRINTER_PROFILES = {
    "EPSON_XP_4200_Series_USB": {
        "manufacturer": "Epson",
        "model": "XP-4200 Series",
        "edition": "Epson Edition",
        "validated_for_preparation": True,
        "paper_types": [
            ("Plain Paper", "Stationery"),
            ("Photo Paper", "Photographic"),
            ("Glossy Photo Paper", "PhotographicGlossy"),
            ("High-Gloss Photo Paper", "PhotographicHighGloss"),
            ("Semi-Gloss Photo Paper", "PhotographicSemiGloss"),
            ("Matte Photo Paper", "PhotographicMatte"),
            ("Coated Paper", "StationeryCoated"),
        ],
        "print_qualities": [
            ("Normal", "Normal"),
            ("High", "High"),
        ],
    },
    "XP-4200": {
        "manufacturer": "Epson",
        "model": "XP-4200 Series",
        "edition": "Epson Edition",
        "driver": "ESC/P-R",
        "validated_for_preparation": False,
        "paper_types": [
            ("Epson Matte", "PMMATT"),
        ],
        "print_qualities": [
            ("Standard", "NORMAL"),
            ("High", "HIGH"),
        ],
        "media_type_combinations": {
            ("PMMATT", "NORMAL"): "PMMATT_NORMAL",
            ("PMMATT", "HIGH"): "PMMATT_HIGH",
        },
    }
}


def get_printer_profile(printer_name):
    """Return a copy of a known printer profile, or None."""
    profile = PRINTER_PROFILES.get(printer_name)
    return deepcopy(profile) if profile is not None else None


def is_validated_printer(printer_name):
    """Check whether a queue has a validated preparation profile."""
    profile = get_printer_profile(printer_name)
    return bool(
        profile and profile["validated_for_preparation"]
    )


# LPS_DYNAMIC_PROFILE_OPTIONS_V1
def get_printer_options(printer_name):
    """Return settings for an approved printer, or empty settings."""

    profile = get_printer_profile(printer_name)

    if not profile:
        return {
            "supported": False,
            "paper_types": [],
            "print_qualities": [],
        }

    return {
        "supported": bool(
            profile.get("validated_for_preparation", False)
        ),
        "paper_types": profile["paper_types"],
        "print_qualities": profile["print_qualities"],
    }


if __name__ == "__main__":
    print("LINUX PHOTO STUDIO — PRINTER PROFILE TEST")
    print("-----------------------------------------")

    known = "EPSON_XP_4200_Series_USB"
    unknown = "UNTESTED_PRINTER"

    profile = get_printer_profile(known)

    assert profile is not None
    assert profile["manufacturer"] == "Epson"
    assert is_validated_printer(known)
    assert not is_validated_printer(unknown)
    assert get_printer_profile(unknown) is None

    profile["manufacturer"] = "Changed"
    assert get_printer_profile(known)["manufacturer"] == "Epson"

    print("Known Epson profile: PASS")
    print("Unknown printer rejection: PASS")
    print("Profile copy protection: PASS")
    print("Real printing: DISABLED")
    print("NO PRINT JOB SUBMITTED")
    print("-----------------------------------------")
    print("ALL TESTS PASSED")
