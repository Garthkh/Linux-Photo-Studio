"""Shared scene text objects and font selection for LPS studios."""
import math
from PySide6.QtCore import Qt, QPointF, QRectF, Signal
from PySide6.QtGui import QFont, QColor, QFontDatabase, QPen, QPainter
from PySide6.QtWidgets import QGraphicsTextItem, QGraphicsItem, QFontComboBox, QGraphicsView, QComboBox, QSizePolicy


def system_font_selector():
    box = QFontComboBox()
    box.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
    box.setMinimumContentsLength(12)
    box.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)
    box.setCurrentFont(QFont())
    return box


class TextItem(QGraphicsTextItem):
    def __init__(self, text='Your text', size=16, color='#17324d'):
        super().__init__(text)
        f=QFont('DejaVu Sans',size); self.setFont(f); self.setDefaultTextColor(QColor(color))
        self.setTextInteractionFlags(Qt.NoTextInteraction)
        self.setFlags(QGraphicsItem.ItemIsMovable | QGraphicsItem.ItemIsSelectable | QGraphicsItem.ItemIsFocusable)
        self.setZValue(30)
        self._updating_text_width = False
        self.document().contentsChanged.connect(
            self._update_text_width
        )
        self._update_text_width()

    def _update_text_width(self):
        """Maintain natural text width for paragraph alignment."""
        if self._updating_text_width:
            return

        self._updating_text_width = True
        try:
            self.setTextWidth(-1)
            width = self.document().idealWidth()
            self.setTextWidth(max(1.0, width + 1.0))
        finally:
            self._updating_text_width = False

    def mouseDoubleClickEvent(self,event):
        # Editing is explicitly entered only by double-click, not by selection.
        self.setTextInteractionFlags(Qt.TextEditorInteraction)
        self.setFocus(Qt.MouseFocusReason)
        super().mouseDoubleClickEvent(event)
        cursor = self.textCursor()
        cursor.clearSelection()
        self.setTextCursor(cursor)

    def finish_editing(self):
        if self.textInteractionFlags() != Qt.NoTextInteraction:
            cursor = self.textCursor()
            cursor.clearSelection()
            self.setTextCursor(cursor)
            self.setTextInteractionFlags(Qt.NoTextInteraction)
            self.update()

    def focusOutEvent(self,event):
        self.finish_editing()
        super().focusOutEvent(event)

    def apply_character_style(self, font=None, color=None):
        """Format the complete text, including characters edited in-place."""
        from PySide6.QtGui import QTextCursor, QTextCharFormat
        if font is not None:
            self.setFont(font)
            self.document().setDefaultFont(font)
        if color is not None:
            self.setDefaultTextColor(QColor(color))
        cursor = QTextCursor(self.document())
        cursor.select(QTextCursor.Document)
        fmt = QTextCharFormat()
        if font is not None:
            fmt.setFont(font)
        if color is not None:
            fmt.setForeground(QColor(color))
        cursor.mergeCharFormat(fmt)
        self._update_text_width()

    def alignment_name(self):
        alignment = self.document().defaultTextOption().alignment()
        if alignment & Qt.AlignHCenter: return 'Centre'
        if alignment & Qt.AlignRight: return 'Right'
        return 'Left'

    def apply_alignment(self, name):
        from PySide6.QtGui import QTextCursor
        alignment = {'Left': Qt.AlignLeft, 'Centre': Qt.AlignHCenter, 'Right': Qt.AlignRight}.get(name, Qt.AlignLeft)
        option = self.document().defaultTextOption()
        option.setAlignment(alignment)
        self.document().setDefaultTextOption(option)
        cursor = QTextCursor(self.document())
        cursor.select(QTextCursor.Document)
        fmt = cursor.blockFormat()
        fmt.setAlignment(alignment)
        cursor.mergeBlockFormat(fmt)
        self._update_text_width()
        self.update()

    def serialize(self):
        return {'type':'text','text':self.toPlainText(),'x':self.x(),'y':self.y(),
                'font':self.font().family(),'size':self.font().pointSizeF(),
                'bold':self.font().bold(),'italic':self.font().italic(),
                'underline':self.font().underline(), 'alignment':self.alignment_name(),
                'rotation':self.rotation(),
                'color':self.defaultTextColor().name()}




