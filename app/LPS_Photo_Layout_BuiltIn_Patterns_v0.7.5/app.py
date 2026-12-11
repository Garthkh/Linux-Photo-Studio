#!/usr/bin/env python3
"""Standalone LPS Photo Layout module lead-in. No printing or writes to LPS."""
import json
import sys
import math
from pathlib import Path
from PySide6.QtCore import Qt, QRectF, QSize, Signal, QPointF, QDir, QSettings
from PySide6.QtGui import QColor, QPainter, QPen, QFont, QPixmap, QTransform, QPolygonF, QIcon, QImageReader
from lps_shared.thumbnail_browser import ThumbnailBrowser
from core.page_manager import PageManager
from PySide6.QtWidgets import (QApplication, QWidget, QMainWindow, QVBoxLayout,
    QHBoxLayout, QGridLayout, QScrollArea, QPushButton, QLabel, QComboBox,
    QStackedWidget, QFrame, QMessageBox, QFileDialog, QColorDialog,
    QDialog, QListWidget, QListWidgetItem, QAbstractItemView,
    QFileSystemModel, QTreeView, QSlider, QTabWidget, QGraphicsScene, QSpinBox, QCheckBox, QGraphicsView)
from lps_shared.text_editor import TextItem, ObjectHandleView, system_font_selector

BASE = Path(__file__).resolve().parent

def load_templates():
    result = []
    for path in sorted((BASE / 'templates').glob('*.json')):
        data = json.loads(path.read_text(encoding='utf-8'))['template']
        result.append(data)
    return sorted(result, key=lambda x: (x['id'] != 'LPS-DEV-01', x['id']))


def background_pixmap(path, max_edge=2400):
    """Render a background preview without modifying the original file."""
    suffix = Path(path).suffix.lower()
    if suffix == '.svg':
        try:
            from PySide6.QtSvg import QSvgRenderer
            from PySide6.QtGui import QImage
            renderer = QSvgRenderer(str(path))
            if not renderer.isValid():
                return QPixmap()
            size = renderer.defaultSize()
            if not size.isValid() or size.width() < 1 or size.height() < 1:
                size = QSize(1000, 1000)
            size.scale(QSize(max_edge, max_edge), Qt.KeepAspectRatio)
            image = QImage(size, QImage.Format_ARGB32_Premultiplied)
            image.fill(Qt.transparent)
            painter = QPainter(image)
            renderer.render(painter)
            painter.end()
            return QPixmap.fromImage(image)
        except (ImportError, RuntimeError, ValueError):
            return QPixmap()
    if suffix == '.pdf':
        try:
            from PySide6.QtPdf import QPdfDocument, QPdfDocumentRenderOptions
            document = QPdfDocument()
            if document.load(str(path)) != QPdfDocument.Error.None_ or document.pageCount() < 1:
                return QPixmap()
            size = document.pagePointSize(0).toSize()
            if not size.isValid():
                return QPixmap()
            size.scale(QSize(max_edge, max_edge), Qt.KeepAspectRatio)
            image = document.render(0, size, QPdfDocumentRenderOptions())
            return QPixmap.fromImage(image) if not image.isNull() else QPixmap()
        except (ImportError, AttributeError, RuntimeError):
            try:
                import fitz
                from PySide6.QtGui import QImage
                with fitz.open(str(path)) as document:
                    if not document.page_count:
                        return QPixmap()
                    page = document[0]
                    scale = max_edge / max(page.rect.width, page.rect.height)
                    pixels = page.get_pixmap(matrix=fitz.Matrix(scale, scale), alpha=True)
                    image = QImage(pixels.samples, pixels.width, pixels.height,
                                   pixels.stride, QImage.Format_RGBA8888).copy()
                    return QPixmap.fromImage(image)
            except (ImportError, RuntimeError, ValueError):
                return QPixmap()
    reader = QImageReader(str(path))
    reader.setAutoTransform(True)
    size = reader.size()
    if size.isValid():
        size.scale(QSize(max_edge, max_edge), Qt.KeepAspectRatio)
        if size.width() < reader.size().width() or size.height() < reader.size().height():
            reader.setScaledSize(size)
    image = reader.read()
    return QPixmap.fromImage(image) if not image.isNull() else QPixmap()

