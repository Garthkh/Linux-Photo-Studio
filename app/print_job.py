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

    if driver_options is None:
        from cups_validator import driver_settings
        driver_options = driver_settings(printer, media, paper_type, quality)
    if not isinstance(driver_options, dict) or not driver_options:
        raise ValueError('Invalid driver options')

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


def submit_print_job(job):
    """Submit a prepared job using the current CUPS backend.

    Callers retain confirmation, validation and batch error handling.
    """
    from subprocess import run
    return run(
        job["command"], capture_output=True, text=True,
        timeout=60, check=True,
    )
