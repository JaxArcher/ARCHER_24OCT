# ==============================================================================
# File: ARCHER/gui/widgets/webcam_widget.py  (DROP-IN)
# Windows-friendly webcam open with backend selection + graceful errors.
# Adds: start(), stop(), set_enabled(bool), is_running(), "paused" overlay.
# ==============================================================================

import cv2
import requests
import mediapipe as mp
from PyQt6.QtWidgets import QLabel
from PyQt6.QtCore import QTimer, Qt, QThread
from PyQt6.QtGui import QImage, QPixmap, QPainter, QColor, QFont


class LogWorker(QThread):
    def __init__(self, observation_data):
        super().__init__()
        self.observation_data = observation_data
        self.api_url = "http://localhost:8000/agent/log_passive"  # <-- correct endpoint

    def run(self):
        try:
            requests.post(self.api_url, json=self.observation_data, timeout=10)
        except requests.exceptions.RequestException as e:
            print(f"Failed to log passive: {e}")


class WebcamWidget(QLabel):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setText("Connecting to Webcamâ€¦")
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)

        # mediapipe
        self.mp_face_detection = mp.solutions.face_detection
        self.face_detection = self.mp_face_detection.FaceDetection(min_detection_confidence=0.5)
        self.mp_drawing = mp.solutions.drawing_utils

        # runtime state
        self.capture = None
        self._had_error = False
        self._retry_ticks = 0
        self._running = False  # controlled by start()/stop()

        # timer
        self.display_timer = QTimer(self)
        self.display_timer.timeout.connect(self.update_frame)

        # start immediately (keeps your original behavior)
        self.start()

    # ---- public control API ---------------------------------------------------
    def start(self):
        """Open camera and begin updates."""
        if self._running:
            return
        self.capture = self._open_camera()
        self.display_timer.start(33)  # ~30fps
        self._running = True
        self._render_status_text("Connecting to Webcamâ€¦")

    def stop(self):
        """Stop updates and release camera; show paused overlay."""
        if not self._running:
            return
        if self.display_timer.isActive():
            self.display_timer.stop()
        try:
            if self.capture is not None and self.capture.isOpened():
                self.capture.release()
        except Exception:
            pass
        self.capture = None
        self._running = False
        self._render_paused()

    def set_enabled(self, enabled: bool):
        """Console-driven toggle."""
        if enabled:
            self.start()
        else:
            self.stop()

    def is_running(self) -> bool:
        return self._running

    # ---- internals ------------------------------------------------------------
    def _open_camera(self):
        """
        On Windows, force backend selection to avoid 'cannot capture by index'.
        Prefer DSHOW; fall back to MSMF; finally try default.
        """
        # Try backends in order
        for be in (cv2.CAP_DSHOW, cv2.CAP_MSMF, cv2.CAP_ANY):
            cap = cv2.VideoCapture(0, be)
            if cap is not None and cap.isOpened():
                return cap
            try:
                cap.release()
            except Exception:
                pass

        self._render_error(
            "Webcam not available.\n"
            "â€¢ Is another app using the camera?\n"
            "â€¢ Windows Privacy > Camera: allow desktop apps\n"
            "â€¢ Try unplug/replug camera"
        )
        return None

    def _render_status_text(self, text, color=QColor(220, 220, 220)):
        pm = QPixmap(self.size())
        pm.fill(Qt.GlobalColor.black)
        painter = QPainter(pm)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(color)
        painter.setFont(QFont("Segoe UI", 12, QFont.Weight.Bold))
        rect = self.rect()
        painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, text)
        painter.end()
        self.setPixmap(pm)

    def _render_error(self, text):
        self._render_status_text(text, QColor(255, 80, 80))
        self._had_error = True

    def _render_paused(self):
        self._render_status_text("Camera paused â€” click button to resume", QColor(180, 180, 180))

    def update_frame(self):
        # If camera is intentionally stopped, do nothing.
        if not self._running:
            return

        # If no capture (error/locked), retry periodically.
        if self.capture is None:
            self._retry_ticks += 1
            if self._retry_ticks % 60 == 0:  # ~2s at 33ms ticks
                self.capture = self._open_camera()
            return

        ok, frame = self.capture.read()
        if not ok:
            # Backend dropped; close and retry later
            try:
                self.capture.release()
            except Exception:
                pass
            self.capture = None
            self._render_error("Webcam read failed.\nRetryingâ€¦")
            return

        # Face detection (RGB for mediapipe)
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = self.face_detection.process(rgb)

        if results.detections:
            for det in results.detections:
                self.mp_drawing.draw_detection(frame, det)
            # Fire-and-forget passive log (debounced by your backend)
            self.log_observation({"kind": "face_seen", "value": 1})

        # Convert to QImage and display
        disp = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        h, w, ch = disp.shape
        qt_img = QImage(disp.data, w, h, ch * w, QImage.Format.Format_RGB888)
        pm = QPixmap.fromImage(qt_img)
        self.setPixmap(
            pm.scaled(
                self.size(),
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
        )

    def log_observation(self, payload):
        self.log_worker = LogWorker(payload)
        self.log_worker.start()

    def shutdown(self):
        print("Shutting down webcam widgetâ€¦")
        try:
            if self.display_timer.isActive():
                self.display_timer.stop()
        except Exception:
            pass
        try:
            if self.capture is not None and self.capture.isOpened():
                self.capture.release()
        except Exception:
            pass
        try:
            self.face_detection.close()
        except Exception:
            pass

    # Keep overlays correct after resize
    def resizeEvent(self, event):
        super().resizeEvent(event)
        if not self._running:
            self._render_paused()
        elif self.capture is None and self._had_error:
            self._render_error("Webcam not available.\nRetryingâ€¦")