class LayoutDrawing(QWidget):
    """Each photo is drawn through its own fixed aperture; editing overlay is separate."""
    def __init__(self, template, large=False, parent=None):
        super().__init__(parent)
        self.template, self.large = template, large
        self.landscape = False
        self.paper_width_mm, self.paper_height_mm = 210, 297
        self.mask_color = QColor('white')
        self.background_pixmap = None
        self.background_mode = "fill"
        self.pattern_scale = 100
        self.print_render_mode = False
        self.text_scenes = {}
        self.photos = {}
        self.selected = None
        self.drag_origin = None
        self.drag_mode = None
        self.drag_start = None
        self.setMinimumSize(140, 190) if not large else self.setMinimumSize(340, 470)
        if large:
            self.setMouseTracking(True)

    def set_orientation(self, landscape):
        self.landscape = landscape
        self.update()

    def set_paper_size(self, width_mm, height_mm):
        self.paper_width_mm, self.paper_height_mm = width_mm, height_mm
        self.update()

    def page_rect(self):
        w, h = self.width()-26, self.height()-24
        aspect = (self.paper_height_mm/self.paper_width_mm if self.landscape
                  else self.paper_width_mm/self.paper_height_mm)
        if w/h > aspect:
            w = h*aspect
        else:
            h = w/aspect
        return QRectF((self.width()-w)/2, (self.height()-h)/2, w, h)

    def slot_rect(self, slot):
        page = self.page_rect()
        return QRectF(page.x()+slot['x']*page.width(),
                      page.y()+slot['y']*page.height(),
                      slot['width']*page.width(), slot['height']*page.height())

    def selected_rect(self):
        return next((self.slot_rect(slot) for slot in self.template['slots']
                     if slot['id'] == self.selected), None)

    def load_photo(self, path):
        if self.selected is None:
            return False
        pix = QPixmap(path)
        if pix.isNull():
            return False
        self.photos[self.selected] = dict(
            pixmap=pix, dx=0.0, dy=0.0, scale=1.0, rotation=0.0)
        self.update()
        return True

    def reset_selected(self):
        if self.selected in self.photos:
            self.photos[self.selected].update(
                dx=0.0, dy=0.0, scale=1.0, rotation=0.0)
            self.update()

    def zoom_selected(self, factor):
        if self.selected in self.photos:
            data = self.photos[self.selected]
            data['scale'] = max(0.1, min(12.0, data['scale']*factor))
            self.update()

    def rotate_selected(self, degrees):
        if self.selected in self.photos:
            data = self.photos[self.selected]
            data['rotation'] = (data['rotation']+degrees) % 360
            self.update()

    def image_geometry(self, sid):
        data = self.photos.get(sid)
        slot = next((slot for slot in self.template['slots']
                     if slot['id'] == sid), None)
        if data is None or slot is None:
            return None
        rect = self.slot_rect(slot)
        pix = data['pixmap']
        if pix.isNull() or pix.width() == 0 or pix.height() == 0:
            return None
        fit = max(rect.width()/pix.width(), rect.height()/pix.height())
        width = pix.width()*fit*data['scale']
        height = pix.height()*fit*data['scale']
        centre = QPointF(rect.center().x()+data['dx']*rect.width(),
                         rect.center().y()+data['dy']*rect.height())
        return centre, width, height, data['rotation']

    @staticmethod
    def rotate_point(point, centre, degrees):
        angle = math.radians(degrees)
        x, y = point.x()-centre.x(), point.y()-centre.y()
        return QPointF(centre.x()+x*math.cos(angle)-y*math.sin(angle),
                       centre.y()+x*math.sin(angle)+y*math.cos(angle))

    def selection_points(self):
        geometry = self.image_geometry(self.selected)
        if geometry is None:
            return None
        centre, width, height, angle = geometry
        corners = [
            QPointF(centre.x()-width/2, centre.y()-height/2),
            QPointF(centre.x()+width/2, centre.y()-height/2),
            QPointF(centre.x()+width/2, centre.y()+height/2),
            QPointF(centre.x()-width/2, centre.y()+height/2)]
        corners = [self.rotate_point(p, centre, angle) for p in corners]
        rotation = self.rotate_point(
            QPointF(centre.x(), centre.y()-height/2-30), centre, angle)
        return corners, rotation

    def handle_at(self, point):
        points = self.selection_points()
        if points is None:
            return None
        corners, rotation = points
        if (point-rotation).manhattanLength() < 15:
            return ('rotate', None)
        for index, corner in enumerate(corners):
            if (point-corner).manhattanLength() < 18:
                return ('scale', index)
        return None

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setRenderHint(QPainter.SmoothPixmapTransform)
        if not self.print_render_mode:
            painter.fillRect(self.rect(), QColor('#e8edf2'))
        page = self.page_rect()
        painter.fillRect(page, self.mask_color)
        if self.background_pixmap and not self.background_pixmap.isNull():
            # Cover the full paper, cropping excess. Photo windows are then
            # painted separately, so the pattern cannot cover photographs.
            bg = self.background_pixmap
            painter.save()
            painter.setClipRect(page)
            if self.background_mode == "repeat":
                # Repeat a tile across the page, anchored to the paper origin.
                # SVG files are rasterised at a moderate tile resolution first.
                tile_w = max(4.0, page.width() * 0.25 * self.pattern_scale / 100)
                tile_h = max(4.0, tile_w * bg.height() / max(bg.width(), 1))
                y = page.top()
                while y < page.bottom():
                    x = page.left()
                    while x < page.right():
                        painter.drawPixmap(QRectF(x, y, tile_w, tile_h), bg,
                                           QRectF(bg.rect()))
                        x += tile_w
                    y += tile_h
            else:
                source_w, source_h = bg.width(), bg.height()
                crop_w = min(source_w, source_h * page.width() / page.height())
                crop_h = min(source_h, source_w * page.height() / page.width())
                crop = QRectF((source_w-crop_w)/2, (source_h-crop_h)/2,
                              crop_w, crop_h)
                painter.drawPixmap(page, bg, crop)
            painter.restore()
        if not self.print_render_mode:
            painter.setPen(QPen(QColor('#7d8793'), 1.2))
            painter.setBrush(Qt.NoBrush)
            painter.drawRect(page)

        for slot in self.template['slots']:
            rect = self.slot_rect(slot)
            data = self.photos.get(slot['id'])
            painter.save()
            # Critical: each photograph is visible ONLY through its own aperture.
            painter.setClipRect(rect, Qt.IntersectClip)
            if data:
                geometry = self.image_geometry(slot['id'])
                if geometry:
                    centre, width, height, angle = geometry
                    painter.translate(centre)
                    painter.rotate(angle)
                    pix = data['pixmap']
                    # High-quality preview: prefilter large reductions to reduce
                    # moire/aliasing. Keep the original full-resolution pixmap.
                    target_w = max(1, int(abs(width)*2))
                    target_h = max(1, int(abs(height)*2))
                    if (not self.print_render_mode and
                            pix.width() > target_w*1.5 and pix.height() > target_h*1.5):
                        cache_key = (target_w, target_h)
                        if data.get('_preview_key') != cache_key:
                            data['_preview_pix'] = pix.scaled(
                                target_w, target_h, Qt.KeepAspectRatio,
                                Qt.SmoothTransformation)
                            data['_preview_key'] = cache_key
                        pix = data['_preview_pix']
                    painter.drawPixmap(QRectF(-width/2, -height/2, width, height),
                                       pix, QRectF(pix.rect()))
            elif not self.print_render_mode:
                painter.fillRect(rect, QColor('#bfc6ce'))
                if self.large:
                    painter.setPen(QColor('#29333d'))
                    font = painter.font()
                    font.setPointSize(11)
                    font.setBold(True)
                    painter.setFont(font)
                    painter.drawText(rect, Qt.AlignCenter, str(slot['id']))
            painter.restore()
            painter.setBrush(Qt.NoBrush)
            if not self.print_render_mode:
                painter.setPen(QPen(QColor('#69727c'), 1))
                painter.drawRect(rect)

        scene = self.text_scenes.get(id(self.photos))
        if scene is not None and not (getattr(self, "text_view", None) and self.text_view.isVisible()):
            painter.save()
            painter.setClipRect(page)
            scene.render(painter, page, scene.sceneRect())
            painter.restore()

        # Editing-only controls: NOT clipped to the cutout or printed.
        if not self.print_render_mode and self.large and self.selected in self.photos:
            points = self.selection_points()
            if points:
                corners, rotation = points
                painter.setPen(QPen(QColor('#1673c7'), 1.4, Qt.DashLine))
                painter.setBrush(Qt.NoBrush)
                painter.drawPolygon(QPolygonF(corners))
                top_middle = QPointF((corners[0].x()+corners[1].x())/2,
                                     (corners[0].y()+corners[1].y())/2)
                painter.drawLine(top_middle, rotation)
                painter.setPen(QPen(QColor('#164a7a'), 1))
                painter.setBrush(QColor('white'))
                for corner in corners:
                    painter.drawRect(QRectF(corner.x()-5, corner.y()-5, 10, 10))
                painter.setBrush(QColor('#66d2ff'))
                painter.drawEllipse(rotation, 6, 6)
        painter.end()


    def render_print_image(self, photos=None, dpi=300):
        """Render a completed layout page without editing overlays."""
        from PySide6.QtGui import QImage
        from PySide6.QtCore import QSize, QPoint

        if dpi < 72 or dpi > 600:
            raise ValueError("Unsupported rendering resolution.")

        width_mm = self.paper_width_mm
        height_mm = self.paper_height_mm

        if self.landscape:
            width_mm, height_mm = height_mm, width_mm

        pixel_width = round(width_mm * dpi / 25.4)
        pixel_height = round(height_mm * dpi / 25.4)

        image = QImage(
            pixel_width,
            pixel_height,
            QImage.Format_RGB32
        )
        image.fill(Qt.white)

        temporary = LayoutDrawing(self.template, large=True)
        temporary.set_paper_size(
            self.paper_width_mm,
            self.paper_height_mm
        )
        temporary.set_orientation(self.landscape)
        temporary.mask_color = QColor(self.mask_color)
        temporary.background_pixmap = self.background_pixmap
        temporary.background_mode = self.background_mode
        temporary.pattern_scale = self.pattern_scale
        temporary.photos = photos if photos is not None else self.photos
        temporary.selected = None
        temporary.text_scenes = self.text_scenes
        scene = self.text_scenes.get(id(temporary.photos))
        if scene is not None:
            for item in scene.selectedItems():
                item.finish_editing()
            scene.clearSelection()
        temporary.print_render_mode = True

        # page_rect() reserves 26 horizontal and 24 vertical pixels.
        # Compensate so the printable page occupies the image.
        temporary.resize(pixel_width + 26, pixel_height + 24)

        painter = QPainter(image)
        if not painter.isActive():
            raise RuntimeError("Unable to start layout rendering.")

        try:
            painter.translate(-13, -12)
            temporary.render(painter, QPoint(0, 0))
        finally:
            painter.end()
            temporary.deleteLater()

        return image

    def mousePressEvent(self, event):
        if not self.large or event.button() != Qt.LeftButton:
            return
        point = event.position()
        handle = self.handle_at(point)
        if handle and self.selected in self.photos:
            self.drag_mode, index = handle
            self.drag_origin = point
            data = self.photos[self.selected]
            geometry = self.image_geometry(self.selected)
            self.drag_start = dict(
                scale=data['scale'], rotation=data['rotation'],
                centre=geometry[0])
            if self.drag_mode == 'scale':
                corners, _ = self.selection_points()
                self.drag_start['anchor'] = corners[(index+2) % 4]
                self.drag_start['moving'] = corners[index]
            return
        for slot in self.template['slots']:
            if self.slot_rect(slot).contains(point):
                self.selected = slot['id']
                self.drag_origin = point
                self.drag_mode = 'pan' if self.selected in self.photos else None
                self.drag_start = None
                self.update()
                return
        self.selected = None
        self.drag_origin = None
        self.drag_mode = None
        self.drag_start = None
        self.update()

    def mouseMoveEvent(self, event):
        point = event.position()
        if self.drag_origin is None:
            handle = self.handle_at(point)
            self.setCursor(Qt.CrossCursor if handle else Qt.ArrowCursor)
            return
        if self.selected not in self.photos:
            return
        data = self.photos[self.selected]
        if self.drag_mode == 'pan':
            rect = self.selected_rect()
            data['dx'] += (point.x()-self.drag_origin.x())/max(rect.width(), 1)
            data['dy'] += (point.y()-self.drag_origin.y())/max(rect.height(), 1)
            self.drag_origin = point
        elif self.drag_mode == 'rotate':
            centre = self.drag_start['centre']
            initial = math.atan2(self.drag_origin.y()-centre.y(),
                                 self.drag_origin.x()-centre.x())
            current = math.atan2(point.y()-centre.y(), point.x()-centre.x())
            data['rotation'] = (self.drag_start['rotation'] +
                                math.degrees(current-initial)) % 360
        elif self.drag_mode == 'scale':
            start = self.drag_start
            anchor, moving = start['anchor'], start['moving']
            vx, vy = moving.x()-anchor.x(), moving.y()-anchor.y()
            denominator = vx*vx+vy*vy
            if denominator > 0:
                factor = ((point.x()-anchor.x())*vx +
                          (point.y()-anchor.y())*vy)/denominator
                factor = max(0.1/start['scale'],
                             min(12.0/start['scale'], factor))
                data['scale'] = start['scale']*factor
                centre = start['centre']
                new_centre = QPointF(
                    anchor.x()+(centre.x()-anchor.x())*factor,
                    anchor.y()+(centre.y()-anchor.y())*factor)
                rect = self.selected_rect()
                data['dx'] = (new_centre.x()-rect.center().x())/rect.width()
                data['dy'] = (new_centre.y()-rect.center().y())/rect.height()
        self.update()

    def mouseReleaseEvent(self, event):
        self.drag_origin = None
        self.drag_mode = None
        self.drag_start = None

    def wheelEvent(self, event):
        if not self.large:
            return
        point = event.position()
        for slot in self.template['slots']:
            if self.slot_rect(slot).contains(point):
                self.selected = slot['id']
                self.zoom_selected(1.10 if event.angleDelta().y() > 0 else 1/1.10)
                return

