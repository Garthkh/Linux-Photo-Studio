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

    if alerts.lower() not in ("none", ""):
        problems.append(f"CUPS reports alerts: {alerts}")

    return {
        "printer": printer,
        "exists": exists,
        "enabled": enabled,
        "accepting": accepts_jobs,
        "alerts": alerts,
        "ready": not problems,
        "problems": problems,
        "status": status,
        "details": details,
    }
