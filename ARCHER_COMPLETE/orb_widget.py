# ======================================================================
# File: ARCHER/gui/widgets/orb_widget.py   (DROP-IN)
# ======================================================================
from __future__ import annotations

from math import sin, pi

from PyQt6.QtCore import Qt, QTimer, QSize, QRectF
from PyQt6.QtGui import QColor, QPainter, QRadialGradient, QPen, QBrush
from PyQt6.QtWidgets import QWidget


class OrbWidget(QWidget):
    """
    Animated, themeable orb used as the TTS visualizer.
    Public API expected by MainWindow:
      - THEMES (list[str])
      - set_theme(name: str) -> None
      - start_pulsing() / stop_pulsing() -> None
    """

    THEMES = ["Neon Core", "Carbon Cyan", "Aurora Lens", "Holo Grid"]

    _PALETTES = {
        "Neon Core": dict(
            bg="#0b0f14", core="#1ec8ff", ring="#9ee8ff", glow="#12b6ff"
        ),
        "Carbon Cyan": dict(
            bg="#0d1117", core="#00c2c7", ring="#66f0f4", glow="#19e3e9"
        ),
        "Aurora Lens": dict(
            bg="#0a0a12", core="#8a7dff", ring="#d0caff", glow="#a596ff"
        ),
        "Holo Grid": dict(
            bg="#0b0b0f", core="#00e0a8", ring="#a7ffe6", glow="#3cf2c1"
        ),
    }

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setMinimumSize(220, 220)

        self._theme_name = "Neon Core"
        self._pulsing = False
        self._phase = 0.0

        # animation timing (~60 fps)
        self._timer = QTimer(self)
        self._timer.setInterval(16)
        self._timer.timeout.connect(self._tick)
        self._timer.start()

    # --------------------- Public API --------------------- #
    def set_theme(self, name: str) -> None:
        if name in self._PALETTES:
            self._theme_name = name
            self.update()

    def start_pulsing(self) -> None:
        self._pulsing = True

    def stop_pulsing(self) -> None:
        self._pulsing = False

    # --------------------- Animation ---------------------- #
    def _tick(self) -> None:
        # When speaking (pulsing), speed up; otherwise idle â€œbreathingâ€.
        speed = 2.2 if self._pulsing else 0.7
        self._phase = (self._phase + 0.016 * speed) % (2 * pi)
        self.update()

    # --------------------- Painting ----------------------- #
    def sizeHint(self) -> QSize:
        return QSize(320, 320)

    def _col(self, hex_color: str, alpha: int) -> QColor:
        c = QColor(hex_color)
        c.setAlpha(max(0, min(255, alpha)))
        return c

    def paintEvent(self, e) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        pal = self._PALETTES.get(self._theme_name, self._PALETTES["Neon Core"])
        bg = pal["bg"]
        core = pal["core"]
        ring = pal["ring"]
        glow = pal["glow"]

        rect = self.rect()
        cx = rect.center().x()
        cy = rect.center().y()
        radius = min(rect.width(), rect.height()) * 0.42

        # Idle breathing is subtle; speaking pulse is stronger
        amp = (0.12 if self._pulsing else 0.05) * radius
        pulse = sin(self._phase) * amp

        # --- Background fill (soft vignette) ---
        p.save()
        p.fillRect(rect, self._col(bg, 255))
        p.restore()

        # --- Outer glow ---
        p.save()
        glow_radius = radius + 34 + pulse * 0.5
        g = QRadialGradient(cx, cy, glow_radius)
        g.setColorAt(0.0, self._col(glow, 110))
        g.setColorAt(0.6, self._col(glow, 40))
        g.setColorAt(1.0, self._col(glow, 0))
        p.setBrush(QBrush(g))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawEllipse(QRectF(cx - glow_radius, cy - glow_radius, glow_radius * 2, glow_radius * 2))
        p.restore()

        # --- Core sphere (radial) ---
        p.save()
        core_r = radius * 0.88 + pulse * 0.35
        cg = QRadialGradient(cx - core_r * 0.2, cy - core_r * 0.2, core_r * 1.2)
        cg.setColorAt(0.0, self._col(core, 220))
        cg.setColorAt(0.55, self._col(core, 160))
        cg.setColorAt(1.0, self._col(bg, 60))
        p.setBrush(QBrush(cg))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawEllipse(QRectF(cx - core_r, cy - core_r, core_r * 2, core_r * 2))
        p.restore()

        # --- Highlight ring ---
        p.save()
        ring_r = radius + pulse * 0.25
        pen = QPen(self._col(ring, 210))
        pen.setWidthF(max(1.5, ring_r * 0.05))
        p.setPen(pen)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawEllipse(QRectF(cx - ring_r, cy - ring_r, ring_r * 2, ring_r * 2))
        p.restore()

        # --- Inner specular highlight ---
        p.save()
        spec_r = core_r * 0.45
        sg = QRadialGradient(cx - core_r * 0.35, cy - core_r * 0.35, spec_r)
        sg.setColorAt(0.0, self._col("#FFFFFF", 110))
        sg.setColorAt(1.0, self._col("#FFFFFF", 0))
        p.setBrush(QBrush(sg))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawEllipse(QRectF(cx - spec_r, cy - spec_r, spec_r * 2, spec_r * 2))
        p.restore()