class LayoutTextView(ObjectHandleView):
    """Live transparent text layer; empty space belongs to the photo editor."""
    def __init__(self, scene, drawing):
        super().__init__(scene)
        self.setParent(drawing)
        self.drawing = drawing
        self.photo_drag = False
        self.setFrameShape(QFrame.NoFrame)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setStyleSheet('QGraphicsView { background: transparent; border: 0; }')
        self.setBackgroundBrush(Qt.NoBrush)
        self.viewport().setAutoFillBackground(False)
        self.setAutoFillBackground(False)
        self.setRenderHint(QPainter.Antialiasing)
        self.setMouseTracking(True)
        self.viewport().setMouseTracking(True)
        drawing.installEventFilter(self)

    def eventFilter(self, obj, event):
        from PySide6.QtCore import QEvent
        if obj is getattr(self, 'drawing', None) and event.type() == QEvent.Resize:
            self.align_page()
        return super().eventFilter(obj, event)

    def align_page(self):
        self.setGeometry(self.drawing.rect())
        page = self.drawing.page_rect()
        rect = self.scene().sceneRect()
        if page.width() <= 0 or rect.width() <= 0: return
        self.resetTransform()
        self.scale(page.width()/rect.width(), page.height()/rect.height())
        self.centerOn(rect.center())
        self.raise_()

    def text_hit(self, event):
        g = self.handle_geometry()
        if g and any((event.position()-p).manhattanLength()<14 for p in [*g[1], g[3]]):
            return True
        return isinstance(self.itemAt(event.pos()), TextItem)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton and not self.text_hit(event):
            for item in self.scene().selectedItems(): item.finish_editing()
            self.scene().clearFocus()
            self.scene().clearSelection()
            self.photo_drag = True
            self.drawing.mousePressEvent(event)
            event.accept()
            return
        self.drawing.selected = None
        self.drawing.update()
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self.photo_drag:
            self.drawing.mouseMoveEvent(event)
            event.accept()
        else:
            super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        if self.photo_drag:
            self.photo_drag = False
            self.drawing.mouseReleaseEvent(event)
            event.accept()
        else:
            super().mouseReleaseEvent(event)

    def mouseDoubleClickEvent(self, event):
        if self.text_hit(event):
            super().mouseDoubleClickEvent(event)
        else:
            self.mousePressEvent(event)

    def wheelEvent(self, event):
        if not isinstance(self.itemAt(event.position().toPoint()), TextItem):
            self.scene().clearSelection()
            self.drawing.wheelEvent(event)
        event.accept()


