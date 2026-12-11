"""Common guillotine-friendly crop marks for LPS applications."""

from PySide6.QtCore import QPointF
from PySide6.QtGui import QColor, QPen


def draw_crop_marks(painter, rectangles, sx, sy,
                    arm_mm=2.5, width_mm=0.15):
    """Draw one cross at each unique cutting intersection."""

    points = {}

    for rect in rectangles:
        for x in (rect.left(), rect.right()):
            for y in (rect.top(), rect.bottom()):
                key = (round(x, 5), round(y, 5))
                points[key] = (x, y)

    painter.save()

    try:
        pen = QPen(QColor("#444444"))
        pen.setWidthF(width_mm * min(sx, sy))
        painter.setPen(pen)

        dx = arm_mm * sx
        dy = arm_mm * sy

        for x, y in points.values():
            painter.drawLine(
                QPointF(x - dx, y),
                QPointF(x + dx, y)
            )
            painter.drawLine(
                QPointF(x, y - dy),
                QPointF(x, y + dy)
            )
    finally:
        painter.restore()
