# Application architecture

LPS uses a modular Python and Qt architecture.

## Integrated application

- preview.py: integrated application entry point
- main.py: main application interface

## Creative modules

- Photo Print
- Photo Layout
- Business Card Studio
- Free Layout Studio
- Printer Test Page

## Module integration

- photo_layout_adapter.py
- business_card_adapter.py
- free_layout_adapter.py

## Shared services

- Thumbnail browsing
- Background selection
- Pattern management
- Image preview and rendering
- Writable application directories

## Printing services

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

The CUPS printing interface provides a foundation for
future manufacturer-specific editions.

Future editions should preserve common application
functionality while allowing printer-specific adaptation.
