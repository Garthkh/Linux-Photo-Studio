from pathlib import Path

from PySide6.QtCore import Qt, QRectF
from PySide6.QtGui import (
    QImage, QImageReader, QPainter, QColor, QTransform
)

PAPER_SIZES_MM = {
    "4x6": (101.6, 152.4),
    "5x7": (127.0, 177.8),
    "A5": (148.0, 210.0),
    "A4": (210.0, 297.0),
}


def render_print_page(
    photo_path,
    output_path,
    paper="4x6",
    rotation="Automatic",
    placement="Fit to Page",
    borderless=False,
    dpi=300,
):
    """Render one print-ready sheet without submitting a print job."""

    if paper not in PAPER_SIZES_MM:
        raise ValueError(f"Unsupported paper size: {paper}")

    width_mm, height_mm = PAPER_SIZES_MM[paper]

    width_px = round(width_mm / 25.4 * dpi)
    height_px = round(height_mm / 25.4 * dpi)

    reader = QImageReader(str(photo_path))
    reader.setAutoTransform(True)
    photo = reader.read()

    if photo.isNull():
        raise ValueError(
            f"Could not read photograph: {photo_path}"
        )

    if rotation == "Automatic":
        degrees = 90 if photo.width() > photo.height() else 0
    else:
        rotations = {
            "No rotation": 0,
            "Rotate 90°": 90,
            "Rotate 180°": 180,
            "Rotate 270°": 270,
        }

        if rotation not in rotations:
            raise ValueError(f"Unknown rotation: {rotation}")

        degrees = rotations[rotation]

    if degrees:
        photo = photo.transformed(
            QTransform().rotate(degrees),
            Qt.SmoothTransformation
        )

    page = QImage(
        width_px,
        height_px,
        QImage.Format_RGB32
    )
    page.fill(QColor("white"))

    painter = QPainter(page)
    painter.setRenderHint(QPainter.SmoothPixmapTransform)

    margin = 0 if borderless else min(width_px, height_px) * 0.055

    printable = QRectF(
        margin,
        margin,
        width_px - 2 * margin,
        height_px - 2 * margin
    )

    if placement == "Fill Page":
        ratio = max(
            printable.width() / photo.width(),
            printable.height() / photo.height()
        )
    elif placement == "Fit to Page":
        ratio = min(
            printable.width() / photo.width(),
            printable.height() / photo.height()
        )
    else:
        painter.end()
        raise ValueError(f"Unknown placement: {placement}")

    draw_w = photo.width() * ratio
    draw_h = photo.height() * ratio

    target = QRectF(
        printable.center().x() - draw_w / 2,
        printable.center().y() - draw_h / 2,
        draw_w,
        draw_h
    )

    painter.setClipRect(printable)
    painter.drawImage(
        target,
        photo,
        QRectF(photo.rect())
    )
    painter.end()

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    if not page.save(str(output_path), "PNG"):
        raise RuntimeError(
            f"Could not save print-ready image: {output_path}"
        )

    return {
        "output": str(output_path),
        "paper": paper,
        "dpi": dpi,
        "pixels": (width_px, height_px),
        "rotation": degrees,
        "placement": placement,
        "borderless": borderless,
    }
