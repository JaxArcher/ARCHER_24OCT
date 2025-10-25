# ==============================================================================
# File: ARCHER/gui/widgets/canvas_widget.py
# ==============================================================================
# This widget is the flexible area for displaying charts, images, and other data.

from PyQt6.QtWidgets import QLabel
from PyQt6.QtCore import Qt

class CanvasWidget(QLabel):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setText("Canvas Area")
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setStyleSheet("background-color: #f0f0f0; border: 1px solid #ccc;")

