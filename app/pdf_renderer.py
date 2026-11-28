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
