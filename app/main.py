import sys
from pathlib import Path
from lps_shared.runtime_paths import print_output_dir
from PySide6.QtCore import Qt, QDir, QSize, QRectF
from PySide6.QtGui import QIcon, QPixmap, QPainter, QColor, QPen, QImageReader, QTransform
from PySide6.QtWidgets import QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QFrame, QStackedWidget, QFileDialog, QTreeView, QFileSystemModel, QListWidget, QListWidgetItem, QSplitter, QMessageBox, QGridLayout, QAbstractItemView, QMenu, QComboBox, QSpinBox, QScrollArea
from printer_discovery import discover_printers, preferred_printer
from epson_module import uses_escpr

PHOTO_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff", ".webp"}

PAPER_SIZES = {
    "4 × 6 inches (10 × 15 cm)": (100, 150),
    "5 × 7 inches (13 × 18 cm)": (130, 180),
    "A5": (148, 210),
    "A4": (210, 297),
}

class PaperPreview(QWidget):
    """Displays a physical sheet in portrait-feed position."""

    def __init__(self):
        super().__init__()
        self.photo_path = None
        self.paper_size = (100, 150)
        self.rotation_mode = "Automatic"
        self.fit_mode = "Fit to Page"
        self.borderless = False
        self.setMinimumSize(250, 300)

    def set_photo(self, path):
        self.photo_path = path
        self.update()

    def read_photo(self):
        if not self.photo_path:
            return QPixmap()

        reader = QImageReader(self.photo_path)
        reader.setAutoTransform(True)  # Respect camera EXIF orientation.
        image = reader.read()

        if image.isNull():
            return QPixmap()

        return QPixmap.fromImage(image)

    def rotation_degrees(self, pixmap):
        if self.rotation_mode == "Automatic":
            return 90 if pixmap.width() > pixmap.height() else 0

        return {
            "No rotation": 0,
            "Rotate 90°": 90,
            "Rotate 180°": 180,
            "Rotate 270°": 270,
        }.get(self.rotation_mode, 0)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setRenderHint(QPainter.SmoothPixmapTransform)

        painter.fillRect(self.rect(), QColor("#DCE8F2"))

        width_mm, height_mm = self.paper_size

        # The sheet is always drawn with its short edge at the top.
        available_w = max(100, self.width() - 65)
        available_h = max(100, self.height() - 65)

        scale = min(available_w / width_mm, available_h / height_mm)
        page_w = width_mm * scale
        page_h = height_mm * scale

        x = (self.width() - page_w) / 2
        y = (self.height() - page_h) / 2

        page = QRectF(x, y, page_w, page_h)

        # Subtle paper shadow.
        painter.fillRect(
            page.translated(5, 5),
            QColor("#A7B7C5")
        )

        painter.fillRect(page, QColor("white"))
        painter.setPen(QPen(QColor("#8298AA"), 1))
        painter.drawRect(page)

        margin = 0 if self.borderless else min(page_w, page_h) * 0.055

        printable = page.adjusted(
            margin, margin, -margin, -margin
        )

        pixmap = self.read_photo()

        if pixmap.isNull():
            painter.setPen(QColor("#667C90"))
            painter.drawText(
                printable,
                Qt.AlignCenter,
                "Select a photograph\nto preview"
            )
            painter.end()
            return

        degrees = self.rotation_degrees(pixmap)

        if degrees:
            pixmap = pixmap.transformed(
                QTransform().rotate(degrees),
                Qt.SmoothTransformation
            )

        image_w = pixmap.width()
        image_h = pixmap.height()

        if not image_w or not image_h:
            painter.end()
            return

        if self.fit_mode == "Fill Page":
            ratio = max(
                printable.width() / image_w,
                printable.height() / image_h
            )
        else:
            ratio = min(
                printable.width() / image_w,
                printable.height() / image_h
            )

        draw_w = image_w * ratio
        draw_h = image_h * ratio

        target = QRectF(
            printable.center().x() - draw_w / 2,
            printable.center().y() - draw_h / 2,
            draw_w,
            draw_h
        )

        painter.save()
        painter.setClipRect(printable)
        painter.drawPixmap(target, pixmap, QRectF(pixmap.rect()))
        painter.restore()

        painter.end()

