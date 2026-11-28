"""Prepare CUPS print jobs without submitting them."""

from pathlib import Path
import shlex


def prepare_print_job(
    pdf_path,
    printer,
    media,
    paper_type,
    quality,
    copies=1,
    driver_options=None,
):
    """Return a proposed print command. Never execute it."""

    pdf = Path(pdf_path).resolve()

    if not pdf.is_file():
        raise FileNotFoundError(
            f"Print-ready PDF not found: {pdf}"
        )

    if pdf.suffix.lower() != ".pdf":
        raise ValueError("The print file must be a PDF.")

    if not printer or not printer.strip():
        raise ValueError("No printer selected.")

    if not media or not media.strip():
        raise ValueError("No paper size selected.")

    if not paper_type or not paper_type.strip():
        raise ValueError("No paper type selected.")

    if driver_options is None:
        if quality not in ("Normal", "High"):
            raise ValueError("Unsupported print quality.")
    else:
        if not isinstance(driver_options, dict) or not driver_options:
            raise ValueError("Driver options must be a non-empty dictionary.")

        for name, value in driver_options.items():
            if not isinstance(name, str) or not name:
                raise ValueError("Invalid driver option name.")
            if not isinstance(value, str) or not value:
                raise ValueError("Invalid driver option value.")

    if not isinstance(copies, int) or not 1 <= copies <= 99:
        raise ValueError("Copies must be between 1 and 99.")

    command = [
        "lp",
        "-d", printer,
        "-n", str(copies),
    ]

    if driver_options is None:
        options = {
            "PageSize": media,
            "MediaType": paper_type,
            "cupsPrintQuality": quality,
        }
    else:
        options = driver_options

    for name, value in options.items():
        command.extend(["-o", f"{name}={value}"])

    command.extend([
        "-o", "print-scaling=none",
        "-o", "orientation-requested=3",
        str(pdf),
    ])

    return {
        "command": command,
        "display": shlex.join(command),
        "pdf": str(pdf),
        "printer": printer,
        "media": media,
        "paper_type": paper_type,
        "quality": quality,
        "copies": copies,
        "submitted": False,
    }
