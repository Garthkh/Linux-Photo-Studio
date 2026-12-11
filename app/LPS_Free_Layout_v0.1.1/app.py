#!/usr/bin/env python3
"""Linux Photo Studio — Free Layout development preview v0.1.10.
Standalone PySide6 widget; no changes to the existing LPS modules.
"""
import math
import sys
from pathlib import Path
import importlib.util
from lps_shared.patterns import render_pattern
from types import SimpleNamespace

from lps_shared.thumbnail_browser import ThumbnailBrowser
from lps_shared.text_editor import TextItem, ObjectHandleView, system_font_selector


from PySide6.QtCore import Qt, QRectF, QTimer
from PySide6.QtGui import QColor, QBrush, QPen, QPixmap, QPainter, QPageSize, QPdfWriter
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QFormLayout,
    QPushButton, QLabel, QComboBox, QDoubleSpinBox, QSpinBox, QColorDialog, QFileDialog,
    QMessageBox, QDialog, QGraphicsScene, QGraphicsView, QGraphicsPixmapItem,
    QGraphicsRectItem, QGraphicsItem, QScrollArea, QFrame, QCheckBox, QSplitter, QStackedWidget, QGridLayout
)

MM_SCALE = 3.0  # graphics-scene units per millimetre
PAPERS = {
    'A4': (210, 297), 'A5': (148, 210),
    '4 × 6 in': (101.6, 152.4), '5 × 7 in': (127, 177.8),
}
IMAGE_EXTS = {'.jpg', '.jpeg', '.png', '.bmp', '.tif', '.tiff', '.webp'}


class PhotoItem(QGraphicsPixmapItem):
    """Movable image with view-managed resize and rotation handles."""
    def __init__(self, path, pixmap):
        super().__init__(pixmap)
        self.path = str(path)
        self.setFlags(QGraphicsItem.ItemIsMovable | QGraphicsItem.ItemIsSelectable |
                      QGraphicsItem.ItemSendsGeometryChanges)
        self.setTransformationMode(Qt.SmoothTransformation)
        self.setTransformOriginPoint(self.boundingRect().center())
        self.photo_border = None


