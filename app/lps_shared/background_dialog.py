"""Shared LPS background selection dialog."""
import json, math, sys
from pathlib import Path
from PySide6.QtCore import Qt, QRectF, QSizeF, QPointF, QMarginsF, Signal
from PySide6.QtGui import (QColor, QBrush, QPen, QFont, QPixmap, QPainter, QImage,
                           QPageSize, QPageLayout, QPdfWriter, QTransform, QPainterPath)
from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QHBoxLayout, QVBoxLayout,
    QGridLayout, QFormLayout, QGroupBox, QLabel, QPushButton, QComboBox, QSpinBox,
    QDoubleSpinBox, QSlider, QCheckBox, QLineEdit, QTextEdit, QFileDialog, QColorDialog,
    QMessageBox, QGraphicsScene, QGraphicsView, QGraphicsTextItem, QGraphicsPixmapItem,
    QGraphicsRectItem, QGraphicsPathItem, QGraphicsItem, QTabWidget, QListWidget, QListWidgetItem, QScrollArea,
    QDialog, QDialogButtonBox, QSplitter, QFrame, QAbstractItemView, QStackedWidget, QSizePolicy)
from PySide6.QtPrintSupport import QPrinter, QPrintDialog
from PySide6.QtSvg import QSvgRenderer

ROOT = Path(__file__).resolve().parent
def button(text, fn):
    b=QPushButton(text); b.clicked.connect(fn); return b


def pattern_image(path, width=160, height=100):
    if not path or not Path(path).is_file(): return QImage()
    if Path(path).suffix.lower()=='.svg':
        renderer=QSvgRenderer(str(path))
        if not renderer.isValid(): return QImage()
        im=QImage(width,height,QImage.Format_ARGB32_Premultiplied); im.fill(Qt.transparent)
        p=QPainter(im); renderer.render(p,QRectF(0,0,width,height)); p.end(); return im
    return QImage(str(path))


def standard_colour(current, title, parent=None):
    """One shared colour selector: the system palette, with custom colours."""
    return QColorDialog.getColor(QColor(current), parent, title)


