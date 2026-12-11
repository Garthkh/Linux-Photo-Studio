
"""Purple Tux — Developer's Borderless Printing Tests.

REV-012B | 2026-11-26
Embedded LPS QWidget for physical print measurement tests. The host creates
PrinterTestPage; printer discovery, media validation, readiness and submission
remain delegated to the existing shared LPS services. Images are loaded relative
to this module, and generated PDFs are retained in test_prints.
This revision adds gallery guidance and internal documentation only; the
print geometry, driver options and submission path are unchanged.
"""

from datetime import datetime
from pathlib import Path
from lps_shared.runtime_paths import print_output_dir


from PySide6.QtCore import Qt, QSize, QSizeF, QRectF, QMarginsF
from PySide6.QtGui import (
    QColor, QIcon, QImage, QPainter, QPageLayout,
    QPageSize, QPdfWriter, QPixmap,
)
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QComboBox,
    QPushButton, QMessageBox, QScrollArea, QListWidget,
    QListWidgetItem, QFrame,
)

from printer_profiles import get_printer_options, is_validated_printer
from media_translator import resolve_media
from cups_validator import validate_print_options
from printer_readiness import check_printer_readiness, print_confirmation
from print_job import prepare_print_job, submit_print_job
from printer_discovery import discover_printers, preferred_printer
from epson_module import uses_escpr


ROOT = Path(__file__).resolve().parent
IMAGES = ROOT / "assets" / "test_images"

PAPERS = [
    ("4 × 6 inches", "4x6", 101.6, 152.4),
    ("5 × 7 inches", "5x7", 127.0, 177.8),
    ("A5", "A5", 148.0, 210.0),
    ("A4", "A4", 210.0, 297.0),
]


