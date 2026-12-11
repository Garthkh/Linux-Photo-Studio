"""Common capability-derived settings."""
from cups_validator import get_printer_capabilities
from epson_module import PRINTER_PROFILES, eligible_queue
from copy import deepcopy

def get_printer_options(name):
    empty = dict(supported=False, paper_types=[], print_qualities=[])
    if not name: return empty
    try: caps = get_printer_capabilities(name)
    except Exception: return empty
    if not caps.get('PageSize'): return empty
    if not eligible_queue(name, ' '.join(v for vs in caps.values() for v in vs) + (' cupsPrintQuality/' if 'cupsPrintQuality' in caps else '')): return empty
    profile = PRINTER_PROFILES.get(name, {})
    labels = {v:k for k,v in profile.get('paper_types', [])}
    media = caps.get('MediaType', set())
    types = [(labels.get(v,v),v) for v in sorted(media, key=lambda v:(v!='Stationery',v))] if media else [('Printer default',None)]
    q = caps.get('cupsPrintQuality',caps.get('PrintoutMode',set()))
    qualities = [(v,v) for v in ('Normal','High','Draft') if v in q] or [('Printer default',None)]
    return dict(supported=True,paper_types=types,print_qualities=qualities)

def is_validated_printer(name): return get_printer_options(name)['supported']
def get_printer_profile(name): return deepcopy(PRINTER_PROFILES.get(name))