class LayoutCanvas(ObjectHandleView):
    def __init__(self, parent=None):
        scene = QGraphicsScene()
        super().__init__(scene)
        scene.setParent(self)
        if parent is not None:
            self.setParent(parent)
        self.setRenderHint(QPainter.Antialiasing)
        self.setRenderHint(QPainter.SmoothPixmapTransform)
        self.setDragMode(QGraphicsView.RubberBandDrag)
        self.setViewportUpdateMode(QGraphicsView.ViewportUpdateMode.FullViewportUpdate)
        # Prevent fitInView / scrollbar / resizeEvent feedback loops.
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self._fit_timer = QTimer(self)
        self._fit_timer.setSingleShot(True)
        self._fit_timer.setInterval(80)
        self._fit_timer.timeout.connect(self.fit_page)
        self.setBackgroundBrush(QColor('#dce3eb'))
        self.page = None
        self.page_border = None
        self.photo_clip = None
        self.background_item = None
        self.images = []
        self.page_mm = (210, 297)
        self.page_color = QColor('white')
        self.page_pattern = None
        self.pattern_mode = "Fill Page"
        self.pattern_scale = 100
        self.border_color = QColor('#263544')
        self.border_width_mm = 1.0
        self.border_inset_mm = 1.0
        self.clip_inside_border = False
        self.photo_border_color = QColor('#ffffff')
        self.photo_border_mm = 0.0
        self._handle_drag = None
        self.reset_page()

    def reset_page(self):
        self._handle_drag = None
        # Preserve editable text when changing paper size or orientation.
        self.scene().clearFocus()
        self.scene().clearSelection()
        texts = [item for item in self.scene().items() if isinstance(item, TextItem)]
        for item in texts:
            item.finish_editing()
            item.setParentItem(None)
            self.scene().removeItem(item)
        self.scene().clear()
        self.images.clear()
        w, h = (x * MM_SCALE for x in self.page_mm)
        self.scene().setSceneRect(-35, -35, w + 70, h + 70)
        self.page = self.scene().addRect(QRectF(0, 0, w, h), QPen(Qt.NoPen), QBrush(self.page_color))
        self.page.setZValue(-10000)
        # All photos are children of this transparent page-sized item. Qt clips
        # their painting at the paper edge without cropping source images or
        # restricting their positions, rotations or resize handles.
        self.photo_clip = QGraphicsRectItem(QRectF(0, 0, w, h))
        self.photo_clip.setPen(QPen(Qt.NoPen))
        self.photo_clip.setBrush(QBrush(Qt.NoBrush))
        self.photo_clip.setFlag(QGraphicsItem.ItemClipsChildrenToShape, True)
        self.photo_clip.setAcceptedMouseButtons(Qt.NoButton)
        self.scene().addItem(self.photo_clip)
        self.background_item = QGraphicsPixmapItem()
        self.background_item.setZValue(-9999)
        self.background_item.setAcceptedMouseButtons(Qt.NoButton)
        self.scene().addItem(self.background_item)
        self.page_border = self.scene().addRect(QRectF(0, 0, w, h), QPen(Qt.NoPen), QBrush(Qt.NoBrush))
        self.page_border.setZValue(10000)
        self.page_border.setAcceptedMouseButtons(Qt.NoButton)
        # Separate foreground layer: photos cannot cover text, even over borders.
        self.text_clip = QGraphicsRectItem(QRectF(0, 0, w, h))
        self.text_clip.setPen(QPen(Qt.NoPen))
        self.text_clip.setBrush(QBrush(Qt.NoBrush))
        self.text_clip.setFlag(QGraphicsItem.ItemClipsChildrenToShape, True)
        self.text_clip.setAcceptedMouseButtons(Qt.NoButton)
        self.text_clip.setZValue(10001)
        self.scene().addItem(self.text_clip)
        for item in texts:
            item.setParentItem(self.text_clip)
        self.update_background()
        self.update_page_border()
        self._fit_timer.start()

    def update_background(self):
        self.page.setBrush(QBrush(self.page_color))
        self.background_item.setPixmap(QPixmap())
        if self.page_pattern and Path(self.page_pattern).is_file():
            w, h = (int(x * MM_SCALE) for x in self.page_mm)
            if self.pattern_mode == 'Repeat Pattern':
                tile = render_pattern(self.page_pattern, max(1, round(w*self.pattern_scale/100)), max(1, round(h*self.pattern_scale/100)))
                pm = QPixmap()
                if not tile.isNull():
                    pm = QPixmap(w, h)
                    pm.fill(Qt.transparent)
                    painter = QPainter(pm)
                    painter.drawTiledPixmap(pm.rect(), tile)
                    painter.end()
            else:
                pm = render_pattern(self.page_pattern, w, h)
            if not pm.isNull():
                self.background_item.setPixmap(pm)
                self.background_item.setPos(0, 0)

    def update_page_border(self):
        w, h = (x * MM_SCALE for x in self.page_mm)
        width = self.border_width_mm * MM_SCALE
        inset = self.border_inset_mm * MM_SCALE
        page_rect = QRectF(0, 0, w, h)
        clip_rect = page_rect
        if width <= 0:
            self.page_border.setPen(QPen(Qt.NoPen))
            self.page_border.setRect(page_rect)
        else:
            centre = inset + width / 2
            pen = QPen(self.border_color, width)
            pen.setJoinStyle(Qt.PenJoinStyle.MiterJoin)
            self.page_border.setPen(pen)
            self.page_border.setRect(page_rect.adjusted(centre, centre, -centre, -centre))
            if self.clip_inside_border:
                inner = inset + width
                clip_rect = page_rect.adjusted(inner, inner, -inner, -inner)
        self.photo_clip.setRect(clip_rect)
        self.viewport().update()

    def add_photos(self, paths):
        # Add only photographs not already on the canvas.
        existing = {item.path for item in self.images}
        added = 0

        for path in paths:
            path = str(Path(path).resolve())

            if path in existing:
                continue
            if Path(path).suffix.lower() not in IMAGE_EXTS:
                continue

            pm = QPixmap(path)
            if pm.isNull():
                continue

            item = PhotoItem(path, pm)
            item.setZValue(len(self.images) + 1)
            item.setParentItem(self.photo_clip)
            self.images.append(item)
            existing.add(path)
            added += 1

        if added:
            self.auto_arrange()

    def auto_arrange(self):
        """Choose the grid with best usable fit, preserving each image's aspect ratio."""
        n = len(self.images)
        if not n:
            return
        w, h = (x * MM_SCALE for x in self.page_mm)
        margin = 8 * MM_SCALE
        gap = 4 * MM_SCALE
        usable_w, usable_h = w - 2 * margin, h - 2 * margin
        best = None
        for cols in range(1, n + 1):
            rows = math.ceil(n / cols)
            cw = (usable_w - (cols - 1) * gap) / cols
            ch = (usable_h - (rows - 1) * gap) / rows
            if cw <= 0 or ch <= 0:
                continue
            areas = []
            for item in self.images:
                rect = item.boundingRect()
                factor = min(cw / rect.width(), ch / rect.height())
                areas.append(rect.width() * rect.height() * factor * factor)
            score = sum(areas)
            if best is None or score > best[0]:
                best = (score, cols, rows, cw, ch)
        if best is None:
            return
        _, cols, rows, cw, ch = best
        for i, item in enumerate(self.images):
            row, col = divmod(i, cols)
            rect = item.boundingRect()
            scale = min(cw / rect.width(), ch / rect.height())
            item.setRotation(0)
            item.setScale(scale)
            # Scaling occurs around the photograph's CENTRE (needed for the
            # interactive rotation handle), not its top-left corner.  Determine
            # the actual transformed bounding box before positioning the item.
            # Without this correction, full-resolution images can land far
            # outside the page despite being present in self.images.
            item.setPos(0, 0)
            mapped = item.mapRectToParent(rect)
            x = margin + col * (cw + gap) + (cw - mapped.width()) / 2
            y = margin + row * (ch + gap) + (ch - mapped.height()) / 2
            item.setPos(x - mapped.left(), y - mapped.top())
        self.viewport().update()

    def selected_photo(self):
        for item in self.scene().selectedItems():
            if isinstance(item, PhotoItem):
                return item
        return None

    def change_scale(self, factor):
        item = self.selected_photo()
        if item:
            item.setScale(max(.005, min(item.scale() * factor, 20)))

    def rotate_selected(self, degrees):
        item = self.selected_photo()
        if item:
            item.setRotation(item.rotation() + degrees)

    def layer_selected(self, mode):
        item = self.selected_photo()
        if not item:
            return
        values = [p.zValue() for p in self.images]
        if mode == 'front':
            item.setZValue(max(values) + 1)
        elif mode == 'back':
            item.setZValue(min(values) - 1)
        elif mode == 'forward':
            item.setZValue(item.zValue() + 1.1)
        elif mode == 'backward':
            item.setZValue(item.zValue() - 1.1)

    def delete_selected(self):
        for item in list(self.scene().selectedItems()):
            if isinstance(item, PhotoItem):
                self.images.remove(item)
                self.scene().removeItem(item)

    def fit_page(self):
        if self.page and self.viewport().width() > 1 and self.viewport().height() > 1:
            self.fitInView(self.page.sceneBoundingRect(), Qt.KeepAspectRatio)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if self.page:
            self._fit_timer.start()


