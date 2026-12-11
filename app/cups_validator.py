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


def driver_settings(printer, media, paper_type, quality):
    caps = get_printer_capabilities(printer)
    requested = {'PageSize': media}
    if 'MediaType' in caps: requested['MediaType'] = paper_type
    elif paper_type is not None: raise ValueError('Unsupported paper type')
    key = next((k for k in ('cupsPrintQuality','PrintoutMode') if k in caps),None)
    if key and quality is not None: requested[key] = quality
    elif quality is not None: raise ValueError('Unsupported print quality')
    errors = [f'Unsupported {k}: {v}' for k,v in requested.items() if v not in caps.get(k,set())]
    if errors: raise ValueError('; '.join(errors))
    return requested

def validate_print_options(printer, media, paper_type, quality):
    try: driver_settings(printer,media,paper_type,quality)
    except Exception as e: return dict(valid=False,errors=[str(e)])
    return dict(valid=True,errors=[])