class PhotoStudio(QMainWindow):
    def __init__(self):
        super().__init__()
        self.selected_paths = []
        self.current_mode = "Photo Print"

        self.setStyleSheet("""
            QMainWindow, QWidget {
                background: #E4EFF9;
                color: #20344D;
                font-family: Sans Serif;
                font-size: 16px;
            }
            QLabel#title {
                font-size: 30px;
                font-weight: bold;
            }
            QLabel#subtitle {
                font-size: 18px;
                color: #49627D;
            }
            QLabel#panelTitle {
                font-size: 20px;
                font-weight: bold;
                padding: 8px;
            }
            QFrame#card {
                background: white;
                border: 1px solid #CFDCE9;
                border-radius: 12px;
            }
            QPushButton {
                background: #397CBD;
                color: white;
                border: none;
                border-radius: 9px;
                padding: 12px 17px;
                font-size: 17px;
                font-weight: bold;
            }
            QPushButton:hover { background: #2866A2; }
            QPushButton:disabled { background: #A5B8CB; }
            QPushButton#activity {
                background: white;
                color: #20344D;
                border: 2px solid #CADAEA;
                padding: 25px;
                text-align: left;
                font-size: 23px;
            }
            QPushButton#activity:hover {
                background: #F2F8FE;
                border-color: #397CBD;
            }
            QListWidget, QTreeView {
                background: white;
                border: none;
                font-size: 16px;
                selection-background-color: #CDE5FA;
                selection-color: #20344D;
            }
            QSplitter::handle { background: #CFDCE9; }
        """)

        root = QWidget()
        self.setCentralWidget(root)
        outer = QHBoxLayout(root)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        sidebar = QFrame()
        sidebar.setFixedWidth(225)
        sidebar.setStyleSheet("""
            QFrame { background: #20344D; }
            QLabel { color: white; background: transparent; }
            QPushButton {
                background: transparent;
                color: white;
                text-align: left;
                border-radius: 6px;
                font-size: 17px;
                padding: 14px;
            }
            QPushButton:hover { background: #355575; }
        """)
        side = QVBoxLayout(sidebar)
        side.setContentsMargins(15, 24, 15, 20)
        side.setSpacing(12)
        # LPS_SIDEBAR_MENU_V2
        self.lps_sidebar_menu_button = QPushButton("☰  Menu")
        self.lps_sidebar_menu_button.setObjectName("lpsSidebarMenu")
        self.lps_sidebar_menu_button.setStyleSheet("""
            QPushButton#lpsSidebarMenu {
                background: #355575;
                color: white;
                border: 1px solid #557796;
                border-radius: 6px;
                padding: 8px 10px;
                font-size: 15px;
                font-weight: bold;
                text-align: left;
            }
            QPushButton#lpsSidebarMenu:hover {
                background: #47749D;
            }
        """)
        side.addWidget(self.lps_sidebar_menu_button)
        side.addSpacing(24)


        logo = QLabel("LINUX\nPHOTO STUDIO")
        logo.setStyleSheet("font-size: 23px; font-weight: bold;")
        side.addWidget(logo)
        side.addSpacing(35)

        for name in ("Home", "Photo Print", "Photo Layout", "Free Layout", "Business", "Printer Test"):
            button = QPushButton(name)
            button.clicked.connect(lambda checked=False, n=name: self.navigate(n))
            side.addWidget(button)

        side.addStretch()

        # LPS Epson/Tux branding icon
        from PySide6.QtGui import QPixmap
        icon_label = QLabel()
        icon_label.setAlignment(Qt.AlignCenter)
        icon_path = Path(__file__).resolve().parent / "assets/branding/LPS_Logo_Epson_Transparent.png"
        icon_pixmap = QPixmap(str(icon_path))
        if not icon_pixmap.isNull():
            icon_label.setPixmap(
                icon_pixmap.scaled(
                    190, 190,
                    Qt.KeepAspectRatio,
                    Qt.SmoothTransformation
                )
            )
        side.addWidget(icon_label)
        side.addSpacing(12)

        edition = QLabel("EPSON EDITION\nv0.1.0 — RC3")
        edition.setStyleSheet("font-size: 15px; color: #C4D8EA;")
        side.addWidget(edition)
        outer.addWidget(sidebar)

        self.pages = QStackedWidget()
        outer.addWidget(self.pages, 1)

        self.build_home()
        self.build_browser()
        self.build_placeholder()

        # Integrated Photo Layout v0.7.5
        from photo_layout_adapter import PhotoLayoutPage
        self.photo_layout_page = PhotoLayoutPage()
        self.pages.addWidget(self.photo_layout_page)

        # Integrated Business Card v0.2.0
        from business_card_adapter import BusinessCardPage
        self.business_card_page = BusinessCardPage()
        self.pages.addWidget(self.business_card_page)

        # Integrated Free Layout v0.1.0
        from free_layout_adapter import FreeLayoutPage
        self.free_layout_page = FreeLayoutPage()
        self.pages.addWidget(self.free_layout_page)

        # LPS_PRINTER_TEST_MODULE_V1
        from printer_test_page import PrinterTestPage
        self.printer_test_page = PrinterTestPage()
        self.pages.addWidget(self.printer_test_page)

        self.build_more_page()
        self.pages.setCurrentIndex(0)


        self.setWindowTitle(
            "Linux Photo Studio — Epson Edition | v0.1.0 RC3"
        )

        self.resize(1450, 900)
        self.setMinimumSize(950, 650)

        self.build_preview_page()
        # LPS_PRINTER_TEST_SHARED_PRINTERS_V1
        self.printer_test_page.refresh_printers()
        # LPS_FREE_LAYOUT_PRINT_CONNECTION_V1
        free_page = self.free_layout_page.free_layout_page
        free_page.print_handler = self.handle_free_layout_print_request



        # LPS_PHOTO_LAYOUT_PRINT_CONNECTION_V1
        layout_window = self.photo_layout_page.layout_window
        layout_window.print_requested.connect(
            self.handle_photo_layout_print_request
        )
        layout_window.print_button.setEnabled(True)
        layout_window.print_button.setToolTip(
            'Request printing through Linux Photo Studio.'
        )

        # LPS_APPLICATION_MENU_V1
        self.install_application_menu()

    def build_home(self):
        from PySide6.QtGui import QPainter, QPainterPath, QColor
        from PySide6.QtCore import QRectF
        from PySide6.QtWidgets import QSizePolicy

        class PictureTile(QPushButton):
            def __init__(self, picture, label, parent=None):
                super().__init__(parent)
                self.picture = QPixmap(str(picture))
                if self.picture.isNull():
                    raise RuntimeError("Missing LPS picture: " + str(picture))
                self.setAccessibleName(label)
                self.setToolTip("Open " + label)
                self.setCursor(Qt.PointingHandCursor)
                self.setMinimumHeight(100)
                self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
                self.setStyleSheet("border: none; background: transparent; padding: 0;")

            def paintEvent(self, event):
                painter = QPainter(self)
                painter.setRenderHint(QPainter.Antialiasing, True)
                painter.setRenderHint(QPainter.SmoothPixmapTransform, True)
                bounds = QRectF(self.rect()).adjusted(2, 2, -2, -2)
                shape = QPainterPath()
                shape.addRoundedRect(bounds, 17, 17)
                painter.setClipPath(shape)
                # The whole Design 1 artwork scales to fit, without cropping.
                painter.drawPixmap(bounds.toRect(), self.picture)
                painter.setClipping(False)
                painter.setPen(QColor("#256DB1") if self.underMouse() else QColor("#A8D2F5"))
                painter.setBrush(Qt.NoBrush)
                painter.drawRoundedRect(bounds, 17, 17)
                if self.underMouse():
                    painter.setPen(QColor("#2878C5"))
                    painter.drawRoundedRect(bounds.adjusted(2, 2, -2, -2), 15, 15)

        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(24, 16, 24, 16)
        layout.setSpacing(8)

        title = QLabel("Welcome to Linux Photo Studio")
        title.setObjectName("title")
        layout.addWidget(title)
        subtitle = QLabel("Choose what you would like to create.")
        subtitle.setObjectName("subtitle")
        layout.addWidget(subtitle)

        grid = QGridLayout()
        grid.setHorizontalSpacing(14)
        grid.setVerticalSpacing(10)
        art = Path(__file__).resolve().parent / "assets/home_pictures"
        activities = [
            ("Photo Print", "photo_print.png", 0, 0),
            ("Photo Layout", "photo_layout.png", 0, 1),
            ("Free Layout", "free_layout.png", 1, 0),
            ("Business", "business.png", 1, 1),
            ("Printer Test", "printer_test.png", 2, 0),
        ]
        for name, picture, row, column in activities:
            button = PictureTile(art / picture, name)
            button.clicked.connect(lambda checked=False, n=name: self.navigate(n))
            grid.addWidget(button, row, column)
        grid.setColumnStretch(0, 1)
        grid.setColumnStretch(1, 1)
        for row in range(3):
            grid.setRowStretch(row, 1)
        layout.addLayout(grid, 1)

        more_button = QPushButton("＋  MORE APPLICATIONS")
        more_button.setObjectName("moreApplications")
        more_button.setMinimumHeight(44)
        more_button.setMaximumHeight(48)
        more_button.setStyleSheet("""
            QPushButton#moreApplications {
                background: #6941A5; color: white; border-radius: 11px;
                font-size: 18px; font-weight: bold;
            }
            QPushButton#moreApplications:hover { background: #54318A; }
        """)
        more_button.clicked.connect(lambda: self.navigate("More"))
        layout.addWidget(more_button)
        self.pages.addWidget(page)

    def build_more_page(self):
        """Information about current and possible future LPS applications."""
        self.more_page = QWidget()
        layout = QVBoxLayout(self.more_page)
        layout.setContentsMargins(55, 30, 55, 30)
        layout.setSpacing(14)

        title = QLabel("More LPS Applications")
        title.setObjectName("title")
        layout.addWidget(title)

        def add_section(heading, entries, colour, background):
            card = QFrame()
            card.setStyleSheet(f"QFrame {{ background: {background}; border: 1px solid {colour}; border-radius: 10px; }} QLabel {{ background: transparent; border: none; }}")
            content = QVBoxLayout(card)
            content.setContentsMargins(20, 14, 20, 14)
            content.setSpacing(6)
            label = QLabel(heading)
            label.setWordWrap(True)
            label.setStyleSheet(f"color: {colour}; font-size: 21px; font-weight: bold;")
            content.addWidget(label)
            for name, description in entries:
                content.addSpacing(5)
                name_label = QLabel(name)
                name_label.setWordWrap(True)
                name_label.setStyleSheet("font-size: 18px; font-weight: bold; color: #20364d;")
                content.addWidget(name_label)
                detail = QLabel(description)
                detail.setWordWrap(True)
                content.addWidget(detail)
            layout.addWidget(card)

        add_section("Future LPS Applications We Are Considering", [
            ("Calendar Studio Magic", "Design and print personalised photographic calendars."),
            ("Future Printer Editions", "We hope to extend Linux Photo Studio to support other printer manufacturers."),
            ("Cross-Platform Development", "Development is extending beyond Linux to macOS, with Windows planned for the future."),
        ], "#28577d", "#ffffff")
        add_section("Already Completed and Available on GitHub", [
            ("LPS — Label & Gift Tag Studio Magic", "Create personalised photographic labels, decorative gift tags and digital rubber stamps."),
        ], "#276749", "#eef8f0")

        motto = QLabel("Proudly developed on Linux. Created for everyone.")
        motto.setWordWrap(True)
        motto.setStyleSheet("font-style: italic; color: #28577d;")
        layout.addWidget(motto)
        layout.addStretch()

        back_button = QPushButton("◀  BACK TO HOME")
        back_button.setMinimumHeight(55)
        back_button.clicked.connect(lambda: self.navigate("Home"))
        layout.addWidget(back_button)
        self.pages.addWidget(self.more_page)

    def make_panel(self, title, widget):
        panel = QFrame()
        panel.setObjectName("card")
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(10, 10, 10, 10)

        heading = QLabel(title)
        heading.setObjectName("panelTitle")
        layout.addWidget(heading)
        layout.addWidget(widget, 1)
        return panel

    def build_browser(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(25, 25, 25, 25)
        layout.setSpacing(15)

        self.browser_title = QLabel("Photo Print — Select Photographs")
        self.browser_title.setObjectName("title")
        layout.addWidget(self.browser_title)

        hint = QLabel("Choose a folder, select photographs, then add them to your printing list.")
        hint.setObjectName("subtitle")
        hint.setWordWrap(True)
        layout.addWidget(hint)

        self.folder_model = QFileSystemModel()
        self.folder_model.setRootPath(QDir.rootPath())
        self.folder_model.setFilter(QDir.AllDirs | QDir.NoDotAndDotDot | QDir.Drives)

        self.folder_tree = QTreeView()
        self.folder_tree.setModel(self.folder_model)
        self.folder_tree.setHeaderHidden(True)
        for column in (1, 2, 3):
            self.folder_tree.hideColumn(column)
        self.folder_tree.clicked.connect(self.folder_clicked)

        self.photo_list = QListWidget()
        self.photo_list.setViewMode(QListWidget.IconMode)
        self.photo_list.setIconSize(QSize(145, 125))
        self.photo_list.setGridSize(QSize(175, 175))
        self.photo_list.setResizeMode(QListWidget.Adjust)
        self.photo_list.setMovement(QListWidget.Static)
        self.photo_list.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.photo_list.setSpacing(8)
        self.photo_list.itemDoubleClicked.connect(lambda item: self.add_photos())

        self.selected_list = QListWidget()
        self.selected_list.setIconSize(QSize(65, 65))
        self.selected_list.setSelectionMode(QAbstractItemView.SingleSelection)

        folder_panel = self.make_panel("1. Folders", self.folder_tree)

        photo_widget = QWidget()
        photo_layout = QVBoxLayout(photo_widget)
        photo_layout.setContentsMargins(0, 0, 0, 0)
        photo_layout.addWidget(self.photo_list, 1)

        add_button = QPushButton("Add Selected Photos  →")
        add_button.clicked.connect(self.add_photos)
        photo_layout.addWidget(add_button)
        photo_panel = self.make_panel("2. Photo Thumbnails", photo_widget)

        selected_widget = QWidget()
        selected_layout = QVBoxLayout(selected_widget)
        selected_layout.setContentsMargins(0, 0, 0, 0)
        selected_layout.addWidget(self.selected_list, 1)

        controls = QHBoxLayout()
        for label, action in (
            ("↑ Up", self.move_up),
            ("↓ Down", self.move_down),
            ("Remove", self.remove_photo),
        ):
            button = QPushButton(label)
            button.clicked.connect(action)
            controls.addWidget(button)
        selected_layout.addLayout(controls)

        self.count_label = QLabel("0 photographs selected")
        self.count_label.setStyleSheet("font-size: 17px; padding: 8px;")
        selected_layout.addWidget(self.count_label)
        selected_panel = self.make_panel("3. Selected Photos", selected_widget)

        splitter = QSplitter(Qt.Horizontal)
        splitter.addWidget(folder_panel)
        splitter.addWidget(photo_panel)
        splitter.addWidget(selected_panel)
        splitter.setChildrenCollapsible(False)
        splitter.setSizes([300, 570, 350])
        layout.addWidget(splitter, 1)

        bottom = QHBoxLayout()
        back = QPushButton("← Back to Home")
        back.clicked.connect(lambda: self.pages.setCurrentIndex(0))
        bottom.addWidget(back)
        bottom.addStretch()

        next_button = QPushButton("Continue →")
        next_button.clicked.connect(self.continue_project)
        bottom.addWidget(next_button)
        layout.addLayout(bottom)

        self.pages.addWidget(page)

        pictures = Path.home() / "Pictures"
        starting_folder = pictures if pictures.is_dir() else Path.home()
        index = self.folder_model.index(str(starting_folder))
        self.folder_tree.setRootIndex(self.folder_model.index(str(Path.home())))
        self.folder_tree.setCurrentIndex(index)
        self.folder_tree.scrollTo(index)
        self.load_folder(starting_folder)

    def build_placeholder(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(55, 45, 55, 45)

        heading = QLabel("Business Printing")
        heading.setObjectName("title")
        layout.addWidget(heading)

        message = QLabel("This activity will be developed in a later prototype.")
        message.setObjectName("subtitle")
        layout.addWidget(message)

        layout.addSpacing(25)
        back = QPushButton("← Back to Home")
        back.clicked.connect(lambda: self.pages.setCurrentIndex(0))
        layout.addWidget(back, alignment=Qt.AlignLeft)
        layout.addStretch()

        self.pages.addWidget(page)

    def navigate(self, name):
        if name == "Home":
            self.pages.setCurrentIndex(0)
        elif name == "More":
            self.pages.setCurrentWidget(self.more_page)
        elif name == "Photo Print":
            self.current_mode = name
            self.browser_title.setText(f"{name} — Select Photographs")
            self.pages.setCurrentIndex(1)
        elif name == "Photo Layout":
            self.pages.setCurrentIndex(3)
        elif name == "Free Layout":
            self.pages.setCurrentIndex(5)
        elif name == "Business":
            self.pages.setCurrentIndex(4)
        elif name == "Printer Test":
            self.pages.setCurrentWidget(self.printer_test_page)
        elif name == "Open Project":
            filename, _ = QFileDialog.getOpenFileName(
                self, "Open Project", str(Path.home()),
                "Project Files (*.json *.lps);;All Files (*)"
            )
            if filename:
                QMessageBox.information(
                    self, "Open Project",
                    "Project loading will be added in a later prototype.\n\n"
                    f"Selected file:\n{filename}"
                )

    def folder_clicked(self, index):
        path = self.folder_model.filePath(index)
        self.load_folder(Path(path))

    def load_folder(self, folder):
        self.photo_list.clear()
        if not folder.is_dir():
            return

        try:
            files = sorted(
                (p for p in folder.iterdir()
                 if p.is_file() and p.suffix.lower() in PHOTO_EXTENSIONS),
                key=lambda p: p.name.lower()
            )
        except (OSError, PermissionError):
            return

        for path in files:
            pixmap = QPixmap(str(path))
            if pixmap.isNull():
                continue

            thumbnail = pixmap.scaled(
                145, 125, Qt.KeepAspectRatio, Qt.SmoothTransformation
            )
            item = QListWidgetItem(QIcon(thumbnail), path.name)
            item.setData(Qt.UserRole, str(path))
            item.setToolTip(str(path))
            item.setTextAlignment(Qt.AlignHCenter)
            self.photo_list.addItem(item)

    def add_photos(self):
        for item in self.photo_list.selectedItems():
            path = item.data(Qt.UserRole)
            if path not in self.selected_paths:
                self.selected_paths.append(path)
                selected_item = QListWidgetItem(item.icon(), Path(path).name)
                selected_item.setData(Qt.UserRole, path)
                selected_item.setToolTip(path)
                self.selected_list.addItem(selected_item)

        self.update_count()

    def remove_photo(self):
        row = self.selected_list.currentRow()
        if row < 0:
            return

        self.selected_list.takeItem(row)
        self.selected_paths.pop(row)
        self.update_count()

    def move_up(self):
        self.move_selected(-1)

    def move_down(self):
        self.move_selected(1)

    def move_selected(self, direction):
        row = self.selected_list.currentRow()
        target = row + direction
        if row < 0 or target < 0 or target >= self.selected_list.count():
            return

        item = self.selected_list.takeItem(row)
        self.selected_list.insertItem(target, item)
        self.selected_list.setCurrentRow(target)

        self.selected_paths[row], self.selected_paths[target] = (
            self.selected_paths[target], self.selected_paths[row]
        )

    def update_count(self):
        count = len(self.selected_paths)
        word = "photograph" if count == 1 else "photographs"
        self.count_label.setText(f"{count} {word} selected")

    def handle_photo_layout_print_request(self, layout_window):
        """Photo Layout print settings — shared printer controls."""
        from PySide6.QtWidgets import (
            QDialog, QVBoxLayout, QFormLayout, QComboBox,
            QSpinBox, QDialogButtonBox, QLabel, QMessageBox
        )

        dialog = QDialog(self)
        dialog.setWindowTitle("Photo Layout — Print Settings")
        dialog.setMinimumWidth(400)

        outer = QVBoxLayout(dialog)
        form = QFormLayout()
        outer.addLayout(form)

        printer_combo = QComboBox()
        for index in range(self.printer_combo.count()):
            printer_combo.addItem(
                self.printer_combo.itemText(index),
                self.printer_combo.itemData(index)
            )
        printer_combo.setCurrentIndex(self.printer_combo.currentIndex())

        paper_type = QComboBox()
        for index in range(self.paper_type_combo.count()):
            paper_type.addItem(
                self.paper_type_combo.itemText(index),
                self.paper_type_combo.itemData(index)
            )
        paper_type.setCurrentIndex(self.paper_type_combo.currentIndex())

        quality = QComboBox()
        for index in range(self.quality_combo.count()):
            quality.addItem(
                self.quality_combo.itemText(index),
                self.quality_combo.itemData(index)
            )
        quality.setCurrentIndex(self.quality_combo.currentIndex())

        copies = QSpinBox()
        copies.setRange(1, 99)
        copies.setValue(self.copies_spin.value())

        from common_print_controls import bind_settings
        bind_settings(printer_combo, paper_type, quality)
        form.addRow("Printer:", printer_combo)
        form.addRow("Paper type:", paper_type)
        form.addRow("Print quality:", quality)
        form.addRow("Copies:", copies)

        outer.addWidget(QLabel(
            "Paper size and orientation come from Photo Layout."
        ))

        buttons = QDialogButtonBox(
            QDialogButtonBox.Ok | QDialogButtonBox.Cancel
        )
        buttons.button(QDialogButtonBox.Ok).setText("Print")
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        outer.addWidget(buttons)

        if dialog.exec() != QDialog.Accepted:
            return

        # LPS_PHOTO_LAYOUT_SHARED_PRINT_V1
        from datetime import datetime
        from pathlib import Path

        from PySide6.QtCore import QRectF, QSizeF, QMarginsF
        from PySide6.QtGui import QPdfWriter, QPageSize, QPageLayout, QPainter
        from printer_profiles import is_validated_printer
        from media_translator import resolve_media
        from cups_validator import validate_print_options
        from printer_readiness import check_printer_readiness, print_confirmation
        from print_job import prepare_print_job, submit_print_job

        printer = printer_combo.currentData()
        if not printer:
            QMessageBox.warning(self, "Printer", "No printer selected.")
            return

        printer_name = printer.get("name", "")
        escpr_route = uses_escpr(printer_name)

        if not is_validated_printer(printer_name) and not escpr_route:
            QMessageBox.warning(
                self, "Printer not validated",
                "This printer does not have an approved printing profile."
            )
            return

        drawing = layout_window.drawing
        width_mm = drawing.paper_width_mm
        height_mm = drawing.paper_height_mm

        paper_sizes = {
            (210, 297): "A4",
            (148, 210): "A5",
            (102, 152): "4x6",
            (127, 178): "5x7",
        }

        paper = paper_sizes.get((width_mm, height_mm))
        if not paper:
            QMessageBox.warning(
                self, "Paper size",
                "This layout paper size is not supported."
            )
            return

        # Use borderless only if the selected printer supports it.
        borderless = (
            self.border_combo.currentText() == "Borderless Preview"
        )

        if borderless and not resolve_media(printer_name, paper + "_borderless", printer.get("media_sizes", set())):
            borderless = False
        requested = paper + ("_borderless" if borderless else "")
        media = resolve_media(
            printer_name,
            requested,
            printer.get("media_sizes", set())
        )

        if media is None:
            QMessageBox.warning(
                self, "Unsupported media",
                f"No validated printer media for {requested}."
            )
            return

        selected_type = paper_type.currentData()
        selected_quality = quality.currentData()
        selected_copies = copies.value()

        driver_options = None

        try:
            if escpr_route:
                from printer_settings_adapter import prepare_driver_settings
                settings = prepare_driver_settings(
                    printer=printer_name,
                    paper=paper,
                    borderless=borderless,
                    paper_type=selected_type,
                    quality=selected_quality,
                )
                driver_options = settings["driver_options"]
            else:
                validation = validate_print_options(
                    printer=printer_name,
                    media=media,
                    paper_type=selected_type,
                    quality=selected_quality,
                )
                if not validation["valid"]:
                    raise ValueError("\n".join(validation["errors"]))

            readiness = check_printer_readiness(printer_name)
            if not readiness["ready"]:
                raise RuntimeError("\n".join(readiness["problems"]))

        except Exception as error:
            QMessageBox.warning(
                self, "Print validation failed",
                str(error) + "\n\nNothing has been printed."
            )
            return

        pages = [
            page for page in layout_window.page_manager.pages
            if any(
                isinstance(data, dict)
                and data.get("pixmap") is not None
                and not data["pixmap"].isNull()
                for data in page.values()
            )
        ]

        if not pages:
            QMessageBox.information(
                self, "Empty layout",
                "Please add photographs before printing."
            )
            return

        orientation = "Landscape" if drawing.landscape else "Portrait"

        confirmation = QMessageBox.question(
            self,
            "Confirm Photo Layout Printing",
            f"Printer: {printer_name}\n"
            f"Paper: {paper} ({orientation})\n"
            f"Borderless: {'Yes' if borderless else 'No'}\n"
            f"Pages: {len(pages)}\n"
            f"Copies: {selected_copies}\n\n"
            "Send this layout to the printer?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )

        if confirmation != QMessageBox.Yes:
            return

        output_dir = print_output_dir()
        output_dir.mkdir(parents=True, exist_ok=True)

        submitted = 0

        for page_number, page_data in enumerate(pages, 1):
            try:
                image = drawing.render_print_image(
                    photos=page_data,
                    dpi=300
                )

                if image.isNull():
                    raise RuntimeError("Layout renderer returned an empty image.")

                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
                pdf_path = output_dir / (
                    f"photo_layout_{timestamp}_{page_number}.pdf"
                )

                pdf_width = height_mm if drawing.landscape else width_mm
                pdf_height = width_mm if drawing.landscape else height_mm

                writer = QPdfWriter(str(pdf_path))
                writer.setResolution(300)
                writer.setPageSize(
                    QPageSize(
                        QSizeF(pdf_width, pdf_height),
                        QPageSize.Millimeter
                    )
                )
                writer.setPageMargins(
                    QMarginsF(0, 0, 0, 0),
                    QPageLayout.Millimeter
                )

                painter = QPainter(writer)
                if not painter.isActive():
                    raise RuntimeError("Unable to create printable PDF.")

                try:
                    painter.drawImage(
                        QRectF(0, 0, writer.width(), writer.height()),
                        image
                    )
                finally:
                    painter.end()

                job = prepare_print_job(
                    pdf_path=pdf_path,
                    printer=printer_name,
                    media=media,
                    paper_type=selected_type,
                    quality=selected_quality,
                    copies=selected_copies,
                    driver_options=driver_options,
                )

                result = submit_print_job(job)

                submitted += 1
                print(
                    f"Photo Layout page {page_number}: "
                    f"{result.stdout.strip()}"
                )

            except Exception as error:
                QMessageBox.critical(
                    self,
                    "Photo Layout Printing Interrupted",
                    f"Page {page_number} failed.\n\n"
                    f"{error}\n\n"
                    f"Pages already submitted: {submitted}"
                )
                return

        QMessageBox.information(
            self,
            "Photo Layout Printing",
            print_confirmation(f"Submitted {submitted} page(s) to {printer_name}.\n\n"
            "Check the printer for the finished output.", readiness)
        )

    def handle_free_layout_print_request(self, free_page):
        """Print Free Layout using the existing validated LPS print system."""
        from pathlib import Path
        from datetime import datetime


        from PySide6.QtCore import QRectF, QSizeF, QMarginsF
        from PySide6.QtGui import QPainter, QPdfWriter, QPageSize, QPageLayout
        from PySide6.QtWidgets import (
            QDialog, QVBoxLayout, QFormLayout, QComboBox,
            QSpinBox, QDialogButtonBox, QLabel, QMessageBox
        )

        from printer_profiles import is_validated_printer
        from media_translator import resolve_media
        from cups_validator import validate_print_options
        from printer_readiness import check_printer_readiness, print_confirmation
        from print_job import prepare_print_job, submit_print_job

        canvas = free_page.canvas

        if not canvas.images:
            QMessageBox.information(
                self, "Free Layout", "Please add photographs before printing."
            )
            return

        dialog = QDialog(self)
        dialog.setWindowTitle("Free Layout — Print Settings")
        dialog.setMinimumWidth(400)

        outer = QVBoxLayout(dialog)
        form = QFormLayout()
        outer.addLayout(form)

        def copy_combo(original):
            combo = QComboBox()
            for index in range(original.count()):
                combo.addItem(
                    original.itemText(index),
                    original.itemData(index)
                )
            combo.setCurrentIndex(original.currentIndex())
            return combo

        printer_combo = copy_combo(self.printer_combo)
        paper_type = copy_combo(self.paper_type_combo)
        quality = copy_combo(self.quality_combo)

        copies = QSpinBox()
        copies.setRange(1, 99)
        copies.setValue(1)

        from common_print_controls import bind_settings
        bind_settings(printer_combo, paper_type, quality)
        form.addRow("Printer:", printer_combo)
        form.addRow("Paper type:", paper_type)
        form.addRow("Print quality:", quality)
        form.addRow("Copies:", copies)

        outer.addWidget(QLabel(
            "Paper size and orientation come from Free Layout."
        ))

        buttons = QDialogButtonBox(
            QDialogButtonBox.Ok | QDialogButtonBox.Cancel
        )
        buttons.button(QDialogButtonBox.Ok).setText("Print")
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        outer.addWidget(buttons)

        if dialog.exec() != QDialog.Accepted:
            return

        printer = printer_combo.currentData()
        if not printer:
            QMessageBox.warning(self, "Printer", "No printer selected.")
            return

        printer_name = printer.get("name", "")
        escpr_route = uses_escpr(printer_name)

        if not is_validated_printer(printer_name) and not escpr_route:
            QMessageBox.warning(
                self, "Printer not validated",
                "This printer does not have an approved printing profile."
            )
            return

        width_mm, height_mm = canvas.page_mm

        paper_sizes = {
            (210, 297): "A4",
            (297, 210): "A4",
            (148, 210): "A5",
            (210, 148): "A5",
            (102, 152): "4x6",
            (152, 102): "4x6",
            (127, 178): "5x7",
            (178, 127): "5x7",
            # Exact inch-to-millimetre dimensions used by Free Layout.
            (101.6, 152.4): "4x6",
            (152.4, 101.6): "4x6",
            (127, 177.8): "5x7",
            (177.8, 127): "5x7",
        }

        paper = paper_sizes.get((width_mm, height_mm))

        if paper is None:
            QMessageBox.warning(
                self, "Paper size",
                "This Free Layout paper size is not supported."
            )
            return

        # Free Layout prints standard pages, not borderless.
        media = resolve_media(
            printer_name,
            paper,
            printer.get("media_sizes", set())
        )

        if media is None:
            QMessageBox.warning(
                self, "Unsupported media",
                f"No validated media identifier for {paper}."
            )
            return

        selected_type = paper_type.currentData()
        selected_quality = quality.currentData()
        selected_copies = copies.value()

        driver_options = None

        try:
            if escpr_route:
                from printer_settings_adapter import prepare_driver_settings
                settings = prepare_driver_settings(
                    printer=printer_name,
                    paper=paper,
                    borderless=False,
                    paper_type=selected_type,
                    quality=selected_quality,
                )
                driver_options = settings["driver_options"]
            else:
                validation = validate_print_options(
                    printer=printer_name,
                    media=media,
                    paper_type=selected_type,
                    quality=selected_quality,
                )
                if not validation["valid"]:
                    raise ValueError("\n".join(validation["errors"]))

            readiness = check_printer_readiness(printer_name)
            if not readiness["ready"]:
                raise RuntimeError("\n".join(readiness["problems"]))

        except Exception as error:
            QMessageBox.warning(
                self, "Print validation failed",
                str(error) + "\n\nNothing has been printed."
            )
            return

        confirmation = QMessageBox.question(
            self,
            "Confirm Free Layout Printing",
            f"Printer: {printer_name}\n"
            f"Paper: {paper}\n"
            f"Orientation: {free_page.orientation.currentText()}\n"
            f"Copies: {selected_copies}\n\n"
            "Send this layout to the printer?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )

        if confirmation != QMessageBox.Yes:
            return

        try:
            output_dir = print_output_dir()
            output_dir.mkdir(parents=True, exist_ok=True)

            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
            pdf_path = output_dir / f"free_layout_{timestamp}.pdf"

            writer = QPdfWriter(str(pdf_path))
            writer.setResolution(300)
            writer.setPageSize(
                QPageSize(
                    QSizeF(width_mm, height_mm),
                    QPageSize.Millimeter
                )
            )
            writer.setPageMargins(
                QMarginsF(0, 0, 0, 0),
                QPageLayout.Millimeter
            )

            painter = QPainter(writer)
            if not painter.isActive():
                raise RuntimeError("Unable to create printable PDF.")

#            try:
#                from LPS_Free_Layout_v0_1_1 import MM_SCALE
#            except ImportError:
#                MM_SCALE = None

            try:
                # The scene page starts at (0, 0). Exclude the grey
                # workspace surrounding it.
                page_rect = canvas.page.rect()

                canvas.scene().render(
                    painter,
                    QRectF(0, 0, writer.width(), writer.height()),
                    page_rect,
                )
            finally:
                painter.end()

            job = prepare_print_job(
                pdf_path=pdf_path,
                printer=printer_name,
                media=media,
                paper_type=selected_type,
                quality=selected_quality,
                copies=selected_copies,
                driver_options=driver_options,
            )

            result = submit_print_job(job)

        except Exception as error:
            QMessageBox.critical(
                self,
                "Free Layout Printing Failed",
                str(error) + "\n\nNo successful submission confirmed."
            )
            return

        QMessageBox.information(
            self,
            "Free Layout Printing",
            print_confirmation(f"Print job submitted to {printer_name}.\n\n"
            "Check the printer for the finished page.", readiness)
        )

    def install_application_menu(self):
        """Attach the application menu to the sidebar button."""
        from PySide6.QtWidgets import QMenu

        self.lps_application_menu = QMenu(self)
        self.lps_application_menu.setStyleSheet("""
            QMenu {
                background: white;
                color: #20344D;
                border: 1px solid #AFC5D8;
                font-size: 15px;
                padding: 5px;
            }
            QMenu::item {
                padding: 9px 18px;
            }
            QMenu::item:selected {
                background: #DCE8F2;
            }
        """)

        about_action = self.lps_application_menu.addAction(
            "About Linux Photo Studio"
        )
        about_action.triggered.connect(self.show_lps_about)

        self.lps_application_menu.addSeparator()

        exit_action = self.lps_application_menu.addAction(
            "Exit Linux Photo Studio"
        )
        exit_action.triggered.connect(self.confirm_lps_exit)

        self.lps_sidebar_menu_button.setMenu(
            self.lps_application_menu
        )

    def show_lps_about(self):
        # LPS_ABOUT_DIALOG_V2
        from PySide6.QtWidgets import (
            QDialog, QVBoxLayout, QTextBrowser, QPushButton, QLabel
        )

        dialog = QDialog(self)
        dialog.setWindowTitle("About Linux Photo Studio")
        dialog.resize(650, 560)
        dialog.setMinimumSize(480, 380)

        layout = QVBoxLayout(dialog)
        layout.setSpacing(12)
        layout.setContentsMargins(20, 20, 20, 20)

        heading = QLabel("LINUX PHOTO STUDIO")
        heading.setStyleSheet(
            "font-size: 22px; font-weight: bold; color: #173653;"
        )
        layout.addWidget(heading)

        subtitle = QLabel("Epson Edition — v0.1.0 RC3")
        subtitle.setStyleSheet(
            "font-size: 14px; font-weight: bold; color: #47637b;"
        )
        layout.addWidget(subtitle)

        browser = QTextBrowser()
        browser.setOpenExternalLinks(False)

        browser.setHtml("""
        <html>
        <body style="font-family: sans-serif; font-size: 11pt;">

        <h3>Application Information</h3>

        <table cellpadding="5" cellspacing="0">
          <tr><td><b>Version</b></td>
              <td>v0.1.0 RC3</td></tr>
          <tr><td><b>Edition</b></td>
              <td>Epson Edition</td></tr>
          <tr><td><b>Platform</b></td>
              <td>Ubuntu Linux</td></tr>
          <tr><td><b>Interface</b></td>
              <td>Python / PySide6</td></tr>
          <tr><td><b>Printing System</b></td>
              <td>CUPS</td></tr>
          <tr><td><b>Current Printer Focus</b></td>
              <td>Epson XP-4200 Series</td></tr>
          <tr><td><b>Development Status</b></td>
              <td>Release Candidate 3</td></tr>
          <tr><td><b>Real Printing</b></td>
              <td>Enabled — tested with Epson XP-4200 Series</td></tr>
          <tr><td><b>Other Printer Testing</b></td>
              <td>Generic printing tested with Xerox DocuCentre; dedicated support is not provided.</td></tr>
        </table>

        <hr>

        <h3>Why We Created Linux Photo Studio</h3>

        <p>
        Linux Photo Studio was born from a simple idea:
        printing photographs on Linux should be straightforward,
        predictable and enjoyable.
        </p>

        <p>
        Although Linux provides powerful tools for managing
        photographs and printers, producing a photograph exactly
        as intended can involve several applications, confusing
        settings and unexpected printing results.
        </p>

        <p>
        We wanted to bring photograph selection, paper sizes,
        image placement, print preview and printer settings
        together in one dedicated application.
        </p>

        <p>
        Particular attention is being given to preserving
        image proportions, handling portrait and landscape
        photographs correctly, and making borderless printing
        easier to understand.
        </p>

        <p><b>
        What you see in the preview should be as close as
        possible to what comes out of the printer.
        </b></p>

        <p>
        Whether printing family photographs, birthday cards
        or treasured artwork, the application should help
        preserve the image as intended.
        </p>

        <hr>

        <h3>Designed for Different Printer Brands</h3>

        <p>
        Linux Photo Studio is being developed with flexibility
        and future expansion in mind.
        </p>

        <p>
        Although initial development and testing focus on Epson
        printers, the application is being structured to separate
        printer-specific functionality from the main graphical
        user interface.
        </p>

        <p>
        This modular approach is intended to allow developers
        to extend support to other printer manufacturers,
        including Canon, HP and Brother, without redesigning
        the main application interface.
        </p>

        <p>
        Dedicated components handle printer discovery,
        supported media, print-option validation, printer
        readiness and preparation of printable documents.
        </p>

        <p>
        Support for additional manufacturers remains a
        development objective and will require printer-specific
        implementation and testing.
        </p>

        <p><b>
        One familiar interface. Different printer brands.
        </b></p>

        <hr>

        <h3>Our Longer-Term Vision</h3>

        <p>
        Our ambition is to create a practical, friendly and
        extensible photo-printing application that can grow
        beyond its original Epson implementation and become
        useful to the wider Linux community.
        </p>

        <p><b>
        Linux Photo Studio — Making photo printing on Linux
        simpler, safer and more predictable.
        </b></p>

        </body>
        </html>
        """)

        layout.addWidget(browser)

        close_button = QPushButton("Close")
        close_button.setMinimumHeight(36)
        close_button.clicked.connect(dialog.accept)
        layout.addWidget(close_button)

        dialog.exec()

    def confirm_lps_exit(self):
        from PySide6.QtWidgets import QMessageBox

        answer = QMessageBox.question(
            self,
            "Exit Linux Photo Studio",
            "Are you sure you want to exit Linux Photo Studio?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )

        if answer == QMessageBox.Yes:
            self.close()

    def build_preview_page(self):
        page = QWidget()
        outer = QVBoxLayout(page)
        outer.setContentsMargins(25, 25, 25, 25)
        outer.setSpacing(15)

        heading = QLabel("Photo Print — Print Preview")
        heading.setObjectName("title")
        outer.addWidget(heading)

        subtitle = QLabel(
            "Paper is shown in its portrait-feed position. "
            "Landscape photographs rotate automatically."
        )
        subtitle.setObjectName("subtitle")
        subtitle.setWordWrap(True)
        outer.addWidget(subtitle)

        splitter = QSplitter(Qt.Horizontal)

        # LEFT: selected photographs
        left = QFrame()
        left.setObjectName("card")
        left_layout = QVBoxLayout(left)

        left_title = QLabel("Selected Photographs")
        left_title.setObjectName("panelTitle")
        left_layout.addWidget(left_title)

        self.preview_photo_list = QListWidget()
        self.preview_photo_list.setIconSize(
            __import__("PySide6.QtCore", fromlist=["QSize"]).QSize(75, 75)
        )
        self.preview_photo_list.currentRowChanged.connect(
            self.preview_photo_changed
        )

        left_layout.addWidget(self.preview_photo_list)

        self.photo_position = QLabel("")
        left_layout.addWidget(self.photo_position)

        splitter.addWidget(left)

        # CENTRE: physical sheet preview
        centre = QFrame()
        centre.setObjectName("card")
        centre_layout = QVBoxLayout(centre)

        centre_title = QLabel("Paper Preview")
        centre_title.setObjectName("panelTitle")
        centre_layout.addWidget(centre_title)

        self.paper_preview = PaperPreview()
        centre_layout.addWidget(self.paper_preview, 1)

        self.rotation_label = QLabel(
            "Automatic positioning — portrait paper feed"
        )
        self.rotation_label.setAlignment(Qt.AlignCenter)
        self.rotation_label.setWordWrap(True)
        centre_layout.addWidget(self.rotation_label)

        splitter.addWidget(centre)

        # RIGHT: scrollable print settings
        right_scroll = QScrollArea()
        right_scroll.setWidgetResizable(True)
        right_scroll.setFrameShape(QFrame.NoFrame)
        right_scroll.setMinimumWidth(290)

        right = QFrame()
        right.setObjectName("card")
        right_layout = QVBoxLayout(right)
        right_layout.setSpacing(12)

        right_scroll.setWidget(right)

        settings_title = QLabel("Print Settings")
        settings_title.setObjectName("panelTitle")
        right_layout.addWidget(settings_title)

        def label(text):
            widget = QLabel(text)
            widget.setStyleSheet(
                "font-size: 17px; font-weight: bold;"
            )
            return widget

        def style_combo(combo):
            combo.setStyleSheet("""
                QComboBox {
                    background: white;
                    color: #20344D;
                    border: 1px solid #AFC5D8;
                    border-radius: 6px;
                    padding: 9px;
                    font-size: 16px;
                }
                QComboBox QAbstractItemView {
                    background: white;
                    color: #20344D;
                }
                QComboBox QAbstractItemView::item:disabled {
                    color: #999999;
                    background: #F0F0F0;
                }
            """)

        right_layout.addWidget(label("Printer"))

        self.printer_combo = QComboBox()
        style_combo(self.printer_combo)
        right_layout.addWidget(self.printer_combo)

        self.printer_status = QLabel("")
        self.printer_status.setWordWrap(True)
        self.printer_status.setStyleSheet(
            "font-size: 15px; color: #49627D;"
        )
        right_layout.addWidget(self.printer_status)

        refresh_button = QPushButton("Refresh Printers")
        refresh_button.clicked.connect(self.refresh_printers)
        right_layout.addWidget(refresh_button)

        self.printer_combo.currentIndexChanged.connect(
            self.printer_changed
        )

        self.cups_media_status = QLabel("")
        self.cups_media_status.setWordWrap(True)
        self.cups_media_status.setStyleSheet(
            "font-size: 14px; color: #20344D;"
        )
        right_layout.addWidget(self.cups_media_status)

        right_layout.addWidget(label("Paper Size"))
        self.paper_combo = QComboBox()
        self.paper_combo.addItems(PAPER_SIZES.keys())
        style_combo(self.paper_combo)
        self.paper_combo.currentTextChanged.connect(
            self.update_preview_settings
        )
        self.paper_combo.currentTextChanged.connect(
            self.update_borderless_availability
        )
        right_layout.addWidget(self.paper_combo)

        right_layout.addWidget(label("Photograph Rotation"))
        self.rotation_combo = QComboBox()
        self.rotation_combo.addItems([
            "Automatic",
            "No rotation",
            "Rotate 90°",
            "Rotate 180°",
            "Rotate 270°",
        ])
        style_combo(self.rotation_combo)
        self.rotation_combo.currentTextChanged.connect(
            self.update_preview_settings
        )
        right_layout.addWidget(self.rotation_combo)

        right_layout.addWidget(label("Image Placement"))
        self.fit_combo = QComboBox()
        self.fit_combo.addItems([
            "Fit to Page",
            "Fill Page",
        ])
        style_combo(self.fit_combo)
        self.fit_combo.currentTextChanged.connect(
            self.update_preview_settings
        )
        right_layout.addWidget(self.fit_combo)

        right_layout.addWidget(label("Borders"))
        self.border_combo = QComboBox()
        self.border_combo.addItems([
            "With Borders",
            "Borderless Preview",
        ])
        style_combo(self.border_combo)
        self.border_combo.currentTextChanged.connect(
            self.update_preview_settings
        )
        right_layout.addWidget(self.border_combo)

        # PAPER TYPE — actual Epson driverless CUPS values.
        right_layout.addWidget(label("Paper Type"))

        self.paper_type_combo = QComboBox()

        # LPS_PROFILE_DRIVEN_SETTINGS_V1
        # Printer-specific options are populated by printer_changed().
        paper_types = []

        for description, cups_value in paper_types:
            self.paper_type_combo.addItem(
                description, cups_value
            )

        style_combo(self.paper_type_combo)
        right_layout.addWidget(self.paper_type_combo)

        # PRINT QUALITY — actual Epson driverless CUPS values.
        right_layout.addWidget(label("Print Quality"))

        self.quality_combo = QComboBox()
        # Populated dynamically from the selected printer profile.

        style_combo(self.quality_combo)
        right_layout.addWidget(self.quality_combo)

        # Display the selected CUPS values for testing.
        self.photo_settings_status = QLabel()
        self.photo_settings_status.setWordWrap(True)
        self.photo_settings_status.setStyleSheet(
            "font-size: 13px; color: #49627D;"
        )

        right_layout.addWidget(self.photo_settings_status)

        def update_photo_settings_status(*args):
            paper_type = self.paper_type_combo.currentData()
            quality = self.quality_combo.currentData()

            self.photo_settings_status.setText(
                f"CUPS paper type: {paper_type}\n"
                f"CUPS print quality: {quality}"
            )

        self.paper_type_combo.currentIndexChanged.connect(
            update_photo_settings_status
        )

        self.quality_combo.currentIndexChanged.connect(
            update_photo_settings_status
        )

        update_photo_settings_status()

        right_layout.addWidget(label("Copies"))
        self.copies_spin = QSpinBox()
        self.copies_spin.setRange(1, 99)
        self.copies_spin.setValue(1)
        self.copies_spin.setStyleSheet("""
            QSpinBox {
                background: white;
                color: #20344D;
                border: 1px solid #AFC5D8;
                border-radius: 6px;
                padding: 9px;
                font-size: 17px;
            }
        """)
        right_layout.addWidget(self.copies_spin)

        right_layout.addStretch()

        self.print_button = QPushButton("Print")
        self.print_button.setEnabled(True)
        self.print_button.setToolTip(
            "Print every photograph in the selected batch."
        )
        self.print_button.clicked.connect(
            lambda: self.prepare_current_print_job(submit=True)
        )
        # Print button lives outside the scrolling settings area.
        fixed_print_footer = QWidget()
        fixed_print_footer.setObjectName("fixed_print_footer")
        fixed_print_footer_layout = QVBoxLayout(fixed_print_footer)
        fixed_print_footer_layout.setContentsMargins(8, 8, 8, 8)
        fixed_print_footer_layout.addWidget(self.print_button)

        right_container = QWidget()
        right_container_layout = QVBoxLayout(right_container)
        right_container_layout.setContentsMargins(0, 0, 0, 0)
        right_container_layout.setSpacing(0)
        right_container_layout.addWidget(right_scroll, 1)
        right_container_layout.addWidget(fixed_print_footer)

        splitter.addWidget(right_container)
        splitter.setChildrenCollapsible(False)
        splitter.setSizes([250, 650, 320])

        outer.addWidget(splitter, 1)

        bottom = QHBoxLayout()

        back = QPushButton("← Back to Photo Selection")
        back.clicked.connect(
            lambda: self.pages.setCurrentIndex(1)
        )
        bottom.addWidget(back)

        bottom.addStretch()

        outer.addLayout(bottom)

        self.pages.addWidget(page)
        self.preview_page_index = self.pages.count() - 1

        self.update_preview_settings()
        self.refresh_printers()

    def refresh_printers(self):
        printers = discover_printers()
        preferred = preferred_printer(printers)

        self.printer_combo.blockSignals(True)
        self.printer_combo.clear()

        for printer in printers:
            self.printer_combo.addItem(
                printer["name"], printer
            )

        if preferred:
            index = self.printer_combo.findText(preferred)
            self.printer_combo.setCurrentIndex(index)

        self.printer_combo.blockSignals(False)
        self.printer_changed()

    def printer_changed(self, *args):
        printer = self.printer_combo.currentData()

        # LPS_DYNAMIC_GUI_PROFILES_V1
        from printer_profiles import get_printer_options

        printer_name = printer["name"] if printer else None
        options = get_printer_options(printer_name)

        from common_print_controls import refresh_settings
        options = refresh_settings(self.printer_combo, self.paper_type_combo, self.quality_combo)

        if not printer:
            self.printer_status.setText(
                "No CUPS printers detected."
            )
            self.cups_media_status.setText("")
            return

        if not options["supported"]:
            self.printer_status.setText(
                f"⚠ Printer not configured for printing\n"
                f"Queue: {printer_name}"
            )
            self.update_cups_media_selection()
            return

        if printer["borderless_4x6"]:
            status = "✓ 4 × 6 BORDERLESS available"
        else:
            status = "4 × 6 borderless not explicitly advertised"

        self.printer_status.setText(
            f"✓ Printer recognised\n"
            f"{status}\n"
            f"Queue: {printer['name']}"
        )
        self.update_borderless_availability()

    def continue_project(self):
        if not self.selected_paths:
            QMessageBox.information(
                self,
                "Select Photographs",
                "Please add at least one photograph before continuing."
            )
            return

        self.preview_photo_list.clear()

        for path in self.selected_paths:
            reader = QImageReader(path)
            reader.setAutoTransform(True)
            image = reader.read()

            item = QListWidgetItem(Path(path).name)

            if not image.isNull():
                pixmap = QPixmap.fromImage(image)
                item.setIcon(
                    __import__(
                        "PySide6.QtGui",
                        fromlist=["QIcon"]
                    ).QIcon(pixmap)
                )

            item.setData(Qt.UserRole, path)
            item.setToolTip(path)
            self.preview_photo_list.addItem(item)

        self.preview_photo_list.setCurrentRow(0)
        self.pages.setCurrentIndex(self.preview_page_index)

    def preview_photo_changed(self, row):
        if row < 0:
            self.paper_preview.set_photo(None)
            self.photo_position.setText("")
            return

        item = self.preview_photo_list.item(row)

        self.paper_preview.set_photo(
            item.data(Qt.UserRole)
        )

        total = self.preview_photo_list.count()
        self.photo_position.setText(
            f"Photograph {row + 1} of {total}"
        )

        self.update_rotation_label()

    def update_rotation_label(self):
        pixmap = self.paper_preview.read_photo()

        if pixmap.isNull():
            self.rotation_label.setText("")
            return

        degrees = self.paper_preview.rotation_degrees(pixmap)

        if self.rotation_combo.currentText() == "Automatic":
            self.rotation_label.setText(
                f"Automatic rotation: {degrees}° "
                "— paper remains in portrait-feed position"
            )
        else:
            self.rotation_label.setText(
                f"Manual rotation: {degrees}° "
                "— paper remains in portrait-feed position"
            )

    def update_borderless_availability(self, *args):
        """Show borderless only when supported by printer and paper."""
        from media_translator import supports_borderless

        printer = self.printer_combo.currentData()

        paper_names = {
            "4 × 6 inches (10 × 15 cm)": "4x6",
            "5 × 7 inches (13 × 18 cm)": "5x7",
            "A5": "A5",
            "A4": "A4",
        }

        paper = paper_names.get(self.paper_combo.currentText())

        allowed = bool(
            printer
            and paper
            and supports_borderless(
                printer["name"],
                paper,
                printer.get("media_sizes", set())
            )
        )

        selected = self.border_combo.currentText()

        self.border_combo.blockSignals(True)

        try:
            self.border_combo.clear()
            self.border_combo.addItem("With Borders")

            if allowed:
                self.border_combo.addItem("Borderless Preview")

            if allowed and selected == "Borderless Preview":
                self.border_combo.setCurrentText("Borderless Preview")
            else:
                self.border_combo.setCurrentText("With Borders")

        finally:
            self.border_combo.blockSignals(False)

        self.update_preview_settings()
        self.update_cups_media_selection()

    def update_cups_media_selection(self):
        printer = self.printer_combo.currentData()

        if not printer:
            self.cups_media_status.setText(
                "CUPS media: No printer selected"
            )
            return

        paper = self.paper_combo.currentText()
        borderless = (
            self.border_combo.currentText()
            == "Borderless Preview"
        )

        media_names = {
            "4 × 6 inches (10 × 15 cm)": "4x6",
            "5 × 7 inches (13 × 18 cm)": "5x7",
            "A5": "A5",
            "A4": "A4",
        }

        media = media_names.get(paper)

        if not media:
            self.cups_media_status.setText(
                "CUPS media: Unknown paper size"
            )
            return

        from media_translator import resolve_media

        printer_name = printer["name"]
        requested = media + ("_borderless" if borderless else "")
        advertised = printer.get("media_sizes", set())

        resolved = resolve_media(
            printer_name, requested, advertised
        )

        if resolved is not None:
            self.cups_media_status.setText(
                f"✓ CUPS media: {resolved}"
            )
        else:
            self.cups_media_status.setText(
                f"⚠ CUPS media: {requested} not validated "
                "for this printer"
            )

    def generate_test_print(self):
        """Generate a test image without sending a print job."""
        from pathlib import Path
        from datetime import datetime
        from PySide6.QtCore import Qt
        from PySide6.QtWidgets import QMessageBox
        from PySide6.QtGui import QDesktopServices
        from PySide6.QtCore import QUrl
        from print_renderer import render_print_page
        from pdf_renderer import create_print_pdf
        # GENERATE_TEST_PRINT_PDF_V1

        item = self.preview_photo_list.currentItem()

        if item is None:
            QMessageBox.information(
                self,
                "No photograph selected",
                "Please select a photograph first."
            )
            return

        photo_path = item.data(Qt.UserRole)

        paper_label = self.paper_combo.currentText()

        paper_map = {
            "4 × 6 inches (10 × 15 cm)": "4x6",
            "5 × 7 inches (13 × 18 cm)": "5x7",
            "A5": "A5",
            "A4": "A4",
        }

        paper = paper_map.get(paper_label)

        if paper is None:
            QMessageBox.warning(
                self,
                "Unsupported paper size",
                f"Cannot render: {paper_label}"
            )
            return

        output_dir = print_output_dir()
        output_dir.mkdir(parents=True, exist_ok=True)

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        output_path = output_dir / f"test_print_{timestamp}.png"

        try:
            result = render_print_page(
                photo_path=photo_path,
                output_path=output_path,
                paper=paper,
                rotation=self.rotation_combo.currentText(),
                placement=self.fit_combo.currentText(),
                borderless=(
                    self.border_combo.currentText()
                    == "Borderless Preview"
                ),
                dpi=300,
            )
        except Exception as error:
            QMessageBox.critical(
                self,
                "Test print generation failed",
                str(error)
            )
            return

        pdf_path = output_path.with_suffix(".pdf")

        try:
            pdf_result = create_print_pdf(
                image_path=output_path,
                output_path=pdf_path,
                paper=paper,
            )
        except Exception as error:
            QMessageBox.critical(
                self,
                "PDF generation failed",
                "The PNG was created successfully, but the PDF "
                f"could not be generated.\\n\\n{error}"
            )
            return

        print("\\n========== GUI TEST PRINT ==========")
        print("Photograph:", photo_path)
        print("Paper:", result["paper"])
        print("Rotation:", result["rotation"], "degrees")
        print("Placement:", result["placement"])
        print("Borderless:", result["borderless"])
        print("Dimensions:", result["pixels"])
        print("PNG:", result["output"])
        print("PDF:", pdf_result["output"])
        print(
            "Physical paper size:",
            pdf_result["width_mm"],
            "x",
            pdf_result["height_mm"],
            "mm"
        )
        print("Paper type selected:", self.paper_type_combo.currentData())
        print("Print quality selected:", self.quality_combo.currentData())
        print("Copies selected:", self.copies_spin.value())
        print("NOTE: Paper type, quality and copies are not embedded")
        print("      in this PNG. They will be used for CUPS printing.")
        print("NO PRINT JOB SUBMITTED.")
        print("====================================")

        QDesktopServices.openUrl(
            QUrl.fromLocalFile(str(pdf_path))
        )

        QMessageBox.information(
            self,
            "Test Print Generated",
            "Your PNG and PDF have been generated.\\n\\n"
            f"Paper: {paper_label}\\n"
            f"Image size: {result['pixels'][0]} × "
            f"{result['pixels'][1]} pixels\\n\\n"
            f"PNG:\\n{output_path}\\n\\n"
            f"PDF:\\n{pdf_path}\\n\\n"
            "Nothing was sent to the printer."
        )

    def prepare_current_print_job(self, submit=False):
        """Prepare a fresh print job; submit only when explicitly requested."""
        from pathlib import Path
        from datetime import datetime
        from PySide6.QtCore import Qt
        from PySide6.QtWidgets import QMessageBox
        from print_renderer import render_print_page
        from pdf_renderer import create_print_pdf
        from print_job import prepare_print_job, submit_print_job
        from cups_validator import validate_print_options
        from printer_readiness import check_printer_readiness, print_confirmation

        photo_paths = [
            self.preview_photo_list.item(row).data(Qt.UserRole)
            for row in range(self.preview_photo_list.count())
        ]

        if not photo_paths:
            QMessageBox.information(
                self,
                "No photographs selected",
                "Please select at least one photograph."
            )
            return

        printer = self.printer_combo.currentData()

        if not printer:
            QMessageBox.warning(
                self,
                "No printer selected",
                "Please select a printer."
            )
            return

        # LPS_EARLY_PROFILE_VALIDATION_V1
        # The CUPS option names below were verified for the
        # driverless Epson queue, not every installed printer.
        printer_name = printer.get("name", "")

        # LPS_PRINTER_PROFILE_INTEGRATION_V1
        from printer_profiles import is_validated_printer

        # LPS_ESC_PR_PREPARATION_ROUTE_V1
        # Only this verified direct USB queue may use the
        # separate Epson ESC/P-R settings adapter.
        escpr_route = uses_escpr(printer_name)

        if not is_validated_printer(printer_name) and not escpr_route:
            QMessageBox.warning(
                self,
                "Printer not yet validated",
                "This printer does not have an approved "
                "Linux Photo Studio preparation profile.\n\n"
                "No print job has been prepared."
            )
            return

        paper_map = {
            "4 × 6 inches (10 × 15 cm)": "4x6",
            "5 × 7 inches (13 × 18 cm)": "5x7",
            "A5": "A5",
            "A4": "A4",
        }

        paper = paper_map.get(self.paper_combo.currentText())

        if not paper:
            QMessageBox.warning(
                self,
                "Unsupported paper size",
                "The selected paper size is not recognised."
            )
            return

        borderless = (
            self.border_combo.currentText() == "Borderless Preview"
        )

        from media_translator import resolve_media

        requested = paper + ("_borderless" if borderless else "")
        advertised = printer.get("media_sizes", set())

        media = resolve_media(printer_name, requested, advertised)

        if media is None:
            QMessageBox.warning(
                self,
                "Unsupported printer media",
                f"The selected printer does not have a validated "
                f"media identifier for {requested}.\n\n"
                "No print job has been prepared."
            )
            return

        # LPS_DUAL_DRIVER_VALIDATION_V1
        # Both pathways validate settings without submitting a job.
        driver_options = None

        if escpr_route:
            from printer_settings_adapter import prepare_driver_settings

            try:
                settings = prepare_driver_settings(
                    printer=printer_name,
                    paper=paper,
                    borderless=borderless,
                    paper_type=self.paper_type_combo.currentData(),
                    quality=self.quality_combo.currentData(),
                )
                driver_options = settings["driver_options"]
            except Exception as error:
                QMessageBox.warning(
                    self,
                    "Epson ESC/P-R validation failed",
                    str(error) + "\\n\\nNo print job has been prepared."
                )
                return
        else:
            try:
                validation = validate_print_options(
                    printer=printer_name,
                    media=media,
                    paper_type=self.paper_type_combo.currentData(),
                    quality=self.quality_combo.currentData(),
                )
            except Exception as error:
                QMessageBox.critical(
                    self,
                    "CUPS validation failed",
                    "Unable to verify printer capabilities.\\n\\n"
                    + str(error)
                    + "\\n\\nNo print job has been prepared."
                )
                return

            if not validation["valid"]:
                QMessageBox.warning(
                    self,
                    "Unsupported print settings",
                    "\\n".join(validation["errors"])
                    + "\\n\\nNo print job has been prepared."
                )
                return

        # LPS_PRINTER_READINESS_V1
        try:
            readiness = check_printer_readiness(printer_name)
        except Exception as error:
            QMessageBox.critical(
                self,
                "Printer readiness check failed",
                "Unable to verify the printer queue.\\n\\n"
                + str(error)
                + "\\n\\nNo print job has been prepared."
            )
            return

        if not readiness["ready"]:
            QMessageBox.warning(
                self,
                "Printer not ready",
                "\\n".join(readiness["problems"])
                + "\\n\\nNo print job has been prepared."
            )
            return


        output_dir = print_output_dir()
        output_dir.mkdir(parents=True, exist_ok=True)

        jobs = []

        try:
            for photo_path in photo_paths:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
                png_path = output_dir / f"prepared_{timestamp}.png"
                pdf_path = png_path.with_suffix(".pdf")

                render_print_page(
                    photo_path=photo_path,
                    output_path=png_path,
                    paper=paper,
                    rotation=self.rotation_combo.currentText(),
                    placement=self.fit_combo.currentText(),
                    borderless=borderless,
                    dpi=300,
                )

                create_print_pdf(
                    image_path=png_path,
                    output_path=pdf_path,
                    paper=paper,
                )

                job = prepare_print_job(
                    pdf_path=pdf_path,
                    printer=printer_name,
                    media=media,
                    paper_type=self.paper_type_combo.currentData(),
                    quality=self.quality_combo.currentData(),
                    copies=self.copies_spin.value(),
                    driver_options=driver_options,
                )

                jobs.append((photo_path, job))

        except Exception as error:
            QMessageBox.critical(
                self,
                "Batch Preparation Failed",
                f"Unable to prepare {Path(photo_path).name}:\n\n"
                f"{error}\n\nNo jobs have been submitted."
            )
            return

        print("\n========== PREPARED PRINT BATCH ==========")
        for number, (photo_path, job) in enumerate(jobs, 1):
            print(f"{number}/{len(jobs)}: {Path(photo_path).name}")
            print(job["display"])

        if not submit:
            print("NO PRINT JOBS SUBMITTED.")
            QMessageBox.information(
                self,
                "Batch Prepared — Safe Mode",
                f"Prepared {len(jobs)} photographs.\n\n"
                "Nothing has been sent to the printer."
            )
            return

        copies = self.copies_spin.value()

        confirmation = QMessageBox.question(
            self,
            "Confirm Batch Printing",
            f"Print all {len(jobs)} photographs?\n\n"
            f"Copies per photograph: {copies}\n"
            f"Total sheets: {len(jobs) * copies}\n"
            f"Printer: {printer_name}\n"
            f"Paper: {media}",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )

        if confirmation != QMessageBox.Yes:
            print("Batch cancelled. Nothing submitted.")
            return


        submitted = 0

        for photo_path, job in jobs:
            try:
                result = submit_print_job(job)
            except Exception as error:
                QMessageBox.critical(
                    self,
                    "Batch Printing Interrupted",
                    f"Submitted {submitted} of {len(jobs)} jobs.\n\n"
                    f"Failed at: {Path(photo_path).name}\n\n"
                    f"{error}\n\n"
                    "Check the printer queue before retrying."
                )
                return

            submitted += 1
            print(
                f"Submitted {submitted}/{len(jobs)}: "
                f"{result.stdout.strip()}"
            )

        QMessageBox.information(
            self,
            "Print Job Sent" if submitted == 1 else "Print Jobs Sent",
            print_confirmation(
                "Your photograph has been sent to the printer."
                if submitted == 1
                else f"{submitted} photographs have been sent to the printer.",
                readiness,
            )
        )

    def update_preview_settings(self, *args):
        self.paper_preview.paper_size = PAPER_SIZES[
            self.paper_combo.currentText()
        ]

        self.paper_preview.rotation_mode = (
            self.rotation_combo.currentText()
        )

        self.paper_preview.fit_mode = (
            self.fit_combo.currentText()
        )

        self.paper_preview.borderless = (
            self.border_combo.currentText()
            == "Borderless Preview"
        )

        self.paper_preview.update()
        self.update_cups_media_selection()
        self.update_rotation_label()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = PhotoStudio()
    window.show()
    sys.exit(app.exec())
