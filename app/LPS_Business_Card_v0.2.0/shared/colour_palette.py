"""Shared 42-colour swatch grid for Linux Photo Studio design modules."""
from PySide6.QtWidgets import QPushButton, QGridLayout

SWATCHES = ['#ffffff','#eeeeee','#cccccc','#999999','#666666','#222222',
      '#fff2cc','#ffe599','#f6b26b','#e69138','#cc0000','#990000',
      '#f4cccc','#ea9999','#e06666','#c27ba0','#a64d79','#741b47',
      '#ead1dc','#d5a6bd','#c9daf8','#9fc5e8','#6fa8dc','#3d85c6',
      '#d9ead3','#b6d7a8','#93c47d','#6aa84f','#38761d','#274e13',
      '#d0e0e3','#a2c4c9','#76a5af','#45818e','#134f5c','#073763',
      '#d9d2e9','#b4a7d6','#8e7cc3','#674ea7','#351c75','#000000']

def make_swatch_grid(on_select, columns=6, button_width=68, button_height=48):
    grid = QGridLayout()
    grid.setSpacing(7)
    for index, value in enumerate(SWATCHES):
        item = QPushButton('')
        item.setFixedSize(button_width, button_height)
        item.setToolTip(value)
        item.setStyleSheet(
            f'QPushButton {{background:{value}; border:2px solid #777; border-radius:4px;}} '
            'QPushButton:hover {border:3px solid #1867ad;}'
        )
        item.clicked.connect(lambda checked=False, colour=value: on_select(colour))
        grid.addWidget(item, index // columns, index % columns)
    return grid