class TemplateTile(QFrame):
    chosen = Signal(str)
    def __init__(self, template):
        super().__init__()
        self.template = template
        self.setObjectName('tile')
        self.setFixedWidth(192)
        box = QVBoxLayout(self)
        box.setContentsMargins(10, 10, 10, 10)
        image = LayoutDrawing(template)
        image.setFixedSize(170, 210)
        image.setAttribute(Qt.WA_TransparentForMouseEvents)
        box.addWidget(image, alignment=Qt.AlignCenter)
        name = QLabel(template['id'] + '  •  ' + str(len(template['slots'])) + ' photos')
        name.setStyleSheet('font-weight:600;')
        box.addWidget(name)
        title = QLabel(template['name']); title.setWordWrap(True)
        box.addWidget(title)
        if template['id'] == 'LPS-DEV-01':
            btn = QPushButton('Open layout')
            btn.clicked.connect(lambda: self.chosen.emit(template['id']))
        else:
            btn = QPushButton('Open layout')
            btn.clicked.connect(lambda: self.chosen.emit(template['id']))
        box.addWidget(btn)

class MainWindow(QMainWindow):
    # Request printing through the parent Linux Photo Studio application.
    print_requested = Signal(object)

    def __init__(self):
        super().__init__()
        self.templates = load_templates()
        self.by_id = {t['id']: t for t in self.templates}
        self.setWindowTitle('LPS — Photo Layout Module • Development Preview v0.7.5 BUILT-IN PATTERNS')
        self.resize(1500, 850)
        self.pages = QStackedWidget(); self.setCentralWidget(self.pages)
        self.build_catalogue()
        self.build_editor()
        self.setStyleSheet("""
            QMainWindow { background:#f1f4f8; }
            QLabel { color:#263544; font-size:13px; }
            QFrame#tile { background:white; border:1px solid #c9d1dc; border-radius:8px; }
            QPushButton { padding:8px; background:#dce8f5; border:1px solid #9eb6d0; border-radius:5px; color:#20354a; }
            QPushButton:hover { background:#c8dcf2; }
            QComboBox { padding:7px; }
        """)

    def build_catalogue(self):
        page = QWidget(); outer = QVBoxLayout(page)
        head = QLabel('PHOTO LAYOUT STUDIO — Template Catalogue')
        head.setStyleSheet('font-size:24px; font-weight:700;')
        outer.addWidget(head)
        sub = QLabel('All 25 layouts are editable. Choose any template to open it. Photographs overflow to new pages automatically.')
        sub.setWordWrap(True); outer.addWidget(sub)
        scroll = QScrollArea(); scroll.setWidgetResizable(True)
        body = QWidget(); grid = QGridLayout(body)
        grid.setSpacing(12)
        for i, t in enumerate(self.templates):
            tile = TemplateTile(t); tile.chosen.connect(self.open_template)
            grid.addWidget(tile, i // 4, i % 4, alignment=Qt.AlignTop)
        grid.setRowStretch((len(self.templates)+3)//4, 1)
        scroll.setWidget(body); outer.addWidget(scroll)
        self.pages.addWidget(page)

    def build_editor(self):
        page = QWidget(); outer = QVBoxLayout(page)
        bar = QHBoxLayout()
        self.editor_title = QLabel('LPS-DEV-01 — Four unequal windows')
        self.editor_title.setStyleSheet('font-size:19px; font-weight:700;')
        bar.addWidget(self.editor_title); bar.addStretch()
        outer.addLayout(bar)
        center = QHBoxLayout()
        settings_panel = QWidget()
        settings_panel.setMinimumWidth(225)
        settings_panel.setMaximumWidth(280)
        options = QVBoxLayout(settings_panel)
        options.setContentsMargins(3, 3, 3, 3)
        heading = QLabel('Print Paper Settings')
        heading.setStyleSheet('font-weight: bold; font-size: 16px;')
        options.addWidget(heading)
        options.addWidget(QLabel('Paper size:'))
        self.paper = QComboBox()
        self.paper.addItems(['A4 — 210 × 297 mm', 'A5 — 148 × 210 mm', '4 × 6 in — 102 × 152 mm', '5 × 7 in — 127 × 178 mm'])
        self.paper.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
        self.paper.setMinimumContentsLength(18)
        self.paper.currentIndexChanged.connect(self.update_info)
        options.addWidget(self.paper)
        options.addWidget(QLabel('Orientation:'))
        self.orientation = QComboBox(); self.orientation.addItems(['Portrait', 'Landscape'])
        self.orientation.currentIndexChanged.connect(self.update_info)
        options.addWidget(self.orientation)
        options.addSpacing(14)
        folders_heading = QLabel('File and Folder Selection')
        folders_heading.setStyleSheet('font-weight: bold; font-size: 14px;')
        options.addWidget(folders_heading)
        self.browser = ThumbnailBrowser()
        self.browser.photos_requested.connect(self.add_selected_photos)
        # Move the existing folder tree out of its splitter; keep its model and signals.
        options.addWidget(self.browser.folders, 1)
        self.browser.setMinimumWidth(180)
        self.browser.setMaximumWidth(340)
        self.browser.tiles.setResizeMode(QListWidget.Adjust)
        center.addWidget(settings_panel, stretch=2)
        center.addWidget(self.browser, stretch=3)
        self.drawing = LayoutDrawing(self.by_id['LPS-DEV-01'], large=True)
        self.page_manager = PageManager()
        self.drawing.photos = self.page_manager.current()
        self.selection_host = QVBoxLayout()
        self.selection_host.addWidget(self.drawing)
        center.addLayout(self.selection_host, stretch=5)
        outer.addLayout(center, 1)
        sheet_nav = QHBoxLayout()
        self.selection_prev = QPushButton('← Previous Sheet')
        self.selection_prev.clicked.connect(lambda: self.change_page(-1))
        self.selection_count = QLabel('Page 1 of 1')
        self.selection_next = QPushButton('Next Sheet →')
        self.selection_next.clicked.connect(lambda: self.change_page(1))
        sheet_nav.addStretch()
        for widget in (self.selection_prev, self.selection_count, self.selection_next):
            sheet_nav.addWidget(widget)
        remove_selection = QPushButton("Remove Selected Photo")
        remove_selection.clicked.connect(self.remove_selected_photo)
        sheet_nav.insertWidget(0, remove_selection)
        outer.addLayout(sheet_nav)
        self.selection_prev.hide()
        self.selection_next.hide()
        nav = QHBoxLayout()
        back = QPushButton('← Return to Layout Gallery')
        back.clicked.connect(lambda: self.pages.setCurrentIndex(0))
        nav.addWidget(back)
        nav.addStretch()
        forward = QPushButton('Continue →')
        forward.clicked.connect(lambda: self.show_workflow(2))
        nav.addWidget(forward)
        outer.addLayout(nav)
        self.pages.addWidget(page)

        edit_page = QWidget()
        edit_outer = QVBoxLayout(edit_page)
        self.edit_title = QLabel('PHOTO LAYOUT STUDIO — Editing and Printing')
        self.edit_title.setStyleSheet('font-size:19px; font-weight:700;')
        edit_outer.addWidget(self.edit_title)
        edit_center = QHBoxLayout()
        side_widget = QWidget()
        side_widget.setFixedWidth(320)
        side = QVBoxLayout(side_widget)
        page_controls = QHBoxLayout()
        self.prev_button = QPushButton('← Previous')
        self.prev_button.clicked.connect(lambda: self.change_page(-1))
        self.page_label = QLabel('Page 1 of 1')
        self.next_button = QPushButton('Next →')
        self.next_button.clicked.connect(lambda: self.change_page(1))
        page_controls.addWidget(self.prev_button)
        page_controls.addWidget(self.page_label)
        page_controls.addWidget(self.next_button)
        side.addLayout(page_controls)
        self.prev_button.hide()
        self.next_button.hide()
        self.status = QLabel('')
        self.status.setWordWrap(True)
        side.addWidget(self.status)
        zoomrow = QHBoxLayout()
        smaller = QPushButton('− Zoom'); smaller.clicked.connect(lambda: self.drawing.zoom_selected(1/1.15))
        larger = QPushButton('+ Zoom'); larger.clicked.connect(lambda: self.drawing.zoom_selected(1.15))
        zoomrow.addWidget(smaller); zoomrow.addWidget(larger)
        side.addLayout(zoomrow)
        rotate_row = QHBoxLayout()
        rotate_left = QPushButton('↶ Rotate 90°')
        rotate_left.clicked.connect(lambda: self.drawing.rotate_selected(-90))
        rotate_right = QPushButton('↷ Rotate 90°')
        rotate_right.clicked.connect(lambda: self.drawing.rotate_selected(90))
        rotate_row.addWidget(rotate_left)
        rotate_row.addWidget(rotate_right)
        side.addLayout(rotate_row)
        reset = QPushButton('Reset selected photo'); reset.clicked.connect(self.drawing.reset_selected)
        side.addWidget(reset)
        remove_edit = QPushButton("Remove Selected Photo")
        remove_edit.clicked.connect(self.remove_selected_photo)
        side.addWidget(remove_edit)
        mask = QPushButton('Change Mask Background')
        mask.clicked.connect(self.choose_mask_background)
        side.addWidget(mask)

        # LPS_PHOTO_LAYOUT_PRINT_BUTTON_V1
        # Enabled when the shared application printing connection is ready.
        self.print_button = QPushButton('Print')
        self.print_button.setEnabled(False)
        self.print_button.clicked.connect(
            self.request_print
        )
        self.print_button.setToolTip(
            'Printing will be available when Photo Layout is connected '
            'to the shared Linux Photo Studio printing system.'
        )

        self.photo_edit_buttons = [smaller, larger, rotate_left, rotate_right, reset, remove_edit]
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
        for box in (self.text_bold, self.text_italic, self.text_underline): row.addWidget(box)
        controls.addLayout(row)
        self.text_alignment = QComboBox(); self.text_alignment.addItems(['Left', 'Centre', 'Right']); controls.addWidget(self.text_alignment)
        colour = QPushButton('Text Colour'); colour.clicked.connect(self.choose_text_colour); controls.addWidget(colour)
        apply = QPushButton('Apply Text Style'); apply.clicked.connect(self.apply_text_style); controls.addWidget(apply)
        controls.addWidget(QLabel('Double-click text to edit.'))
        side.addWidget(self.text_panel)
        side.addStretch()
        side_scroll = QScrollArea(); side_scroll.setWidgetResizable(True)
        side_scroll.setWidget(side_widget); side_scroll.setFixedWidth(345)
        edit_center.addWidget(side_scroll)
        self.edit_host = QVBoxLayout()
        edit_center.addLayout(self.edit_host, 1)
        edit_outer.addLayout(edit_center, 1)
        edit_nav = QHBoxLayout()
        back_to_selection = QPushButton('← Return to Photograph Selection')
        back_to_selection.clicked.connect(lambda: self.show_workflow(1))
        edit_nav.addWidget(back_to_selection)
        edit_nav.addStretch()
        pdf_button = QPushButton('Print to PDF')
        pdf_button.clicked.connect(self.export_pdf)
        for button in (pdf_button, self.print_button):
            button.setStyleSheet('QPushButton { background:#337db5; color:white; font-weight:bold; padding:12px; border-radius:6px; } QPushButton:disabled { background:#aab9c5; }')
            edit_nav.addWidget(button)
        edit_outer.addLayout(edit_nav)
        self.pages.addWidget(edit_page)
        self.update_info()
        self.refresh_page_controls()

    def export_pdf(self):
        from pdf_renderer import export_layout_pdf
        self.finish_text_selection()
        pages = [page for page in self.page_manager.pages if any(
            isinstance(data, dict) and data.get('pixmap') is not None
            and not data['pixmap'].isNull() for data in page.values())]
        if not pages:
            QMessageBox.information(self, 'Empty layout', 'Please add photographs before exporting.')
            return
        path, _ = QFileDialog.getSaveFileName(self, 'Print to PDF',
            str(Path.home() / 'Documents' / 'PhotoLayout.pdf'), 'PDF files (*.pdf)')
        if not path:
            return
        if not path.lower().endswith('.pdf'):
            path += '.pdf'
            if Path(path).exists() and QMessageBox.question(self, 'Replace PDF?',
                    f'Replace {path}?') != QMessageBox.StandardButton.Yes:
                return
        drawing = self.drawing
        w, h = drawing.paper_width_mm, drawing.paper_height_mm
        if drawing.landscape:
            w, h = h, w
        try:
            count = export_layout_pdf(path, w, h,
                (drawing.render_print_image(photos=page, dpi=300) for page in pages))
        except Exception as error:
            QMessageBox.warning(self, 'PDF export failed', str(error))
            return
        QMessageBox.information(self, 'PDF exported', f'{count} sheet(s) saved to:\n{path}')

    def request_print(self):
        self.finish_text_selection()
        self.print_requested.emit(self)

    def current_text_scene(self):
        key = id(self.drawing.photos)
        scene = self.drawing.text_scenes.get(key)
        if scene is None:
            scene = QGraphicsScene(self)
            self.drawing.text_scenes[key] = scene
        w, h = self.drawing.paper_width_mm, self.drawing.paper_height_mm
        if self.drawing.landscape: w, h = h, w
        scene.setSceneRect(0, 0, w*72/25.4, h*72/25.4)
        return scene

    def finish_text_selection(self):
        view = getattr(self.drawing, 'text_view', None)
        if view is not None:
            for item in view.scene().selectedItems(): item.finish_editing()
            view.scene().clearFocus()
            view.scene().clearSelection()

    def refresh_text_view(self):
        view = getattr(self.drawing, 'text_view', None)
        if self.pages.currentIndex() != 2:
            if view is not None: view.hide()
            return
        scene = self.current_text_scene()
        if view is None or view.scene() is not scene:
            if view is not None:
                self.drawing.removeEventFilter(view)
                view.hide(); view.deleteLater()
            view = LayoutTextView(scene, self.drawing)
            self.drawing.text_view = view
            scene.selectionChanged.connect(self.sync_text_controls)
            view.object_transformed.connect(self.sync_text_controls)
        view.show()
        view.align_page()
        self.drawing.update()

    def selected_text(self):
        items = self.current_text_scene().selectedItems()
        return items[0] if len(items) == 1 and isinstance(items[0], TextItem) else None

    def add_text(self):
        scene = self.current_text_scene()
        scene.clearSelection()
        self.drawing.selected = None
        self.drawing.update()
        item = TextItem(); scene.addItem(item)
        item.setPos(scene.sceneRect().center() - item.boundingRect().center())
        item.setSelected(True)

    def delete_text(self):
        item = self.selected_text()
        if item is not None: item.scene().removeItem(item)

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

    def show_workflow(self, index):
        self.finish_text_selection()
        if index == 2 and not any(self.page_manager.pages):
            QMessageBox.information(self, 'Select photographs', 'Please add photographs to the layout before continuing.')
            return
        host = self.edit_host if index == 2 else self.selection_host
        host.addWidget(self.drawing)
        self.drawing.show()
        self.pages.setCurrentIndex(index)
        self.refresh_text_view()
        self.drawing.update()

    def refresh_page_controls(self):
        manager = self.page_manager
        self.page_label.setText(f'Page {manager.current_index + 1} of {manager.count}')
        self.prev_button.setEnabled(manager.current_index > 0)
        self.next_button.setEnabled(manager.current_index + 1 < manager.count)
        self.selection_count.setText(self.page_label.text())
        self.selection_prev.setEnabled(self.prev_button.isEnabled())
        self.selection_next.setEnabled(self.next_button.isEnabled())

    def show_page(self, index):
        self.finish_text_selection()
        if self.page_manager.goto(index):
            self.drawing.photos = self.page_manager.current()
            self.drawing.selected = None
            self.refresh_text_view()
            self.drawing.update()
        self.refresh_page_controls()

    def change_page(self, delta):
        self.show_page(self.page_manager.current_index + delta)

    def remove_selected_photo(self):
        sid = self.drawing.selected
        if sid not in self.drawing.photos:
            QMessageBox.information(self, "Select a photograph", "Click the photograph you want to remove first.")
            return
        del self.drawing.photos[sid]
        self.drawing.update()
        self.refresh_page_controls()

    def add_selected_photos(self, paths):
        slots = [slot['id'] for slot in self.drawing.template['slots']]
        manager = self.page_manager
        # Explicitly selected occupied slot: replace only the first photograph.
        target = self.drawing.selected
        replace = target if target in slots else None
        available = sum(sid not in manager.current() for sid in slots)
        if replace in manager.current():
            available += 1
        if len(paths) > available:
            QMessageBox.information(self, 'Layout full',
                'Select only enough photographs to fill this sheet. Select an occupied cutout to replace its photograph.')
            return
        placed = 0
        last_page = manager.current_index
        last_slot = None
        for path in paths:
            pix = QPixmap(path)
            if pix.isNull():
                QMessageBox.warning(self, "Unable to load", f"Cannot open photograph: {path}")
                continue
            if replace is not None:
                index, sid = manager.current_index, replace
                replace = None
            else:
                index, sid = manager.next_empty(slots, manager.current_index)
            manager.pages[index][sid] = dict(
                pixmap=pix, dx=0.0, dy=0.0, scale=1.0, rotation=0.0)
            placed += 1
            last_page, last_slot = index, sid
        if placed:
            self.browser.clear_ticks()
            self.show_page(last_page)
            self.drawing.selected = last_slot
            self.drawing.update()
        self.refresh_page_controls()

    def load_photo(self):
        if self.drawing.selected is None:
            QMessageBox.information(self, 'Choose a window', 'Click a numbered photograph window first.')
            return
        path, _ = QFileDialog.getOpenFileName(self, 'Choose a photograph', '',
            'Images (*.jpg *.jpeg *.png *.bmp *.webp *.tif *.tiff)')
        if path and not self.drawing.load_photo(path):
            QMessageBox.warning(self, 'Unable to load', 'This image could not be opened.')

    def choose_mask_background(self):
        self.finish_text_selection()
        from types import SimpleNamespace
        # Load the canonical shared file directly, independent of competing
        # module-local lps_shared packages on sys.path.
        import importlib.util
        shared_name = '_lps_main_background_dialog'
        shared = sys.modules.get(shared_name)
        if shared is None:
            spec = importlib.util.spec_from_file_location(
                shared_name, BASE.parent / 'lps_shared' / 'background_dialog.py')
            shared = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(shared)
            sys.modules[shared_name] = shared
        BackgroundDialog = shared.BackgroundDialog
        drawing = self.drawing
        state = SimpleNamespace(
            bg=drawing.mask_color.name(),
            pattern=getattr(drawing, 'background_path', ''),
            pattern_mode='Repeat Pattern' if drawing.background_mode == 'repeat' else 'Fill Page',
            pattern_scale=drawing.pattern_scale,
            refresh_decoration=lambda: None,
        )
        chooser = BackgroundDialog(state, self,
            pattern_dir=BASE.parent / 'LPS_Business_Card_v0.2.0' / 'patterns',
            surface='Page')
        if chooser.exec() != QDialog.Accepted:
            return
        pix = background_pixmap(state.pattern) if state.pattern else None
        if pix is not None and pix.isNull():
            QMessageBox.warning(self, 'Unable to load', 'The selected pattern could not be opened.')
            return
        drawing.mask_color = QColor(state.bg)
        drawing.background_path = state.pattern
        drawing.background_pixmap = pix
        drawing.background_mode = 'repeat' if state.pattern_mode == 'Repeat Pattern' else 'fill'
        drawing.pattern_scale = state.pattern_scale
        drawing.update()

    def update_info(self):
        if not hasattr(self, 'drawing'): return
        paper_sizes = [(210, 297), (148, 210), (102, 152), (127, 178)]
        self.drawing.set_paper_size(*paper_sizes[self.paper.currentIndex()])
        self.drawing.set_orientation(self.orientation.currentIndex() == 1)
        if hasattr(self, 'edit_host'): self.refresh_text_view()
        self.status.setText('Page: ' + self.paper.currentText() + '\nOrientation: ' + self.orientation.currentText())

    def open_template(self, template_id):
        template = self.by_id[template_id]
        # Switching templates resets pages because slot IDs and shapes differ.
        # Warn first to avoid accidental loss of an edited arrangement.
        if (self.drawing.template['id'] != template_id and
                any(page for page in self.page_manager.pages)):
            answer = QMessageBox.question(
                self, 'Open another layout?',
                'Opening a different layout starts a fresh set of pages.\n'
                'The current photographs and their edits will be cleared.\n\n'
                'Continue?',
                QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
            if answer != QMessageBox.Yes:
                return
        if self.drawing.template['id'] != template_id:
            self.finish_text_selection()
            view = getattr(self.drawing, "text_view", None)
            if view is not None:
                self.drawing.removeEventFilter(view)
                view.hide(); view.deleteLater(); self.drawing.text_view = None
            for scene in self.drawing.text_scenes.values(): scene.deleteLater()
            self.drawing.text_scenes.clear()
            self.page_manager = PageManager()
            self.drawing.photos = self.page_manager.current()
            self.drawing.selected = None
            self.drawing.template = template
            self.drawing.update()
        self.editor_title.setText(
            f"PHOTO LAYOUT STUDIO — {template['name']} ({len(template['slots'])} photos)")
        self.refresh_page_controls()
        self.show_workflow(1)

if __name__ == '__main__':
    app = QApplication(sys.argv)
    window = MainWindow(); window.show()
    sys.exit(app.exec())
