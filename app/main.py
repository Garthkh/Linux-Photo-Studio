import sys
from pathlib import Path

from PySide6.QtCore import Qt, QDir, QSize
from PySide6.QtGui import QIcon, QPixmap
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QFrame, QStackedWidget, QFileDialog,
    QTreeView, QFileSystemModel, QListWidget, QListWidgetItem,
    QSplitter, QMessageBox, QGridLayout, QAbstractItemView, QMenu
)

PHOTO_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff", ".webp"}


class PhotoStudio(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Linux Photo Studio — Epson Edition | v0.1.0 RC2")
        self.resize(1350, 850)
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
        # Application menu
        app_menu = QMenu(self)

        about_action = app_menu.addAction("About Linux Photo Studio")
        about_action.triggered.connect(
            lambda: QMessageBox.about(
                self,
                "About Linux Photo Studio",
                "Linux Photo Studio — Epson Edition\n"
                "Version 0.1.0 — Release Candidate 2\n\n"
                "Photo Print • Photo Layout • Free Layout • Business Card\n\n"
                "Currently under development and testing."
            )
        )

        app_menu.addSeparator()

        exit_action = app_menu.addAction("Exit")
        exit_action.triggered.connect(self.close)

        self.lps_sidebar_menu_button.setMenu(app_menu)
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

        edition = QLabel("EPSON EDITION\nv0.1.0 — RC2")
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
        """Expandable home for additional LPS applications."""

        # Add future applications here.
        self.more_applications = [
            {
                "name": "Calendar Studio",
                "description": "Design and print photographic calendars",
                "status": "Planned",
            },
        ]

        self.more_page = QWidget()
        layout = QVBoxLayout(self.more_page)
        layout.setContentsMargins(55, 45, 55, 45)
        layout.setSpacing(20)

        title = QLabel("More LPS Applications")
        title.setObjectName("title")
        layout.addWidget(title)

        subtitle = QLabel("Additional creative tools for Linux Photo Studio")
        subtitle.setObjectName("subtitle")
        layout.addWidget(subtitle)

        grid = QGridLayout()
        grid.setSpacing(22)

        for index, application in enumerate(self.more_applications):
            card = QFrame()
            card.setObjectName("card")

            card_layout = QVBoxLayout(card)
            card_layout.setContentsMargins(20, 20, 20, 20)

            button = QPushButton(application["name"])
            button.setObjectName("activity")

            if application["status"] == "Planned":
                button.setEnabled(False)

            card_layout.addWidget(button)

            description = QLabel(application["description"])
            description.setWordWrap(True)
            card_layout.addWidget(description)

            status = QLabel("Status: " + application["status"])
            status.setStyleSheet(
                "color: #6941A5; font-weight: bold; font-size: 16px;"
            )
            card_layout.addWidget(status)

            grid.addWidget(card, index // 2, index % 2)

        layout.addLayout(grid)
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

    def continue_project(self):
        if not self.selected_paths:
            QMessageBox.information(
                self, "Select Photographs",
                "Please add at least one photograph before continuing."
            )
            return

        QMessageBox.information(
            self, "Next Stage",
            f"{len(self.selected_paths)} photographs are ready.\n\n"
            "The print layout and preview screen will be added "
            "in the next prototype."
        )


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = PhotoStudio()
    window.show()
    sys.exit(app.exec())
