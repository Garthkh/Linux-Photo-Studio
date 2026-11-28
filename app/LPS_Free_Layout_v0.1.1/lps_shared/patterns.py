"""Single shared pattern gallery and SVG/raster rendering for LPS modules."""
from pathlib import Path
from PySide6.QtCore import Qt, QSize
from PySide6.QtGui import QPixmap, QIcon, QPainter
from PySide6.QtWidgets import (QDialog,QVBoxLayout,QHBoxLayout,QLabel,QListWidget,
    QListWidgetItem,QPushButton,QFileDialog,QTabWidget,QWidget,QDialogButtonBox)
from PySide6.QtSvg import QSvgRenderer

PATTERN_DIR = Path(__file__).resolve().parent / 'patterns'
EXTENSIONS = {'.svg','.png','.jpg','.jpeg','.bmp','.webp'}

def render_pattern(path, width, height):
    path=Path(path)
    if path.suffix.lower()=='.svg':
        renderer=QSvgRenderer(str(path))
        if not renderer.isValid(): return QPixmap()
        image=QPixmap(max(1,int(width)),max(1,int(height)))
        image.fill(Qt.transparent)
        painter=QPainter(image)
        renderer.render(painter)
        painter.end()
        return image
    image=QPixmap(str(path))
    return image.scaled(max(1,int(width)),max(1,int(height)),Qt.IgnoreAspectRatio,Qt.SmoothTransformation) if not image.isNull() else image

class PatternGallery(QDialog):
    """Shared chooser. selected_path contains the selected SVG or image on accept."""
    def __init__(self,parent=None):
        super().__init__(parent)
        self.setWindowTitle('Linux Photo Studio — Shared Patterns')
        self.resize(670,510)
        self.selected_path=None
        layout=QVBoxLayout(self)
        layout.addWidget(QLabel('Choose a pattern — the same library is used by every LPS module.'))
        self.tabs=QTabWidget();layout.addWidget(self.tabs)
        self.standard=self._make_tab('Built-in patterns')
        self.personal=self._make_tab('My patterns')
        row=QHBoxLayout();self.folder_label=QLabel('Select a folder of your own patterns')
        browse=QPushButton('Browse folder…');browse.clicked.connect(self.browse_folder)
        row.addWidget(self.folder_label,1);row.addWidget(browse)
        self.personal.layout().insertLayout(0,row)
        buttons=QDialogButtonBox(QDialogButtonBox.Ok|QDialogButtonBox.Cancel)
        buttons.button(QDialogButtonBox.Ok).setText('Apply pattern')
        buttons.accepted.connect(self.apply);buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        self._populate(self.standard_list,PATTERN_DIR)
        self.standard_list.itemDoubleClicked.connect(lambda _:self.apply())
        self.personal_list.itemDoubleClicked.connect(lambda _:self.apply())
    def _make_tab(self,title):
        widget=QWidget();column=QVBoxLayout(widget)
        gallery=QListWidget();gallery.setViewMode(QListWidget.IconMode)
        gallery.setIconSize(QSize(43,43));gallery.setGridSize(QSize(49,49))
        gallery.setResizeMode(QListWidget.Adjust);gallery.setMovement(QListWidget.Static)
        column.addWidget(gallery);self.tabs.addTab(widget,title)
        if title=='Built-in patterns':self.standard_list=gallery
        else:self.personal_list=gallery
        return widget
    def _populate(self,gallery,folder):
        gallery.clear()
        if not folder.is_dir():return
        for path in sorted(folder.iterdir()):
            if path.suffix.lower() not in EXTENSIONS:continue
            pix=render_pattern(path,112,100)
            if pix.isNull():continue
            name=path.stem
            if len(name)>3 and name[:2].isdigit() and name[2]==' ':name=name[3:]
            item=QListWidgetItem(QIcon(pix),name)
            item.setData(Qt.UserRole,str(path));item.setToolTip(str(path))
            gallery.addItem(item)
    def browse_folder(self):
        folder=QFileDialog.getExistingDirectory(self,'Choose personal pattern folder',str(Path.home()/'Pictures'))
        if folder:
            self.folder_label.setText(folder)
            self._populate(self.personal_list,Path(folder))
    def apply(self):
        gallery=self.standard_list if self.tabs.currentIndex()==0 else self.personal_list
        item=gallery.currentItem()
        if item is None:return
        self.selected_path=item.data(Qt.UserRole)
        self.accept()
