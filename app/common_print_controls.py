from printer_profiles import get_printer_options

def refresh_settings(printer, media, quality):
    data = printer.currentData()
    options = get_printer_options(data['name'] if data else None)
    for combo, key in ((media,'paper_types'),(quality,'print_qualities')):
        old = combo.currentData()
        combo.blockSignals(True)
        try:
            combo.clear()
            for label,value in options[key]: combo.addItem(label,value)
            index = combo.findData(old)
            if index >= 0: combo.setCurrentIndex(index)
        finally: combo.blockSignals(False)
    return options

def bind_settings(printer, media, quality):
    printer.currentIndexChanged.connect(lambda *_: refresh_settings(printer,media,quality))
    refresh_settings(printer,media,quality)
