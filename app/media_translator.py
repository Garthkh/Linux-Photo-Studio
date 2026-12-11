"""CUPS media identifier translation for Linux Photo Studio.

Capability recognition only.
Does not approve printers or submit print jobs.
"""

from epson_module import KNOWN_MEDIA

def resolve_media(printer, requested, advertised):
    """Return an exact advertised identifier, or None.

    Candidate identifiers are intentionally not treated as
    verified print settings.
    """
    mapping = KNOWN_MEDIA.get(printer, {})
    candidates = [mapping.get(requested)]

    if requested.endswith("_borderless"):
        paper = requested.removesuffix("_borderless")
        candidates.extend((
            paper + ".Borderless",
            paper + ".Fullbleed",
        ))
    else:
        candidates.append(requested)

    for identifier in candidates:
        if isinstance(identifier, str) and identifier in advertised:
            return identifier

    return None



def supports_borderless(printer, paper, advertised):
    """Return True only for an explicitly approved borderless medium."""
    return resolve_media(
        printer,
        paper + "_borderless",
        advertised
    ) is not None


def media_candidates(printer):
    """Return unverified identifiers for further investigation."""
    mapping = KNOWN_MEDIA.get(printer, {})
    return tuple(mapping.get("4x6_candidates", ()))


if __name__ == "__main__":
    assert resolve_media(
        "EPSON_XP_4200_Series_USB",
        "4x6_borderless",
        {"4x6", "4x6.Borderless"},
    ) == "4x6.Borderless"

    assert resolve_media(
        "EPSON_XP_4200_Series_USB",
        "4x6_borderless",
        {"4x6"},
    ) is None

    assert resolve_media(
        "XP-4200",
        "4x6_borderless",
        {"4X6FULL", "T4X6FULL"},
    ) == "T4X6FULL"

    assert resolve_media(
        "XP-4200",
        "4x6",
        {"4X6FULL", "T4X6FULL"},
    ) == "4X6FULL"

    assert resolve_media(
        "XP-4200",
        "5x7_borderless",
        {"2L", "T2L"},
    ) == "T2L"

    assert media_candidates("XP-4200") == ()

    assert resolve_media(
        "Xerox_DocuCentre",
        "4x6",
        {"Photo", "Custom.WIDTHxHEIGHT"},
    ) is None

    print("Approved Epson media translation: PASS")
    print("Missing media rejection: PASS")
    print("Verified Epson media translation: PASS")
    print("Standard and borderless distinction: PASS")
    print("Unknown Xerox media rejection: PASS")
    print("ALL TESTS PASSED")
