"""Read-only CUPS printer discovery for Linux Photo Studio."""
import subprocess
from media_translator import resolve_media
from epson_module import is_preferred_manufacturer, eligible_queue


def run_cups(*args):
    try:
        result = subprocess.run(
            args, capture_output=True, text=True, timeout=8, check=False
        )
        return result.stdout if result.returncode == 0 else ""
    except (OSError, subprocess.TimeoutExpired):
        return ""


def discover_printers():
    output = run_cups("lpstat", "-p")
    printers = []

    for line in output.splitlines():
        if not line.startswith("printer "):
            continue

        name = line.split()[1]
        options = run_cups("lpoptions", "-p", name, "-l")

        if not eligible_queue(name, options):
            continue

        # Collect every advertised paper size, not just one line.
        media_sizes = set()

        for line in options.splitlines():
            if not line.startswith("PageSize/"):
                continue

            _, _, values = line.partition(":")
            for value in values.split():
                media_sizes.add(value.lstrip("*"))

        borderless_4x6 = (
            resolve_media(name, "4x6_borderless", media_sizes)
            is not None
        )

        printers.append({
            "name": name,
            "borderless_4x6": borderless_4x6,
            "media_options": " ".join(sorted(media_sizes)),
            "media_sizes": media_sizes,
            "options_available": bool(options),
        })

    return printers


def preferred_printer(printers):
    borderless = [
        p for p in printers if p["borderless_4x6"]
    ]

    if borderless:
        epson = [
            p for p in borderless
            if is_preferred_manufacturer(p["name"])
        ]
        return (epson or borderless)[0]["name"]

    return printers[0]["name"] if printers else None
