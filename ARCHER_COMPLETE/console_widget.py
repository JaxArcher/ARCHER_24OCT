# =============================================================================
# File: ARCHER/gui/widgets/console_widget.py
# Conversation console with:
#  - history view
#  - prompt line + Send
#  - theme dropdown (dark + subtle 3D/shadow)
#  - Mute Mic / Stop Cam toggles
# Signals:
#  - prompt_submitted(str)
#  - mic_toggled(bool)   # True=mic enabled, False=muted
#  - cam_toggled(bool)   # True=cam enabled, False=stopped
#  - theme_changed(str)
# Public API:
#  - AVAILABLE_THEMES
#  - set_theme(name: str)
#  - add_message(msg: str)
#  - set_mic_status(listening: bool)
# =============================================================================
from __future__ import annotations

from typing import Dict
from PyQt6.QtCore import pyqtSignal, Qt
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPlainTextEdit, QLineEdit,
    QPushButton, QComboBox, QLabel, QGraphicsDropShadowEffect
)

class ConsoleWidget(QWidget):
    prompt_submitted = pyqtSignal(str)
    mic_toggled = pyqtSignal(bool)
    cam_toggled = pyqtSignal(bool)
    theme_changed = pyqtSignal(str)

    AVAILABLE_THEMES = ["Carbon Cyan", "Nimbus Violet", "Onyx Green", "Glass Noir"]

    def __init__(self, parent=None):
        super().__init__(parent)
        self._mic_enabled = True
        self._cam_enabled = True
        self._current_theme = "Carbon Cyan"

        root = QVBoxLayout(self)
        root.setContentsMargins(8, 8, 8, 8)
        root.setSpacing(8)

        # Top bar: theme + toggles
        top = QHBoxLayout()
        top.setSpacing(8)

        self.theme_label = QLabel("Console Theme:")
        self.theme_combo = QComboBox()
        for t in self.AVAILABLE_THEMES:
            self.theme_combo.addItem(t)
        self.theme_combo.setCurrentText(self._current_theme)
        self.theme_combo.currentTextChanged.connect(self.set_theme)

        self.mic_button = QPushButton("ðŸ”Š Mic: On")
        self.mic_button.setCheckable(True)
        self.mic_button.setChecked(True)
        self.mic_button.clicked.connect(self._toggle_mic)

        self.cam_button = QPushButton("ðŸ“· Cam: On")
        self.cam_button.setCheckable(True)
        self.cam_button.setChecked(True)
        self.cam_button.clicked.connect(self._toggle_cam)

        top.addWidget(self.theme_label)
        top.addWidget(self.theme_combo)
        top.addStretch(1)
        top.addWidget(self.mic_button)
        top.addWidget(self.cam_button)
        root.addLayout(top)

        # History (3D-ish shadow)
        self.history = QPlainTextEdit()
        self.history.setReadOnly(True)
        self.history.setPlaceholderText("Conversation history will appear hereâ€¦")
        self._add_shadow(self.history)
        root.addWidget(self.history)

        # Prompt line + send
        row = QHBoxLayout()
        self.prompt_input = QLineEdit()
        self.prompt_input.setPlaceholderText("Type a command or speakâ€¦")
        self.prompt_input.returnPressed.connect(self.submit_prompt)

        self.send_button = QPushButton("Send")
        self.send_button.clicked.connect(self.submit_prompt)

        row.addWidget(self.prompt_input, 1)
        row.addWidget(self.send_button, 0)
        root.addLayout(row)

        # Apply initial theme
        self.set_theme(self._current_theme)

    # ----------------- UI helpers -----------------
    def _add_shadow(self, w: QWidget):
        eff = QGraphicsDropShadowEffect(self)
        eff.setOffset(0, 2)
        eff.setBlurRadius(16)
        w.setGraphicsEffect(eff)

    # ----------------- Public API -----------------
    def add_message(self, message: str):
        self.history.appendPlainText(message)
        cur = self.history.textCursor()
        cur.movePosition(cur.MoveOperation.End)
        self.history.setTextCursor(cur)

    def submit_prompt(self):
        text = (self.prompt_input.text() or "").strip()
        if text:
            self.prompt_submitted.emit(text)
            self.prompt_input.clear()

    def set_mic_status(self, listening: bool):
        self._mic_enabled = bool(listening)
        self.mic_button.setChecked(self._mic_enabled)
        self.mic_button.setText("ðŸ”Š Mic: On" if self._mic_enabled else "ðŸ”‡ Mic: Off")

    def set_theme(self, name: str):
        self._current_theme = name
        self.setStyleSheet(self._theme_styles().get(name, ""))
        self.theme_changed.emit(name)

    # ----------------- Slots -----------------
    def _toggle_mic(self, checked: bool):
        self._mic_enabled = checked
        self.mic_button.setText("ðŸ”Š Mic: On" if checked else "ðŸ”‡ Mic: Off")
        self.mic_toggled.emit(checked)

    def _toggle_cam(self, checked: bool):
        self._cam_enabled = checked
        self.cam_button.setText("ðŸ“· Cam: On" if checked else "ðŸš« Cam: Off")
        self.cam_toggled.emit(checked)

    # ----------------- Themes -----------------
    def _theme_styles(self) -> Dict[str, str]:
        base = """
        QWidget#ConsoleRoot, ConsoleWidget {{
            background: #0f1115;
        }}
        QPlainTextEdit {{
            background: #0b0d12;
            color: #e8f0ff;
            border: 1px solid #1c2230;
            border-radius: 10px;
            padding: 8px;
        }}
        QLineEdit {{
            background: #0b0d12;
            color: #e8f0ff;
            border: 1px solid #1c2230;
            border-radius: 10px;
            padding: 8px;
        }}
        QPushButton {{
            background: qlineargradient(x1:0,y1:0,x2:0,y2:1,
                         stop:0 #1b2130, stop:1 #0f141f);
            color: #e8f0ff;
            border: 1px solid #2a3347;
            border-radius: 10px;
            padding: 6px 12px;
        }}
        QPushButton:pressed {{
            background: #0f141f;
        }}
        QComboBox {{
            background: #0b0d12;
            color: #e8f0ff;
            border: 1px solid #1c2230;
            border-radius: 8px;
            padding: 4px 8px;
        }}
        """
        return {
            "Carbon Cyan": base + """
                QLabel { color: #9ad6ff; }
                QPlainTextEdit { selection-background-color: #0b3a55; }
                QLineEdit { selection-background-color: #0b3a55; }
                QPushButton { border-color: #24506b; }
            """,
            "Nimbus Violet": base + """
                QLabel { color: #c7a5ff; }
                QPlainTextEdit { selection-background-color: #3c2f57; }
                QLineEdit { selection-background-color: #3c2f57; }
                QPushButton { border-color: #4a3a6f; }
            """,
            "Onyx Green": base + """
                QLabel { color: #8de6c9; }
                QPlainTextEdit { selection-background-color: #1f3a32; }
                QLineEdit { selection-background-color: #1f3a32; }
                QPushButton { border-color: #2e5a4f; }
            """,
            "Glass Noir": base + """
                QLabel { color: #9aa6b2; }
                QPlainTextEdit { background: rgba(8,10,14,0.85); }
                QLineEdit { background: rgba(8,10,14,0.85); }
                QPushButton { background: rgba(18,22,30,0.85); }
            """,
        }