class ObjectHandleView(QGraphicsView):
    """Labels-style editor-only handles, drawn in viewport pixels."""
    object_transformed = Signal()

    def __init__(self, scene):
        super().__init__(scene)
        self._handle_drag = None
        scene.selectionChanged.connect(self.viewport().update)
        scene.changed.connect(lambda *_: self.viewport().update())

    def handle_geometry(self):
        items = self.scene().selectedItems()
        if len(items) != 1:
            return None
        item = items[0]
        r = item.boundingRect()
        def point(p):
            return QPointF(self.mapFromScene(item.mapToScene(p)))
        corners = [point(p) for p in (r.topLeft(), r.topRight(), r.bottomRight(), r.bottomLeft())]
        top = point(QPointF(r.center().x(), r.top()))
        centre = point(r.center())
        d = top-centre
        length = math.hypot(d.x(), d.y())
        knob = top + d*(22/max(length, 1))
        return item, corners, top, knob

    def paintEvent(self, event):
        super().paintEvent(event)
        g = self.handle_geometry()
        if not g: return
        _, corners, top, knob = g
        p = QPainter(self.viewport()); p.setRenderHint(QPainter.Antialiasing)
        p.setPen(QPen(QColor('#1675c1'), 2, Qt.DashLine))
        for i in range(4): p.drawLine(corners[i], corners[(i+1)%4])
        p.setPen(QPen(QColor('#1675c1'), 1.5)); p.setBrush(QColor('white'))
        for c in corners: p.drawRect(QRectF(c.x()-4,c.y()-4,8,8))
        p.drawLine(top, knob); p.drawEllipse(knob,6,6); p.end()

    def mousePressEvent(self, event):
        g = self.handle_geometry()
        if g and event.button() == Qt.LeftButton:
            item, corners, top, knob = g
            pt = event.position()
            centre = item.mapToScene(item.boundingRect().center())
            if (pt-knob).manhattanLength()<14:
                d = self.mapToScene(event.pos())-centre
                self._handle_drag = ('rotate',item,centre,math.atan2(d.y(),d.x()),item.rotation())
                self.setCursor(Qt.CrossCursor); return
            for i,c in enumerate(corners):
                if (pt-c).manhattanLength()<14:
                    anchor = self.mapToScene(corners[(i+2)%4].toPoint())
                    vector = self.mapToScene(c.toPoint())-anchor
                    size = item.font().pointSizeF() if isinstance(item,TextItem) else item.scale()
                    self._handle_drag = ('resize',item,anchor,vector,size,i)
                    self.setCursor(Qt.SizeAllCursor); return
        super().mousePressEvent(event)

    def mouseMoveEvent(self,event):
        if not self._handle_drag:
            super().mouseMoveEvent(event); return
        mode,item,anchor,vector,size,*rest = self._handle_drag
        pt = self.mapToScene(event.pos()); d = pt-anchor
        if mode == 'rotate':
            if d.manhattanLength()<1e-6: return
            item.setTransformOriginPoint(item.boundingRect().center())
            item.setRotation((size+math.degrees(math.atan2(d.y(),d.x())-vector)+180)%360-180)
            item.setPos(item.pos()+anchor-item.mapToScene(item.boundingRect().center()))
        else:
            factor=(d.x()*vector.x()+d.y()*vector.y())/max(.0001,vector.x()**2+vector.y()**2)
            if isinstance(item,TextItem):
                f=item.font(); f.setPointSizeF(max(6,min(80,size*factor))); item.apply_character_style(font=f)
            else: item.setScale(max(.01,min(10,size*factor)))
            r=item.boundingRect(); opposite=[r.bottomRight(),r.bottomLeft(),r.topLeft(),r.topRight()][rest[0]]
            item.setPos(item.pos()+anchor-item.mapToScene(opposite))
        self.viewport().update()

    def mouseReleaseEvent(self,event):
        if self._handle_drag:
            self._handle_drag=None; self.unsetCursor(); self.object_transformed.emit(); return
        super().mouseReleaseEvent(event)
