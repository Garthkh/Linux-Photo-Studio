"""Reusable, printer-independent photo browser for LPS modules.

Derived from Module 1's QFileSystemModel/QTreeView/QListWidget approach.
The browser emits ordered paths; it never decides what a module does with them.
"""
from pathlib import Path
from PySide6.QtCore import Qt, QDir, QSize, Signal
from PySide6.QtGui import QPixmap, QIcon, QImageReader
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QTreeView, QFileSystemModel, QListWidget, QListWidgetItem, QPushButton,
    QSplitter, QAbstractItemView)

PHOTO_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.bmp', '.tif', '.tiff', '.webp'}

class ThumbnailBrowser(QWidget):
    photos_requested = Signal(list)

    def __init__(self, parent=None, *, single_selection=False):
        super().__init__(parent)
        self.single_selection = single_selection
        self.selection_order = []
        outer = QVBoxLayout(self)
        outer.setContentsMargins(3, 3, 3, 3)
        title = QLabel('Select a photo or logo' if self.single_selection else 'Photographs — tick in your preferred order')
        title.setWordWrap(True)
        title.setStyleSheet('font-weight: bold; font-size: 14px')
        outer.addWidget(title)
        self.model = QFileSystemModel(self)
        self.model.setRootPath(QDir.rootPath())
        self.model.setFilter(QDir.AllDirs | QDir.NoDotAndDotDot | QDir.Drives)
        self.folders = QTreeView()
        self.folders.setModel(self.model)
        self.folders.setHeaderHidden(True)
        for col in (1, 2, 3): self.folders.hideColumn(col)
        self.folders.clicked.connect(self.folder_clicked)
        self.folders.setMinimumHeight(110)
        self.tiles = QListWidget()
        self.tiles.setViewMode(QListWidget.IconMode)
        self.tiles.setIconSize(QSize(112, 94))
        self.tiles.setGridSize(QSize(145, 145))
        self.tiles.setResizeMode(QListWidget.Fixed)
        self.tiles.setMovement(QListWidget.Static)
        self.tiles.setSelectionMode(QAbstractItemView.NoSelection)
        self.tiles.itemClicked.connect(self.toggle_item)
        self.tiles.setMinimumHeight(210)
        split = QSplitter(Qt.Vertical)
        split.addWidget(self.folders)
        split.addWidget(self.tiles)
        split.setSizes([140, 440])
        outer.addWidget(split, 1)
        self.count = QLabel('0 photographs ticked')
        outer.addWidget(self.count)
        buttons = QHBoxLayout()
        self.clear_button = QPushButton('Clear ticks')
        self.clear_button.clicked.connect(self.clear_ticks)
        buttons.addWidget(self.clear_button)
        self.add_button = QPushButton('Add to Layout →')
        self.add_button.clicked.connect(self.submit)
        buttons.addWidget(self.add_button)
        outer.addLayout(buttons)
        pictures = Path.home() / 'Pictures'
        start = pictures if pictures.is_dir() else Path.home()
        self.folders.setRootIndex(self.model.index(str(Path.home())))
        self.folders.setCurrentIndex(self.model.index(str(start)))
        self.load_folder(start)

    def folder_clicked(self, index):
        self.load_folder(Path(self.model.filePath(index)))

    def load_folder(self, folder):
        self.tiles.clear()
        self.selection_order.clear()
        self.update_count()
        try:
            files = sorted((p for p in folder.iterdir()
                            if p.is_file() and p.suffix.lower() in PHOTO_EXTENSIONS),
                           key=lambda p: p.name.lower())
        except (OSError, PermissionError):
            return
        for path in files:
            reader = QImageReader(str(path))
            reader.setAutoTransform(True)
            image = reader.read()
            if image.isNull(): continue
            pixmap = QPixmap.fromImage(image).scaled(112, 94, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            item = QListWidgetItem(QIcon(pixmap), path.name)
            item.setData(Qt.UserRole, str(path))
            item.setToolTip(str(path))
            item.setTextAlignment(Qt.AlignHCenter)
            self.tiles.addItem(item)

    def toggle_item(self, item):
        path = item.data(Qt.UserRole)
        if path in self.selection_order:
            self.selection_order.remove(path)
        else:
            if self.single_selection:
                self.selection_order.clear()
            self.selection_order.append(path)
        self.update_count()

    def update_count(self):
        for index in range(self.tiles.count()):
            item = self.tiles.item(index)
            path = item.data(Qt.UserRole)
            if path in self.selection_order:
                number = self.selection_order.index(path) + 1
                item.setText(f'✓ {number}. {Path(path).name}')
                item.setBackground(Qt.GlobalColor.lightGray)
            else:
                item.setText(Path(path).name)
                item.setBackground(Qt.GlobalColor.transparent)
        if self.single_selection:
            self.count.setText('1 image selected' if self.selection_order else 'No image selected')
        else:
            self.count.setText(f'{len(self.selection_order)} photographs ticked')

    def clear_ticks(self):
        self.selection_order.clear()
        self.update_count()

    def submit(self):
        if self.selection_order:
            self.photos_requested.emit(list(self.selection_order))


def choose_image(parent=None):
    """Open the common browser in single-image selection mode."""
    from PySide6.QtWidgets import QDialog

    dialog = QDialog(parent)
    dialog.setWindowTitle("Choose photo or logo")
    dialog.resize(760, 650)

    layout = QVBoxLayout(dialog)
    browser = ThumbnailBrowser(dialog, single_selection=True)
    browser.add_button.setText("Add image")
    browser.clear_button.setText("Clear selection")
    browser.tiles.setResizeMode(QListWidget.Adjust)
    browser.tiles.setWrapping(True)
    browser.tiles.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)

    layout.addWidget(browser)

    cancel = QPushButton("Cancel")
    cancel.clicked.connect(dialog.reject)
    layout.addWidget(cancel)

    selected = []

    def accept_image(paths):
        if paths:
            selected.append(paths[0])
            dialog.accept()

    browser.photos_requested.connect(accept_image)

    if dialog.exec() == QDialog.Accepted and selected:
        return selected[0]

    return ""
