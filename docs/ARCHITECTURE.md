# Application architecture — RC3

LPS uses a modular Python and Qt architecture.

## Integrated application

- main.py: integrated application entry point.
- epson_module.py: Epson-specific functionality.
- common_print_controls.py: shared printing controls.

## Creative studios

- Photo Print
- Photo Layout
- Business Card Studio
- Free Layout Studio
- Printer Test Page

## Shared creative services

The lps_shared directory provides common functionality,
including:

- Thumbnail browsing.
- Background selection.
- Pattern management.
- Colour selection.
- Text editing.
- Crop-mark generation.
- Runtime path management.

Editable text is intended to remain above photographic
and decorative image objects.

Decorative artwork containing text remains an image
object and may be overlapped by other artwork.

## Common printing engine

- printer_discovery.py
- printer_profiles.py
- printer_constraints.py
- printer_readiness.py
- printer_settings_adapter.py
- cups_validator.py
- media_translator.py
- print_job.py
- print_renderer.py
- pdf_renderer.py

The printing engine discovers configured queues,
queries capabilities, validates settings and prepares
print output.

Media translation considers advertised driver identifiers,
including supported borderless and fullbleed formats.

Printer readiness distinguishes applicable non-blocking
advisories from conditions that prevent printing.

## Platform separation

Ubuntu and macOS share the application foundation.

Operating system dependencies, runtime packaging and
installation procedures are managed separately.

Future manufacturer-specific editions should retain
common application functionality while isolating
printer-specific adaptation.

The Epson Edition remains focused on Epson printers.
