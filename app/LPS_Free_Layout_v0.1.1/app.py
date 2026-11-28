#!/usr/bin/env python3
"""Linux Photo Studio — Free Layout development preview v0.1.8.
Standalone PySide6 widget; no changes to the existing LPS modules.
"""
import math
import sys
from pathlib import Path
import importlib.util
from lps_shared.patterns import render_pattern
from types import SimpleNamespace

# Reuse the existing LPS photograph browser.
_BROWSER_FILE = (
    Path(__file__).resolve().parent.parent
    / "LPS_Photo_Layout_BuiltIn_Patterns_v0.7.5"
    / "core"
    / "thumbnail_browser.py"
)
_browser_spec = importlib.util.spec_from_file_location(
    "lps_shared_thumbnail_browser", _BROWSER_FILE
)
_browser_module = importlib.util.module_from_spec(_browser_spec)
_browser_spec.loader.exec_module(_browser_module)
ThumbnailBrowser = _browser_module.ThumbnailBrowser


from PySide6.QtCore import Qt, QRectF, QTimer, QPointF
from PySide6.QtGui import QColor, QBrush, QPen, QPixmap, QPainter, QPageSize, QPdfWriter, QPolygonF
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QFormLayout,
    QPushButton, QLabel, QComboBox, QDoubleSpinBox, QColorDialog, QFileDialog,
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


