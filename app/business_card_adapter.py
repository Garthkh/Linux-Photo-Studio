"""Embed the existing Business Card module in Linux Photo Studio."""

import importlib.util
import sys
from pathlib import Path

from PySide6.QtWidgets import QWidget, QVBoxLayout

MODULE_DIR = (
    Path(__file__).resolve().parent
    / "LPS_Business_Card_v0.2.0"
)


class BusinessCardPage(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)

        if str(MODULE_DIR) not in sys.path:
            sys.path.insert(0, str(MODULE_DIR))

        spec = importlib.util.spec_from_file_location(
            "lps_business_card_v020",
            MODULE_DIR / "app.py"
        )

        module = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = module
        spec.loader.exec_module(module)

        self.business_window = module.MainWindow()

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(self.business_window)
