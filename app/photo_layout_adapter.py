"""Load the existing Photo Layout module into the main LPS application."""

import importlib.util
import sys
from pathlib import Path

from PySide6.QtWidgets import QWidget, QVBoxLayout

MODULE_DIR = (
    Path(__file__).resolve().parent
    / "LPS_Photo_Layout_BuiltIn_Patterns_v0.7.5"
)


class PhotoLayoutPage(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)

        if str(MODULE_DIR) not in sys.path:
            sys.path.insert(0, str(MODULE_DIR))

        spec = importlib.util.spec_from_file_location(
            "lps_photo_layout_v075",
            MODULE_DIR / "app.py"
        )
        module = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = module
        spec.loader.exec_module(module)

        self.layout_window = module.MainWindow()

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(self.layout_window)