class BackgroundDialog(QDialog):
    """Single compact tabbed selector; no nested colour dialog for normal swatches."""
    def __init__(self, editor, parent=None, *, pattern_dir=None, surface="Card"):
        super().__init__(parent)
        self.setWindowTitle(f'{surface} background — Colours & Patterns')
        self.pattern_dir = Path(pattern_dir) if pattern_dir is not None else ROOT / 'patterns'
        self.fill_label = f'Fill {surface}'
        self.editor=editor
        self.color=editor.bg; self.pattern=editor.pattern
        self.mode=editor.pattern_mode; self.scale=editor.pattern_scale
        if self.mode != 'Repeat Pattern': self.mode = self.fill_label
        self.setFixedWidth(530)
        outer=QVBoxLayout(self); outer.setSpacing(7)
        self.tabs=QTabWidget(); outer.addWidget(self.tabs)
        colourpage=QWidget(); c=QVBoxLayout(colourpage); c.setSpacing(5)
        c.addWidget(QLabel('Select a background colour:'))
        self.swatches=QGridLayout(); self.swatches.setSpacing(2)
        # Match the standard 9-column colour picker: hue columns and grey column.
        columns=[
            ['#9bc4f0','#64a5eb','#3989dc','#2474c8','#1b5ba8'],
            ['#85eda6','#4edb8b','#29c97b','#23b878','#20966c'],
            ['#fff078','#ffe45c','#ffd737','#f8c51a','#e6a909'],
            ['#ffb875','#ff9d45','#ff801b','#e96308','#c74605'],
            ['#f56860','#ef3e42','#df2332','#c11c30','#9e1d32'],
            ['#d987d9','#bd61c5','#a044ae','#85399a','#62347c'],
            ['#cba88d','#b88b69','#9e7452','#805d42','#60462f'],
            ['#ffffff','#f2f2f2','#dedede','#c6c6c6','#a4a4a4'],
            ['#85858b','#62616b','#42414e','#252331','#000000']]
        self.colour_buttons=[]
        for col, shades in enumerate(columns):
            for row, hexcol in enumerate(shades):
                btn=QPushButton(''); btn.setFixedSize(43,29)
                btn.setToolTip(hexcol)
                btn.clicked.connect(lambda checked=False, v=hexcol: self.choose_color(v))
                self.swatches.addWidget(btn,row,col)
                self.colour_buttons.append((btn,hexcol))
        c.addLayout(self.swatches)
        c.addWidget(QLabel('Custom colours:'))
        custom=QHBoxLayout(); custom.setSpacing(3)
        add=QPushButton('+'); add.setFixedSize(43,29)
        add.setToolTip('Add a custom colour using the system colour chooser')
        add.clicked.connect(self.custom_color); custom.addWidget(add)
        self.custom_buttons=[]
        for i in range(8):
            btn=QPushButton(''); btn.setFixedSize(43,29)
            btn.clicked.connect(lambda checked=False, index=i: self.choose_color(QColorDialog.customColor(index).name()))
            self.custom_buttons.append(btn); custom.addWidget(btn)
        custom.addStretch(); c.addLayout(custom)
        self.colour_preview=QLabel(); c.addWidget(self.colour_preview)
        c.addWidget(button('Remove background pattern',self.remove_pattern))
        self.tabs.addTab(colourpage,'Colours')
        patpage=QWidget(); p=QVBoxLayout(patpage); p.setSpacing(5)
        row=QHBoxLayout(); row.addWidget(button('Standard patterns',self.standard_patterns))
        row.addWidget(button('Browse my patterns…',self.browse_patterns)); row.addStretch(); p.addLayout(row)
        self.gallery=QListWidget(); self.gallery.setViewMode(QListWidget.IconMode)
        self.gallery.setIconSize(QSizeF(43,43).toSize())
        self.gallery.setGridSize(QSizeF(49,49).toSize())
        self.gallery.setMinimumHeight(300)
        self.gallery.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.gallery.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.gallery.setWordWrap(False)
        self.gallery.setFlow(QListWidget.LeftToRight)
        self.gallery.setWrapping(True)
        self.gallery.setResizeMode(QListWidget.Adjust); self.gallery.setMovement(QListWidget.Static)
        self.gallery.itemClicked.connect(self.select_pattern); p.addWidget(self.gallery)
        r=QHBoxLayout(); self.modebox=QComboBox(); self.modebox.addItems([self.fill_label,'Repeat Pattern'])
        self.modebox.setCurrentText(self.mode); self.modebox.currentTextChanged.connect(lambda v:setattr(self,'mode',v))
        r.addWidget(QLabel('Display:')); r.addWidget(self.modebox); r.addWidget(QLabel('Size:'))
        self.slider=QSlider(Qt.Horizontal); self.slider.setRange(20,250); self.slider.setValue(self.scale)
        self.slider.valueChanged.connect(self.set_scale); r.addWidget(self.slider)
        self.percent=QLabel(f'{self.scale}%'); r.addWidget(self.percent); p.addLayout(r)
        self.tabs.addTab(patpage,'Patterns')
        self.status=QLabel(); outer.addWidget(self.status)
        box=QDialogButtonBox(QDialogButtonBox.Cancel | QDialogButtonBox.Apply)
        box.rejected.connect(self.reject); box.button(QDialogButtonBox.Apply).clicked.connect(self.apply)
        outer.addWidget(box)
        self.update_palette(); self.standard_patterns(); self.choose_color(self.color)
        self.tabs.currentChanged.connect(self.tab_changed)
        self.tab_changed(0)
    def tab_changed(self,index):
        self.setFixedHeight(420 if index==0 else 540)
    def update_palette(self):
        for btn,colour in self.colour_buttons:
            selected=QColor(colour).name()==QColor(self.color).name()
            btn.setStyleSheet('QPushButton {background:'+colour+';border:'+('3px solid #111827' if selected else '1px solid #777')+';border-radius:3px;}')
        for i,btn in enumerate(self.custom_buttons):
            colour=QColorDialog.customColor(i).name()
            selected=colour==QColor(self.color).name()
            btn.setStyleSheet('QPushButton {background:'+colour+';border:'+('3px solid #111827' if selected else '1px solid #777')+';border-radius:3px;}')
            btn.setToolTip(colour)
    def choose_color(self,col):
        self.color=QColor(col).name(); self.update_palette()
        self.colour_preview.setText('Selected background: '+self.color)
    def custom_color(self):
        c=standard_colour(self.color,'Add custom background colour',self)
        if c.isValid():
            for i in range(7,0,-1): QColorDialog.setCustomColor(i,QColorDialog.customColor(i-1))
            QColorDialog.setCustomColor(0,c)
            self.choose_color(c.name())
    def remove_pattern(self):
        self.pattern=''; self.status.setText('Pattern removed; background colour retained.')
    def set_scale(self,value): self.scale=value; self.percent.setText(f'{value}%')
    def standard_patterns(self): self.populate(self.pattern_dir)
    def browse_patterns(self):
        start = Path(self.pattern).parent if self.pattern and Path(self.pattern).is_file() else Path.home() / 'Pictures'
        dialog=QFileDialog(self,'Choose a background image',str(start))
        dialog.setOption(QFileDialog.DontUseNativeDialog,True)
        dialog.setFileMode(QFileDialog.ExistingFile)
        dialog.setAcceptMode(QFileDialog.AcceptOpen)
        dialog.setNameFilter('Background images (*.svg *.png *.jpg *.jpeg *.webp *.bmp *.SVG *.PNG *.JPG *.JPEG *.WEBP *.BMP)')
        if not dialog.exec(): return
        selected=Path(dialog.selectedFiles()[0])
        if pattern_image(selected,43,43).isNull():
            QMessageBox.warning(self,'Background image','This image could not be opened.')
            return
        self.populate(selected.parent)
        for index in range(self.gallery.count()):
            item=self.gallery.item(index)
            if item.data(Qt.UserRole)==str(selected):
                self.gallery.setCurrentItem(item)
                self.gallery.scrollToItem(item)
                self.select_pattern(item)
                break
    def populate(self,folder):
        from PySide6.QtGui import QIcon
        self.gallery.clear()
        if not folder.is_dir():
            self.status.setText('Pattern folder not found: '+str(folder)); return
        for f in sorted(folder.iterdir()):
            if f.suffix.lower() not in ('.svg','.png','.jpg','.jpeg','.webp','.bmp'): continue
            im=pattern_image(f,43,43)
            if im.isNull(): continue
            icon=QIcon(QPixmap.fromImage(im).scaled(43,43,Qt.KeepAspectRatio,Qt.SmoothTransformation))
            it=QListWidgetItem(icon,''); it.setToolTip(f.stem[3:] if f.parent==self.pattern_dir else f.stem)
            it.setData(Qt.UserRole,str(f)); self.gallery.addItem(it)
            if str(f)==self.pattern: it.setSelected(True)
        self.status.setText(f'{self.gallery.count()} patterns available')
    def select_pattern(self,item):
        self.pattern=item.data(Qt.UserRole); self.status.setText('Selected: '+Path(self.pattern).stem)
    def apply(self):
        e=self.editor; e.bg=self.color; e.pattern=self.pattern; e.pattern_mode=self.mode; e.pattern_scale=self.scale
        e.refresh_decoration(); self.accept()