class PrinterTestPage(QWidget):
    """Embedded developer test screen; uses the host application's shared services."""

    def __init__(self, parent=None):
        """Construct the controls, connect selection signals and load images and printers."""
        super().__init__(parent)

        outer = QVBoxLayout(self)
        outer.setSpacing(12)

        title = QLabel("🐧  Developer's Borderless Printing Tests")
        title.setStyleSheet(
            "font-size: 21px; font-weight: bold; color: #7132a5;"
        )
        outer.addWidget(title)

        subtitle = QLabel(
            "Select a printer, paper size and measurement image. "
            "Print one test sheet and inspect the physical result."
        )
        subtitle.setWordWrap(True)
        outer.addWidget(subtitle)

        printer_row = QHBoxLayout()
        printer_row.addWidget(QLabel("Printer:"))

        self.printer = QComboBox()
        self.printer.setMinimumWidth(280)
        printer_row.addWidget(self.printer, 1)

        refresh = QPushButton("Refresh Printers")
        refresh.clicked.connect(self.refresh_printers)
        printer_row.addWidget(refresh)

        outer.addLayout(printer_row)
        settings_row = QHBoxLayout()
        self.media_combo = QComboBox()
        self.quality_combo = QComboBox()
        settings_row.addWidget(QLabel("Paper type:"))
        settings_row.addWidget(self.media_combo)
        settings_row.addWidget(QLabel("Print quality:"))
        settings_row.addWidget(self.quality_combo)
        outer.addLayout(settings_row)

        panels = QHBoxLayout()
        panels.setSpacing(14)
        outer.addLayout(panels, 1)

        # LEFT: Scrollable paper sizes and border modes.
        left = QFrame()
        left.setFrameShape(QFrame.StyledPanel)
        left_layout = QVBoxLayout(left)

        paper_title = QLabel("1. Paper Size and Border Mode")
        paper_title.setStyleSheet("font-weight: bold; font-size: 15px;")
        left_layout.addWidget(paper_title)

        self.paper = QListWidget()
        self.paper.setMinimumWidth(240)
        self.paper.setAlternatingRowColors(True)
        left_layout.addWidget(self.paper, 1)

        panels.addWidget(left, 1)

        # RIGHT: Scrollable measurement-image gallery.
        right = QFrame()
        right.setFrameShape(QFrame.StyledPanel)
        right_layout = QVBoxLayout(right)

        image_title = QLabel("2. Measurement Test Images")
        image_title.setStyleSheet("font-weight: bold; font-size: 15px;")
        right_layout.addWidget(image_title)

        self.gallery = QListWidget()
        self.gallery.setViewMode(QListWidget.IconMode)
        self.gallery.setIconSize(QSize(150, 150))
        self.gallery.setGridSize(QSize(205, 195))
        self.gallery.setResizeMode(QListWidget.Adjust)
        self.gallery.setMovement(QListWidget.Static)
        self.gallery.setWordWrap(True)
        self.gallery.setSpacing(8)
        self.gallery.setSelectionMode(QListWidget.SingleSelection)
        self.gallery.setStyleSheet(
            "QListWidget::item:selected {"
            "background: #d8b5f4; color: #261039;"
            "border: 2px solid #7936b0; border-radius: 7px;}"
        )

        right_layout.addWidget(self.gallery, 1)

        # One shared explanation below the entire measurement gallery.
        guidance = QLabel(
            "These images are made to fit exactly to the borders of the standard "
            "paper sizes. They are a guide to show you where your normal images "
            "will print on the selected paper."
        )
        guidance.setWordWrap(True)
        right_layout.addWidget(guidance)
        panels.addWidget(right, 2)

        self.selected = QLabel("Select a paper size and a test image.")
        self.selected.setWordWrap(True)
        outer.addWidget(self.selected)

        self.print_button = QPushButton("🟣  PRINT TEST")
        self.print_button.setMinimumHeight(54)
        self.print_button.setStyleSheet("""
            QPushButton {
                background-color: #7731aa;
                color: white;
                font-size: 19px;
                font-weight: bold;
                border-radius: 9px;
                padding: 10px 26px;
            }
            QPushButton:hover { background-color: #9144c7; }
            QPushButton:pressed { background-color: #542078; }
        """)
        self.print_button.clicked.connect(self.print_test)
        outer.addWidget(self.print_button)

        self.status = QLabel("")
        self.status.setWordWrap(True)
        outer.addWidget(self.status)

        self.paper.currentItemChanged.connect(self.update_selection)
        self.gallery.currentItemChanged.connect(self.update_selection)
        self.printer.currentIndexChanged.connect(self.printer_changed)

        self.load_images()
        self.refresh_printers()

    def load_images(self):
        """Populate the gallery from readable PNG assets, excluding the comparison illustration and business card images. Store the original path in UserRole for printing."""
        self.gallery.clear()

        for path in sorted(IMAGES.glob("*.png")):
            if path.name in {
                "LPS_Borderless_Cropping_Comparison_CORRECTED.png",
                "LPS_Business_Australian_90x55_Measurement_300dpi.png",
                "LPS_Business_International_85x55_Measurement_300dpi.png",
            }:
                continue
            image = QImage(str(path))
            if image.isNull():
                continue

            thumbnail = QPixmap.fromImage(image).scaled(
                150, 150,
                Qt.KeepAspectRatio,
                Qt.SmoothTransformation,
            )

            label = path.stem.replace("LPS_", "").replace("_", " ")
            item = QListWidgetItem(QIcon(thumbnail), label)
            item.setData(Qt.UserRole, str(path))
            item.setToolTip(path.name)
            self.gallery.addItem(item)

        # Leave the gallery unselected until the user chooses an image.
        self.gallery.selectionModel().clear()

    def refresh_printers(self):
        """Discover validated queues and restore the previous printer where possible. Rebuild the available paper modes after refreshing."""
        previous = self.printer.currentText()

        self.printer.blockSignals(True)
        self.printer.clear()

        for printer in discover_printers():
            name = printer.get("name", "")
            if is_validated_printer(name) or uses_escpr(name):
                self.printer.addItem(name, printer)

        self.printer.blockSignals(False)

        for index in range(self.printer.count()):
            if self.printer.itemText(index) == previous:
                self.printer.setCurrentIndex(index)
                break

        self.printer_changed()

    def printer_changed(self, *_):
        """Resolve advertised media for each supported paper and border mode. Preserve the previous selection when still available."""
        previous = (
            self.paper.currentItem().data(Qt.UserRole)
            if self.paper.currentItem() else None
        )

        from common_print_controls import refresh_settings
        refresh_settings(self.printer, self.media_combo, self.quality_combo)
        self.paper.clear()
        printer = self.printer.currentData()

        if not printer:
            self.status.setText("No validated Epson printer found.")
            return

        name = printer.get("name", "")
        advertised = printer.get("media_sizes", set())

        for label, key, width, height in PAPERS:
            for borderless in (False, True):
                requested = key + "_borderless" if borderless else key
                media = resolve_media(name, requested, advertised)

                if media is None:
                    continue

                mode = "Borderless" if borderless else "With Border"
                item = QListWidgetItem(f"{label}  —  {mode}")
                item.setData(
                    Qt.UserRole,
                    (key, width, height, borderless, media),
                )
                self.paper.addItem(item)

        if previous:
            for index in range(self.paper.count()):
                if self.paper.item(index).data(Qt.UserRole) == previous:
                    self.paper.setCurrentRow(index)
                    break

        if self.paper.currentRow() < 0 and self.paper.count():
            self.paper.setCurrentRow(0)

        self.status.setText(
            f"{self.paper.count()} verified paper/mode combinations "
            f"available for {name}."
        )
        self.update_selection()

    def update_selection(self, *_):
        """Display the current paper and image selection without changing print settings."""
        paper = self.paper.currentItem()
        image = self.gallery.currentItem()

        if paper and image:
            self.selected.setText(
                f"Ready: {paper.text()}  |  {image.text()}"
            )
        else:
            self.selected.setText(
                "Select a supported paper size and a measurement image."
            )

    @staticmethod
    def default_option(options, preferred):
        """Return the first matching option value, falling back to the first available value or None."""
        for label, value in options:
            if preferred.lower() in str(label).lower():
                return value
        return options[0][1] if options else None

    def print_test(self):
        """Validate the selected queue and media, render a 300 dpi PDF and submit one copy. Borderless fills and clips; bordered output fits within a 5 mm inset. Report submission or failure in the existing UI."""
        printer = self.printer.currentData()
        paper_item = self.paper.currentItem()
        image_item = self.gallery.currentItem()

        if not printer or not paper_item or not image_item:
            QMessageBox.warning(
                self, "Printer Test",
                "Select a printer, paper size and measurement image."
            )
            return

        name = printer["name"]
        key, width_mm, height_mm, borderless, media = (
            paper_item.data(Qt.UserRole)
        )
        path = Path(image_item.data(Qt.UserRole))

        # Recheck the media immediately before printing.
        advertised = printer.get("media_sizes", set())
        requested = key + "_borderless" if borderless else key

        if resolve_media(name, requested, advertised) != media:
            QMessageBox.warning(
                self, "Printer Test",
                "This paper setting is no longer verified for the printer."
            )
            return

        try:
            image = QImage(str(path))
            if image.isNull():
                raise ValueError(f"Cannot read image: {path.name}")

            paper_type = self.media_combo.currentData()
            quality = self.quality_combo.currentData()

            driver_options = None

            if uses_escpr(name):
                from printer_settings_adapter import prepare_driver_settings

                settings = prepare_driver_settings(
                    printer=name,
                    paper=key,
                    borderless=borderless,
                    paper_type=paper_type,
                    quality=quality,
                )
                driver_options = settings["driver_options"]
            else:
                validation = validate_print_options(
                    printer=name,
                    media=media,
                    paper_type=paper_type,
                    quality=quality,
                )
                if not validation["valid"]:
                    raise ValueError(
                        "\n".join(validation["errors"])
                    )

            readiness = check_printer_readiness(name)
            if not readiness["ready"]:
                raise RuntimeError(
                    "\n".join(readiness["problems"])
                )

            output = print_output_dir()
            output.mkdir(exist_ok=True)

            filename = output / (
                "purple_tux_test_"
                + datetime.now().strftime("%Y%m%d_%H%M%S_%f")
                + ".pdf"
            )

            writer = QPdfWriter(str(filename))
            writer.setResolution(300)
            writer.setPageSize(
                QPageSize(
                    QSizeF(width_mm, height_mm),
                    QPageSize.Millimeter,
                )
            )
            writer.setPageMargins(
                QMarginsF(0, 0, 0, 0),
                QPageLayout.Millimeter,
            )

            painter = QPainter(writer)
            if not painter.isActive():
                raise RuntimeError("Could not create the test PDF.")

            try:
                width = writer.width()
                height = writer.height()

                painter.fillRect(
                    QRectF(0, 0, width, height),
                    QColor("white"),
                )

                # Borderless fills the sheet, preserving aspect ratio.
                # Standard printing fits within a 5 mm inset.
                margin = 0 if borderless else 5 * 300 / 25.4

                area = QRectF(
                    margin,
                    margin,
                    width - 2 * margin,
                    height - 2 * margin,
                )

                if area.width() <= 0 or area.height() <= 0:
                    raise ValueError("Paper dimensions are too small.")

                scale_x = area.width() / image.width()
                scale_y = area.height() / image.height()
                scale = (
                    max(scale_x, scale_y)
                    if borderless else min(scale_x, scale_y)
                )

                drawn_width = image.width() * scale
                drawn_height = image.height() * scale

                destination = QRectF(
                    area.center().x() - drawn_width / 2,
                    area.center().y() - drawn_height / 2,
                    drawn_width,
                    drawn_height,
                )

                painter.save()
                painter.setClipRect(area)
                painter.drawImage(destination, image)
                painter.restore()
            finally:
                painter.end()

            job = prepare_print_job(
                pdf_path=filename,
                printer=name,
                media=media,
                paper_type=paper_type,
                quality=quality,
                copies=1,
                driver_options=driver_options,
            )

            result = submit_print_job(job)

            self.status.setText(
                f"Submitted: {path.name} — {paper_item.text()} "
                f"— {name}. {result.stdout.strip()}"
            )
            if readiness.get("warnings"):
                QMessageBox.information(self, "Print Job Sent",
                    print_confirmation("Print job submitted.", readiness))

        except Exception as error:
            QMessageBox.critical(
                self,
                "Purple Tux — Printing Error",
                str(error),
            )
            self.status.setText(f"Print failed: {error}")
