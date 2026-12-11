"""Read-only CUPS printer queue readiness checks."""

import re
import subprocess


def _query_cups(arguments):
    """Run a read-only CUPS status query."""
    result = subprocess.run(
        ["lpstat", *arguments],
        capture_output=True,
        text=True,
        timeout=15,
        check=False,
    )

    if result.returncode != 0:
        raise RuntimeError(
            result.stderr.strip()
            or result.stdout.strip()
            or "CUPS status query failed."
        )

    return result.stdout.strip()


def check_printer_readiness(printer):
    """Check whether a CUPS queue is enabled and accepting jobs."""

    if not isinstance(printer, str) or not printer.strip():
        raise ValueError("A printer name is required.")

    if any(character.isspace() for character in printer):
        raise ValueError("Printer name cannot contain whitespace.")

    status = _query_cups(["-p", printer])
    accepting = _query_cups(["-a", printer])
    details = _query_cups(["-l", "-p", printer])

    status_line = next(
        (
            line for line in status.splitlines()
            if line.startswith(f"printer {printer} ")
        ),
        "",
    )

    accepting_line = next(
        (
            line for line in accepting.splitlines()
            if line.startswith(f"{printer} ")
        ),
        "",
    )

    exists = bool(status_line)

    enabled = (
        exists
        and re.search(
            r"\benabled since\b",
            status_line,
            re.IGNORECASE,
        ) is not None
    )

    accepts_jobs = (
        accepting_line.startswith(
            f"{printer} accepting requests"
        )
    )

    alerts = "unknown"

    for line in details.splitlines():
        if line.strip().startswith("Alerts:"):
            alerts = line.split(":", 1)[1].strip()
            break

    problems = []

    if not exists:
        problems.append("Printer queue was not found.")

    if not enabled:
        problems.append("Printer queue is not enabled.")

    if not accepts_jobs:
        problems.append("Printer queue is not accepting jobs.")

    advisory = {
        "toner-low", "toner-low-warning", "toner-empty-warning",
        "marker-supply-low", "marker-supply-low-warning",
        "marker-supply-empty-warning", "ink-low-warning",
        "ink-empty-warning", "media-low", "media-low-warning",
    }
    active = [a for a in re.split(r"[,\s]+", alerts.lower())
              if a not in ("none", "")]
    warnings = [
        a for a in active
        if a in advisory or a.endswith(("-report", "-warning"))
    ]
    blocking = [a for a in active if a not in warnings]
    if blocking:
        problems.append("CUPS reports alerts: " + ", ".join(blocking))

    return {
        "printer": printer,
        "exists": exists,
        "enabled": enabled,
        "accepting": accepts_jobs,
        "alerts": alerts,
        "ready": not problems,
        "problems": problems,
        "warnings": warnings,
        "status": status,
        "details": details,
    }


def print_confirmation(message, readiness):
    """Append advisory status to a successful submission message."""
    warnings = readiness.get("warnings", [])
    if not warnings:
        return message
    return (message + "\n\nPrinter warning: " + ", ".join(warnings)
            + "\nCheck ink, toner or paper supplies as appropriate. "
              "Print quality or completion may be affected.")
