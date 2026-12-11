from pathlib import Path

from PySide6.QtCore import QSizeF, QRectF
from PySide6.QtGui import (
    QPdfWriter,
    QPageSize,
    QPainter,
    QImage,
)

from print_renderer import PAPER_SIZES_MM


def create_print_pdf(
    image_path,
    output_path,
    paper="4x6",
):
    """Create a physically sized PDF without printing."""

    if paper not in PAPER_SIZES_MM:
        raise ValueError(f"Unsupported paper size: {paper}")

    image = QImage(str(image_path))

    if image.isNull():
        raise ValueError(
            f"Could not open image: {image_path}"
        )

    width_mm, height_mm = PAPER_SIZES_MM[paper]

    output_path = Path(output_path)
    output_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    writer = QPdfWriter(str(output_path))

    writer.setPageSize(
        QPageSize(
            QSizeF(width_mm, height_mm),
            QPageSize.Millimeter
        )
    )

    writer.setPageMargins(
        __import__(
            "PySide6.QtCore",
            fromlist=["QMarginsF"]
        ).QMarginsF(0, 0, 0, 0)
    )

    writer.setResolution(300)

    painter = QPainter()

    if not painter.begin(writer):
        raise RuntimeError("Could not create PDF.")

    try:
        painter.setRenderHint(
            QPainter.SmoothPixmapTransform
        )

        painter.drawImage(
            QRectF(
                0,
                0,
                writer.width(),
                writer.height()
            ),
            image,
            QRectF(image.rect())
        )
    finally:
        painter.end()

    return {
        "output": str(output_path),
        "paper": paper,
        "width_mm": width_mm,
        "height_mm": height_mm,
    }


def export_layout_pdf(output_path, width_mm, height_mm, images):
    """Write rendered layout sheets to one physically sized PDF."""
    from PySide6.QtCore import QMarginsF
    from PySide6.QtGui import QPageLayout
    from PySide6.QtCore import QSaveFile, QIODevice

    device = QSaveFile(str(output_path))
    if not device.open(QIODevice.OpenModeFlag.WriteOnly):
        raise RuntimeError(device.errorString())
    try:
        writer = QPdfWriter(device)
        writer.setResolution(300)
        writer.setPageSize(QPageSize(QSizeF(width_mm, height_mm), QPageSize.Millimeter))
        writer.setPageMargins(QMarginsF(0, 0, 0, 0), QPageLayout.Millimeter)
        painter = QPainter(writer)
        if not painter.isActive():
            raise RuntimeError("Unable to create PDF.")
        try:
            count = 0
            for image in images:
                if image.isNull():
                    raise RuntimeError("Layout renderer returned an empty image.")
                if count and not writer.newPage():
                    raise RuntimeError("Unable to add PDF page.")
                painter.drawImage(QRectF(0, 0, writer.width(), writer.height()), image)
                count += 1
            if not count:
                raise RuntimeError("No layout sheets to export.")
        finally:
            painter.end()
        del painter, writer
        if not device.commit():
            raise RuntimeError(device.errorString())
    except Exception:
        device.cancelWriting()
        raise
    return count