class FreeLayoutPage(QWidget):
    """Embeddable QWidget for future LPS main-window integration."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.canvas = LayoutCanvas()
        root = QVBoxLayout(self)
        nav = QHBoxLayout()
        self.setup_button = QPushButton("← Back to Setup and Selection")
        self.edit_button = QPushButton("On to Layout and Editing →")
        for button in (self.setup_button, self.edit_button):
            button.setCheckable(True)
            button.setMinimumHeight(40)
            nav.addWidget(button)
        controls_scroll = QScrollArea()
        controls_scroll.setWidgetResizable(True)
        controls_scroll.setMinimumWidth(0)
        controls_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        controls_scroll.setFrameShape(QFrame.NoFrame)
        panel = QWidget()
        tools = QVBoxLayout(panel)
        tools.setContentsMargins(5, 6, 5, 6)
        tools.setSpacing(4)
        title = QLabel('FREE LAYOUT STUDIO')
        title.setStyleSheet('font-size:16px;font-weight:bold;')
        tools.addWidget(title)
        self.paper = QComboBox()
        self.paper.addItems(PAPERS)
        self.paper.currentTextChanged.connect(self.set_paper)
        tools.addWidget(QLabel('Paper size'))
        tools.addWidget(self.paper)
        self.orientation = QComboBox()
        self.orientation.addItems(['Portrait', 'Landscape'])
        self.orientation.currentTextChanged.connect(self.set_paper)
        tools.addWidget(QLabel('Orientation'))
        tools.addWidget(self.orientation)

        tools.addWidget(QLabel('Page appearance'))
        self.add_button(tools, 'Colours & Patterns…', self.pick_background)
        self.add_button(tools, 'Page border colour…', self.pick_border)
        self.border_width = QDoubleSpinBox()
        self.border_width.setRange(0, 10)
        self.border_width.setSingleStep(.25)
        self.border_width.setSuffix(' mm')
        self.border_width.setValue(self.canvas.border_width_mm)
        self.border_width.valueChanged.connect(self.set_border_width)
        border_label = QLabel('Border thickness (0 = none)')
        border_label.setWordWrap(True)
        tools.addWidget(border_label)
        tools.addWidget(self.border_width)
        tools.addWidget(QLabel('Border inset'))
        self.border_inset = QDoubleSpinBox()
        self.border_inset.setRange(0, 20)
        self.border_inset.setSingleStep(.25)
        self.border_inset.setSuffix(' mm')
        self.border_inset.setValue(self.canvas.border_inset_mm)
        self.border_inset.valueChanged.connect(self.set_border_inset)
        tools.addWidget(self.border_inset)
        self.clip_border = QCheckBox('Clip inside border')
        self.clip_border.setToolTip('Keep photographs inside the inner edge of the border. Backgrounds are unaffected.')
        self.clip_border.setChecked(self.canvas.clip_inside_border)
        self.clip_border.toggled.connect(self.set_clip_border)
        tools.addWidget(self.clip_border)
        self.add_button(tools, 'Remove selected', self.canvas.delete_selected)
        tools.addStretch()
        controls_scroll.setWidget(panel)
        # Shared photograph browser and adjustable workspace.
        self.browser = ThumbnailBrowser()

        # RC2: responsive two-column Free Layout gallery
        from PySide6.QtCore import QSize, QEvent, QObject, QTimer
        from PySide6.QtWidgets import QListWidget

        tiles = self.browser.tiles
        tiles.setResizeMode(QListWidget.Adjust)
        tiles.setWrapping(True)
        tiles.setFlow(QListWidget.LeftToRight)
        tiles.setSpacing(0)
        tiles.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        tiles.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOn)

        def resize_gallery():
            width = max(1, (tiles.viewport().width() - 2) // 2)
            tiles.setGridSize(QSize(width, 145))
            tiles.setIconSize(QSize(min(112, max(1, width - 12)), 94))

        class GalleryResizeFilter(QObject):
            def eventFilter(self, obj, event):
                if event.type() == QEvent.Type.Resize:
                    QTimer.singleShot(0, resize_gallery)
                return False

        self._gallery_resize_filter = GalleryResizeFilter(tiles)
        tiles.viewport().installEventFilter(self._gallery_resize_filter)
        QTimer.singleShot(0, resize_gallery)

        self.browser.add_button.setText('Add to\nLayout')
        self.browser.photos_requested.connect(self.canvas.add_photos)

        edit_scroll = QScrollArea()
        edit_scroll.setWidgetResizable(True)
        edit_scroll.setFrameShape(QFrame.NoFrame)
        edit_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        edit_panel = QWidget()
        edit_tools = QVBoxLayout(edit_panel)
        edit_tools.setContentsMargins(5, 6, 5, 6)
        edit_tools.setSpacing(6)
        edit_title = QLabel('FREE LAYOUT STUDIO')
        edit_title.setStyleSheet('font-size:16px;font-weight:bold;')
        edit_tools.addWidget(edit_title)
        self.paper_summary = QLabel()
        self.paper_summary.setWordWrap(True)
        edit_tools.addWidget(self.paper_summary)
        self.update_paper_summary()
        self.paper.currentTextChanged.connect(self.update_paper_summary)
        self.orientation.currentTextChanged.connect(self.update_paper_summary)
        # LPS_FREE_LAYOUT_PRINT_BUTTON_V1
        self.print_button = QPushButton('Print')
        self.print_button.setToolTip('Print through Linux Photo Studio')
        self.print_button.clicked.connect(self.request_print)
        self.print_button.setMinimumHeight(40)

        self.add_button(edit_tools, 'Auto Arrange', self.rearrange)
        hint = QLabel("Select a photo or text to move, resize or rotate")
        hint.setWordWrap(True)
        edit_tools.addWidget(hint)
        edit_tools.addWidget(QLabel('Selected photograph'))
        grid = QGridLayout()
        grid.setSpacing(5)
        edit_tools.addLayout(grid)
        self.add_button(grid, 'Enlarge +10%', lambda: self.canvas.change_scale(1.1), row=0, col=0)
        self.add_button(grid, 'Reduce −10%', lambda: self.canvas.change_scale(1 / 1.1), row=0, col=1)
        self.add_button(grid, 'Rotate −15°', lambda: self.canvas.rotate_selected(-15), row=1, col=0)
        self.add_button(grid, 'Rotate +15°', lambda: self.canvas.rotate_selected(15), row=1, col=1)
        self.add_button(grid, 'Bring to front', lambda: self.canvas.layer_selected('front'), row=2, col=0)
        self.add_button(grid, 'Bring forward', lambda: self.canvas.layer_selected('forward'), row=2, col=1)
        self.add_button(grid, 'Send backward', lambda: self.canvas.layer_selected('backward'), row=3, col=0)
        self.add_button(grid, 'Send to back', lambda: self.canvas.layer_selected('back'), row=3, col=1)
        self.add_button(edit_tools, 'Remove selected', self.canvas.delete_selected)
        edit_tools.addWidget(QLabel("Editable text"))
        self.text_panel = QWidget()
        controls = QVBoxLayout(self.text_panel)
        controls.setContentsMargins(0, 0, 0, 0)
        row = QHBoxLayout()
        add = QPushButton('Add Text'); add.clicked.connect(self.add_text)
        delete = QPushButton('Delete Text'); delete.clicked.connect(self.delete_text)
        row.addWidget(add); row.addWidget(delete); controls.addLayout(row)
        self.text_font = system_font_selector(); controls.addWidget(self.text_font)
        self.text_size = QSpinBox(); self.text_size.setRange(6, 80); self.text_size.setValue(16)
        self.text_size.setSuffix(' pt'); controls.addWidget(self.text_size)
        row = QHBoxLayout()
        self.text_bold = QCheckBox('Bold'); self.text_italic = QCheckBox('Italic'); self.text_underline = QCheckBox('Underline')
        for box in (self.text_bold, self.text_italic): row.addWidget(box)
        controls.addLayout(row)
        controls.addWidget(self.text_underline)
        self.text_alignment = QComboBox(); self.text_alignment.addItems(['Left', 'Centre', 'Right']); controls.addWidget(self.text_alignment)
        colour = QPushButton('Text Colour'); colour.clicked.connect(self.choose_text_colour); controls.addWidget(colour)
        apply = QPushButton('Apply Text Style'); apply.clicked.connect(self.apply_text_style); controls.addWidget(apply)
        controls.addWidget(QLabel('Double-click text to edit.'))
        edit_tools.addWidget(self.text_panel)
        self.canvas.scene().selectionChanged.connect(self.sync_text_controls)
        self.canvas.object_transformed.connect(self.sync_text_controls)
        edit_tools.addStretch()
        edit_scroll.setWidget(edit_panel)
        self.control_pages = QStackedWidget()
        self.control_pages.setMinimumWidth(400)
        self.control_pages.addWidget(controls_scroll)
        self.control_pages.addWidget(edit_scroll)
        self.workspace = QSplitter(Qt.Horizontal)
        self.workspace.addWidget(self.control_pages)
        self.workspace.addWidget(self.browser)
        self.workspace.addWidget(self.canvas)
        self.browser.setMinimumWidth(220)
        self.workspace.setStretchFactor(0, 0)
        self.workspace.setStretchFactor(1, 1)
        self.workspace.setStretchFactor(2, 3)
        self.workspace.setChildrenCollapsible(False)
        root.addWidget(self.workspace, 1)
        from PySide6.QtWidgets import QSpacerItem, QSizePolicy
        self._navigation_spacer = QSpacerItem(0, 0)
        nav.insertSpacerItem(0, self._navigation_spacer)
        self._print_spacer = QSpacerItem(0, 0)
        nav.addSpacerItem(self._print_spacer)
        self.pdf_button = QPushButton('Print to PDF')
        self.pdf_button.clicked.connect(self.export_pdf)
        for button in (self.pdf_button, self.print_button):
            button.setStyleSheet('QPushButton { background:#337db5; color:white; font-weight:bold; padding:12px; border-radius:6px; } QPushButton:disabled { background:#aab9c5; }')
            nav.addWidget(button)
        root.addLayout(nav)
        self.setup_button.clicked.connect(lambda: self.show_display(0))
        self.edit_button.clicked.connect(lambda: self.show_display(1))
        self.show_display(0)

    def selected_text(self):
        items = self.canvas.scene().selectedItems()
        return items[0] if len(items) == 1 and isinstance(items[0], TextItem) else None

    def add_text(self):
        scene = self.canvas.scene()
        scene.clearSelection()
        item = TextItem(); item.setParentItem(self.canvas.text_clip)
        item.setPos(self.canvas.page.rect().center() - item.boundingRect().center())
        item.setSelected(True)

    def delete_text(self):
        item = self.selected_text()
        if item is not None:
            item.finish_editing()
            item.setParentItem(None)
            item.scene().removeItem(item)

    def sync_text_controls(self):
        item = self.selected_text()
        if item is None: return
        font = item.font()
        self.text_font.setCurrentFont(font)
        self.text_size.setValue(round(font.pointSizeF()))
        self.text_bold.setChecked(font.bold()); self.text_italic.setChecked(font.italic()); self.text_underline.setChecked(font.underline())
        self.text_alignment.setCurrentText(item.alignment_name())

    def apply_text_style(self):
        item = self.selected_text()
        if item is None: return
        font = self.text_font.currentFont(); font.setPointSize(self.text_size.value())
        font.setBold(self.text_bold.isChecked()); font.setItalic(self.text_italic.isChecked()); font.setUnderline(self.text_underline.isChecked())
        item.apply_character_style(font=font); item.apply_alignment(self.text_alignment.currentText())

    def choose_text_colour(self):
        item = self.selected_text()
        if item is None: return
        colour = QColorDialog.getColor(item.defaultTextColor(), self)
        if colour.isValid(): item.apply_character_style(color=colour)

    def update_paper_summary(self, *_):
        self.paper_summary.setText(f"Paper: {self.paper.currentText()} — {self.orientation.currentText()}")

    def show_display(self, index):
        self.control_pages.setCurrentIndex(index)
        self.setup_button.setChecked(index == 0)
        self.edit_button.setChecked(index == 1)
        self.browser.setVisible(index == 0)
        from PySide6.QtWidgets import QSizePolicy
        self.pdf_button.setVisible(index == 1)
        self.print_button.setVisible(index == 1)
        self.setup_button.setVisible(index == 1)
        self.edit_button.setVisible(index == 0)
        self._navigation_spacer.changeSize(0, 0, QSizePolicy.Expanding if index == 0 else QSizePolicy.Fixed, QSizePolicy.Minimum)
        self._print_spacer.changeSize(0, 0, QSizePolicy.Expanding if index == 1 else QSizePolicy.Fixed, QSizePolicy.Minimum)
        self.layout().invalidate()
        if index == 0:
            self.workspace.setSizes([230, 310, 700])
        else:
            self.workspace.setSizes([230, 0, 1010])
        self.canvas._fit_timer.start()

    @staticmethod
    def add_button(layout, label, fn, row=None, col=None):
        display_label = label
        if row is not None:
            display_label = label.replace(' ', '\n', 1)
        b = QPushButton(display_label)
        b.setToolTip(label)
        b.setMinimumHeight(48)
        b.setStyleSheet("QPushButton { background:#347fbe; color:white; font-weight:600; font-size:12px; border-radius:4px; padding:6px 3px; } QPushButton:hover { background:#24649a; } QPushButton:pressed { background:#17476f; }")
        b.clicked.connect(fn)
        if row is None:
            layout.addWidget(b)
        else:
            layout.addWidget(b, row, col)

    def export_pdf(self):
        from pdf_renderer import export_layout_pdf
        from PySide6.QtGui import QImage
        scene = self.canvas.scene()
        for item in scene.items():
            if isinstance(item, TextItem):
                item.finish_editing()
        scene.clearFocus()
        scene.clearSelection()
        path, _ = QFileDialog.getSaveFileName(self, 'Print to PDF',
            str(Path.home() / 'Documents' / 'FreeLayout.pdf'), 'PDF files (*.pdf)')
        if not path:
            return
        if not path.lower().endswith('.pdf'):
            path += '.pdf'
            if Path(path).exists() and QMessageBox.question(self, 'Replace PDF?',
                    f'Replace {path}?') != QMessageBox.StandardButton.Yes:
                return
        w, h = self.canvas.page_mm
        try:
            image = QImage(round(w * 300 / 25.4), round(h * 300 / 25.4), QImage.Format_RGB32)
            if image.isNull():
                raise RuntimeError('Unable to allocate layout image.')
            image.fill(Qt.white)
            painter = QPainter(image)
            if not painter.isActive():
                raise RuntimeError('Unable to render layout.')
            try:
                painter.setRenderHint(QPainter.Antialiasing)
                painter.setRenderHint(QPainter.SmoothPixmapTransform)
                scene.render(painter, QRectF(image.rect()), self.canvas.page.rect(), Qt.IgnoreAspectRatio)
            finally:
                painter.end()
            export_layout_pdf(path, w, h, [image])
        except Exception as error:
            QMessageBox.warning(self, 'PDF export failed', str(error))
            return
        QMessageBox.information(self, 'PDF exported', f'Saved to:\n{path}')

    def request_print(self):
        self.canvas.scene().clearFocus()
        for item in self.canvas.scene().selectedItems():
            if isinstance(item, TextItem):
                item.finish_editing()
        self.canvas.scene().clearSelection()
        handler = getattr(self, 'print_handler', None)
        if handler is not None:
            handler(self)
        else:
            QMessageBox.warning(
                self,
                'Printing unavailable',
                'Free Layout is not connected to the main printing system.'
            )

    def set_paper(self, *_):
        size = PAPERS[self.paper.currentText()]
        self.canvas.page_mm = size if self.orientation.currentText() == 'Portrait' else size[::-1]
        # Changing paper intentionally retains images, but repositions them.
        paths = [item.path for item in self.canvas.images]
        self.canvas.reset_page()
        self.canvas.add_photos(paths)

    def choose_photos(self):
        paths, _ = QFileDialog.getOpenFileNames(
            self, 'Add photographs', str(Path.home() / 'Pictures'),
            'Images (*.jpg *.jpeg *.png *.bmp *.tif *.tiff *.webp)')
        if paths:
            self.canvas.add_photos(paths)

    def rearrange(self):
        if self.canvas.images:
            reply = QMessageBox.question(
                self, 'Auto Arrange', 'Reset positions, sizes and rotations of all photographs?',
                QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
            if reply != QMessageBox.Yes:
                return
        self.canvas.auto_arrange()

    def pick_background(self):
        root = Path(__file__).resolve().parent.parent
        name = '_lps_main_background_dialog'
        shared = sys.modules.get(name)
        if shared is None:
            spec = importlib.util.spec_from_file_location(name, root / 'lps_shared' / 'background_dialog.py')
            shared = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(shared)
            sys.modules[name] = shared
        canvas = self.canvas
        state = SimpleNamespace(bg=canvas.page_color.name(),
                                pattern=canvas.page_pattern or '',
                                pattern_mode=canvas.pattern_mode,
                                pattern_scale=canvas.pattern_scale,
                                refresh_decoration=lambda: None)
        dialog = shared.BackgroundDialog(state, self,
            pattern_dir=root / 'LPS_Business_Card_v0.2.0' / 'patterns', surface='Page')
        if dialog.exec() != QDialog.Accepted:
            return
        canvas.page_color = QColor(state.bg)
        canvas.page_pattern = state.pattern or None
        canvas.pattern_mode = state.pattern_mode
        canvas.pattern_scale = state.pattern_scale
        canvas.update_background()

    def pick_border(self):
        color = QColorDialog.getColor(self.canvas.border_color, self, 'Page border colour')
        if color.isValid():
            self.canvas.border_color = color
            self.canvas.update_page_border()

    def set_border_width(self, width):
        self.canvas.border_width_mm = width
        self.canvas.update_page_border()

    def set_border_inset(self, inset):
        self.canvas.border_inset_mm = inset
        self.canvas.update_page_border()

    def set_clip_border(self, enabled):
        self.canvas.clip_inside_border = enabled
        self.canvas.update_page_border()


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle('LPS — Free Layout Studio')
        self.resize(1250, 850)
        self.setCentralWidget(FreeLayoutPage())


def main():
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == '__main__':
    main()
