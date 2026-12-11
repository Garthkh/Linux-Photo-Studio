"""Epson Edition policy. Existing verified queue mappings retained for REV005A."""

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


KNOWN_MEDIA = {
    "EPSON_XP_4200_Series_USB": {
        "4x6": "4x6",
        "4x6_borderless": "4x6.Borderless",
        "5x7": "5x7",
        "A5": "A5",
        "A4": "A4",
    },
    "XP-4200": {
        "4x6": "4X6FULL",
        "4x6_borderless": "T4X6FULL",
        "5x7": "2L",
        "5x7_borderless": "T2L",
        "A4": "A4",
        "A4_borderless": "TA4",
        "A5": "A5",
    },
}


def uses_escpr(printer):
    return PRINTER_PROFILES.get(printer, {}).get("driver") == "ESC/P-R"

def is_preferred_manufacturer(printer):
    name = printer.upper()
    return "EPSON" in name or "XP-" in name


def eligible_queue(name, options):
    # Exclude the unwanted ESC/P-R interface, not every queue named XP-4200.
    return not (is_preferred_manufacturer(name) and 'PLAIN_NORMAL' in options and 'cupsPrintQuality/' not in options)