class LayoutCanvas(QGraphicsView):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setRenderHint(QPainter.Antialiasing)
        self.setRenderHint(QPainter.SmoothPixmapTransform)
        self.setDragMode(QGraphicsView.RubberBandDrag)
        # Prevent fitInView / scrollbar / resizeEvent feedback loops.
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self._fit_timer = QTimer(self)
        self._fit_timer.setSingleShot(True)
        self._fit_timer.setInterval(80)
        self._fit_timer.timeout.connect(self.fit_page)
        self.setBackgroundBrush(QColor('#dce3eb'))
        self.setScene(QGraphicsScene(self))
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
        self.photo_border_color = QColor('#ffffff')
        self.photo_border_mm = 0.0
        self._handle_drag = None
        self.reset_page()

    # Handles are painted in the foreground, not inserted into the scene.
    # This avoids accidentally printing them or changing photograph stacking.
    def _handle_positions(self, item):
        rect = item.boundingRect()
        corners = [rect.topLeft(), rect.topRight(), rect.bottomRight(), rect.bottomLeft()]
        mids = [(corners[i] + corners[(i + 1) % 4]) / 2 for i in range(4)]
        points = corners + mids
        result = [self.mapFromScene(item.mapToScene(p)) for p in points]
        top_middle = item.mapToScene(mids[0])
        centre = item.mapToScene(rect.center())
        direction = top_middle - centre
        length = math.hypot(direction.x(), direction.y()) or 1
        rotate_point = top_middle + direction * (30 / max(abs(self.transform().m11()), 0.01)) / length
        result.append(self.mapFromScene(rotate_point))
        return result

    def drawForeground(self, painter, rect):
        super().drawForeground(painter, rect)
        item = self.selected_photo()
        if item is None:
            return
        bounds = item.boundingRect()
        polygon = QPolygonF([item.mapToScene(p) for p in
                             (bounds.topLeft(), bounds.topRight(), bounds.bottomRight(), bounds.bottomLeft())])
        painter.save()
        outline = QPen(QColor('#1676d2'), 1.6)
        outline.setCosmetic(True)
        painter.setPen(outline)
        painter.setBrush(Qt.NoBrush)
        painter.drawPolygon(polygon)
        painter.resetTransform()  # handle dimensions remain constant on screen
        points = self._handle_positions(item)
        painter.setPen(QPen(QColor('#083f78'), 1.4))
        painter.setBrush(QColor('#ffffff'))
        for point in points[:8]:
            painter.drawRect(QRectF(point.x()-5, point.y()-5, 10, 10))
        painter.setBrush(QColor('#ffbf35'))
        point = points[8]
        painter.drawEllipse(QRectF(point.x()-7, point.y()-7, 14, 14))
        painter.restore()

    def _hit_handle(self, point):
        item = self.selected_photo()
        if item is None:
            return None
        for index, pos in enumerate(self._handle_positions(item)):
            if (point - pos).manhattanLength() <= 12:
                return index
        return None

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            index = self._hit_handle(event.position().toPoint())
            item = self.selected_photo()
            if index is not None and item is not None:
                centre = item.mapToScene(item.boundingRect().center())
                cursor = self.mapToScene(event.position().toPoint())
                angle = math.atan2(cursor.y()-centre.y(), cursor.x()-centre.x())
                self._handle_drag = (item, index, item.scale(), item.rotation(), centre,
                                     math.hypot(cursor.x()-centre.x(), cursor.y()-centre.y()), angle)
                event.accept()
                return
        super().mousePressEvent(event)
        self.viewport().update()

    def mouseMoveEvent(self, event):
        if self._handle_drag is not None:
            item, index, initial_scale, initial_rotation, centre, initial_distance, initial_angle = self._handle_drag
            cursor = self.mapToScene(event.position().toPoint())
            dx, dy = cursor.x()-centre.x(), cursor.y()-centre.y()
            if index == 8:
                angle = math.atan2(dy, dx)
                item.setRotation(initial_rotation + math.degrees(angle-initial_angle))
            else:
                distance = math.hypot(dx, dy)
                if initial_distance > 0.01:
                    item.setScale(max(.005, min(20, initial_scale * distance / initial_distance)))
            self.viewport().update()
            event.accept()
            return
        super().mouseMoveEvent(event)
        self.viewport().update()

    def mouseReleaseEvent(self, event):
        if self._handle_drag is not None:
            self._handle_drag = None
            self.viewport().update()
            event.accept()
            return
        super().mouseReleaseEvent(event)
        self.viewport().update()

    def reset_page(self):
        self._handle_drag = None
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
        self.background_item = QGraphicsPixmapItem(self.photo_clip)
        self.background_item.setZValue(-9999)
        self.page_border = self.scene().addRect(QRectF(0, 0, w, h), QPen(Qt.NoPen), QBrush(Qt.NoBrush))
        self.page_border.setZValue(10000)
        self.page_border.setAcceptedMouseButtons(Qt.NoButton)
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
        if self.border_width_mm <= 0:
            self.page_border.setPen(QPen(Qt.NoPen))
            w, h = (x * MM_SCALE for x in self.page_mm)
            self.page_border.setRect(0, 0, w, h)
        else:
            pen = QPen(self.border_color, self.border_width_mm * MM_SCALE)
            self.page_border.setPen(pen)
            inset = max(5, self.border_width_mm * MM_SCALE / 2 + 3)
            w, h = (x * MM_SCALE for x in self.page_mm)
            self.page_border.setRect(inset, inset, w - 2 * inset, h - 2 * inset)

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
        self.setup_button = QPushButton("1 — Setup and Selection")
        self.edit_button = QPushButton("2 — Layout and Editing")
        for button in (self.setup_button, self.edit_button):
            button.setCheckable(True)
            button.setMinimumHeight(40)
            nav.addWidget(button)
        root.addLayout(nav)
        controls_scroll = QScrollArea()
        controls_scroll.setWidgetResizable(True)
        controls_scroll.setMinimumWidth(0)
        controls_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        controls_scroll.setFrameShape(QFrame.NoFrame)
        panel = QWidget()
        tools = QVBoxLayout(panel)
        tools.setContentsMargins(5, 6, 5, 6)
        tools.setSpacing(4)
        title = QLabel('Free Layout · v0.1.8')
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
        edit_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        edit_panel = QWidget()
        edit_tools = QVBoxLayout(edit_panel)
        edit_tools.setContentsMargins(5, 6, 5, 6)
        edit_tools.setSpacing(6)
        edit_title = QLabel('Free Layout · v0.1.8')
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
        self.print_button.setMinimumHeight(46)
        edit_tools.addWidget(self.print_button)

        self.add_button(edit_tools, 'Auto Arrange', self.rearrange)
        hint = QLabel("Select photo to resize or rotate")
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
        edit_tools.addStretch()
        edit_scroll.setWidget(edit_panel)
        self.control_pages = QStackedWidget()
        self.control_pages.setFixedWidth(230)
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
        self.setup_button.clicked.connect(lambda: self.show_display(0))
        self.edit_button.clicked.connect(lambda: self.show_display(1))
        self.show_display(0)

    def update_paper_summary(self, *_):
        self.paper_summary.setText(f"Paper: {self.paper.currentText()} — {self.orientation.currentText()}")

    def show_display(self, index):
        self.control_pages.setCurrentIndex(index)
        self.setup_button.setChecked(index == 0)
        self.edit_button.setChecked(index == 1)
        self.browser.setVisible(index == 0)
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

    def request_print(self):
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


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle('LPS — Free Layout v0.1.8 Development Preview')
        self.resize(1250, 850)
        self.setCentralWidget(FreeLayoutPage())


def main():
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == '__main__':
    main()
