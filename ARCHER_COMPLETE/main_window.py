# ==============================================================================
# File: ARCHER/gui/main_window.py   (DROP-IN)
# ==============================================================================
from __future__ import annotations

import os
import uuid
import webbrowser
from pathlib import Path
from datetime import datetime

import requests

from PyQt6.QtCore import Qt, QThread, pyqtSignal, QTimer, QSize, QEvent
from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QGridLayout, QMessageBox, QVBoxLayout, QHBoxLayout,
    QLabel, QComboBox
)

# --- Widgets & services (existing files in your repo) ---
from webcam_widget import WebcamWidget
from console_widget import ConsoleWidget
from orb_widget import OrbWidget
from canvas_widget import CanvasWidget
from tts_service import TTSService

# Optional STT (voice) â€“ if missing, GUI still runs.
try:
    from stt_service import STTService   # faster-whisper + VAD with wake-word "archer"
    HAS_STT = True
except Exception:
    HAS_STT = False

# State manager (single source of truth)
try:
    from state_manager import get_state_manager, SystemState
except ImportError:
    # if your project keeps it under ARCHER/
    from ARCHER.state_manager import get_state_manager, SystemState


# ------------------------------------------------------------------------------
# HTTP workers (keep UI responsive)
# ------------------------------------------------------------------------------
class ReminderCheckWorker(QThread):
    reminders_fetched = pyqtSignal(list)
    error_occurred = pyqtSignal(str)

    def run(self):
        try:
            r = requests.get("http://localhost:8000/agent/reminders", timeout=10)
            r.raise_for_status()
            self.reminders_fetched.emit(r.json())
        except requests.exceptions.RequestException as e:
            self.error_occurred.emit(f"Reminder Check Error: {e}")


class ReminderCompleteWorker(QThread):
    def __init__(self, reminder_id: int):
        super().__init__()
        self.reminder_id = reminder_id

    def run(self):
        try:
            requests.post(
                f"http://localhost:8000/agent/reminders/{self.reminder_id}/complete",
                timeout=10
            )
        except requests.exceptions.RequestException:
            pass


class BackendWorker(QThread):
    response_received = pyqtSignal(dict)
    error_occurred = pyqtSignal(str)

    def __init__(self, messages):
        super().__init__()
        self.messages = messages
        self.api_url = "http://localhost:8000/agent/invoke"

    def run(self):
        try:
            payload = {"messages": self.messages}
            r = requests.post(self.api_url, json=payload, timeout=180)
            r.raise_for_status()
            self.response_received.emit(r.json())
        except requests.exceptions.RequestException as e:
            self.error_occurred.emit(f"API Error: {e}")


# ------------------------------------------------------------------------------
# Main Window
# ------------------------------------------------------------------------------
class MainWindow(QMainWindow):
    """
    ARCHER desktop UI

    - Webcam (with face overlay handled in widget)
    - Console (history + prompt, theme menu, mic/cam buttons)
    - Orb (TTS visualizer)
    - Canvas (scratch render area)
    - TTS (speaks agent replies; orb pulses while speaking)
    - STT (optional): wake phrases + 'confirm'/'cancel'
    - Short, clean confirmation text for PC-control plans
    - Reminder polling
    - Idle â†’ Dormant after 10 minutes (state_manager-coordinated). Wake by saying â€œarcherâ€.
    """

    # Legacy file lock (observer compatibility; state_manager is authoritative)
    GUI_LOCK = Path(r"D:\AI\ARCHER\backend_data\gui_active.lock")

    def __init__(self):
        super().__init__()
        self.setWindowTitle("ARCHER Interface")
        self.resize(1200, 820)

        # ---- State manager ----
        self.state_mgr = get_state_manager()
        self.session_id = f"gui-{uuid.uuid4().hex[:8]}"
        try:
            self.state_mgr.gui_started(self.session_id)
        except Exception:
            pass

        # ---- State ----
        self.message_history = []           # [{role:"user"/"assistant", content:str}]
        self.worker: BackendWorker | None = None
        self.reminder_queue = []
        self.triggered_reminder_ids = set()
        self.pending_plan = None            # cache a plan awaiting confirmation
        self.awaiting_confirmation = False
        self._cam_enabled = True

        # ---- Services ----
        self.tts = TTSService()
        self.stt = STTService() if HAS_STT else None

        # ---- Central layout ----
        central = QWidget()
        self.setCentralWidget(central)
        outer = QVBoxLayout(central)

        # Top toolbar (themes + mic status)
        top_row = QHBoxLayout()
        top_row.setContentsMargins(4, 4, 4, 4)

        self.orb = OrbWidget()
        self.webcam = WebcamWidget()
        self.console = ConsoleWidget()
        self.canvas = CanvasWidget()

        # Optional theme dropdowns (no-op if widget lacks API)
        try:
            v_label = QLabel("Visualizer:")
            self.vis_combo = QComboBox()
            theme_names = list(getattr(OrbWidget, "THEMES", ["Neon Core", "Carbon Cyan", "Aurora Lens", "Holo Grid"]))
            for name in theme_names:
                self.vis_combo.addItem(name)
            if hasattr(self.orb, "set_theme"):
                self.vis_combo.setCurrentText(theme_names[0])
                self.orb.set_theme(theme_names[0])
                self.vis_combo.currentTextChanged.connect(self.orb.set_theme)
            top_row.addWidget(v_label)
            top_row.addWidget(self.vis_combo)
        except Exception:
            pass

        try:
            c_label = QLabel("Console:")
            self.con_combo = QComboBox()
            names = list(getattr(self.console, "AVAILABLE_THEMES", ["Carbon Cyan", "Nimbus Violet", "Onyx Green", "Glass Noir"]))
            for name in names:
                self.con_combo.addItem(name)
            if hasattr(self.console, "set_theme"):
                # start with first theme
                self.console.set_theme(names[0])
                self.con_combo.setCurrentText(names[0])
                self.con_combo.currentTextChanged.connect(self.console.set_theme)
            # mirror dropdown inside ConsoleWidget if it emits theme_changed
            if hasattr(self.console, "theme_changed"):
                self.console.theme_changed.connect(self.con_combo.setCurrentText)
            top_row.addSpacing(12)
            top_row.addWidget(c_label)
            top_row.addWidget(self.con_combo)
        except Exception:
            pass

        top_row.addStretch(1)

        # Tiny mic status indicator
        self.mic_label = QLabel()
        if self.stt:
            self.mic_label.setText("ðŸŽ¤ listening")
            self.mic_label.setStyleSheet("color:#9ee37d; font-weight:600;")
        else:
            self.mic_label.setText("ðŸŽ¤ off")
            self.mic_label.setStyleSheet("color:#aaa;")
        top_row.addWidget(self.mic_label)

        outer.addLayout(top_row)

        grid = QGridLayout()
        grid.setContentsMargins(6, 6, 6, 6)
        grid.setSpacing(8)

        grid.addWidget(self.webcam, 0, 0)
        grid.addWidget(self.orb,    0, 1)
        grid.addWidget(self.console, 1, 0)
        grid.addWidget(self.canvas,  1, 1)

        grid.setColumnStretch(0, 1)
        grid.setColumnStretch(1, 1)
        grid.setRowStretch(0, 2)
        grid.setRowStretch(1, 1)

        outer.addLayout(grid)

        # ---- Signals ----
        self.console.prompt_submitted.connect(self.handle_user_prompt)
        if hasattr(self.console, "mic_toggled"):
            self.console.mic_toggled.connect(self._on_mic_toggled)
        if hasattr(self.console, "cam_toggled"):
            self.console.cam_toggled.connect(self._on_cam_toggled)

        self.tts.speaking_started.connect(self.on_tts_started)
        self.tts.speaking_finished.connect(self.on_tts_finished)

        if self.stt:
            # STT wake gate + status
            if hasattr(self.stt, "final_text"):
                self.stt.final_text.connect(self.on_stt_phrase)
            elif hasattr(self.stt, "transcript_ready"):
                self.stt.transcript_ready.connect(self.on_stt_phrase)
            if hasattr(self.stt, "status"):
                self.stt.status.connect(self._on_stt_status)

        # ---- Reminder timer ----
        self.reminder_timer = QTimer(self)
        self.reminder_timer.timeout.connect(self.check_for_reminders)
        self.reminder_timer.start(60_000)

        # ---- Observer camera lock (legacy) ----
        try:
            self.GUI_LOCK.write_text("1")
        except Exception:
            pass

        # ---- Ensure window fully on screen ----
        self._ensure_on_screen()

        # ---- Idle â†’ Dormant after 10 min ----
        self._idle_ms = 10 * 60 * 1000
        self._idle_timer = QTimer(self)
        self._idle_timer.setSingleShot(True)
        self._idle_timer.timeout.connect(self._enter_dormant)
        self._idle_timer.start(self._idle_ms)
        self.installEventFilter(self)

    # ------------------------------------------------------------------
    # Fit on screen if not maximized
    # ------------------------------------------------------------------
    def _ensure_on_screen(self):
        screen = self.screen().availableGeometry()
        w = min(self.width(), int(screen.width() * 0.98))
        h = min(self.height(), int(screen.height() * 0.98))
        self.resize(QSize(w, h))
        x = max(screen.left() + 8, min(self.x(), screen.right() - w - 8))
        y = max(screen.top() + 8, min(self.y(), screen.bottom() - h - 8))
        self.move(x, y)

    # ------------------------------------------------------------------
    # Event filter â†’ reset idle on activity
    # ------------------------------------------------------------------
    def eventFilter(self, obj, event):
        if event.type() in (
            QEvent.Type.MouseButtonPress, QEvent.Type.MouseMove, QEvent.Type.Wheel,
            QEvent.Type.KeyPress, QEvent.Type.FocusIn
        ):
            self._enter_active()
        return super().eventFilter(obj, event)

    def _enter_active(self):
        self._idle_timer.start(self._idle_ms)
        try:
            self.state_mgr.gui_activity()
        except Exception:
            pass
        if self.stt:
            self.mic_label.setText("ðŸŽ¤ listening")
            self.mic_label.setStyleSheet("color:#9ee37d; font-weight:600;")

    def _enter_dormant(self):
        try:
            self.state_mgr.transition_to_dormant()
        except Exception:
            pass
        self.console.add_message("[mode] Dormant â€” say â€œarcherâ€ to wake")
        if self.stt:
            self.mic_label.setText("ðŸŽ¤ dormant")
            self.mic_label.setStyleSheet("color:#f5a623; font-weight:600;")

    def _on_stt_status(self, msg: str):
        # STTService emits "wake:awake" when wake phrase heard
        if msg == "wake:awake":
            self._enter_active()

    # ------------------------------------------------------------------
    # Reminders
    # ------------------------------------------------------------------
    def check_for_reminders(self):
        self.rem_worker = ReminderCheckWorker()
        self.rem_worker.reminders_fetched.connect(self.process_reminders)
        self.rem_worker.error_occurred.connect(self.handle_error)
        self.rem_worker.start()

    def process_reminders(self, reminders):
        now = datetime.now()
        for r in reminders:
            try:
                t = datetime.strptime(r['time'], "%I:%M %p").time()
                if t <= now.time() and r['id'] not in self.triggered_reminder_ids:
                    self.triggered_reminder_ids.add(r['id'])
                    self.reminder_queue.append(r)
            except Exception:
                pass

        if self.reminder_queue and not self.tts.is_speaking():
            self._speak_next_reminder()

    def _speak_next_reminder(self):
        if not self.reminder_queue or self.tts.is_speaking():
            return
        r = self.reminder_queue.pop(0)
        ReminderCompleteWorker(r['id']).start()
        text = f"Reminder: {r['text']}"
        QMessageBox.information(self, "ARCHER Reminder", text)
        self.console.add_message(f"Reminder: {r['text']}")
        self.tts.speak(text)

    # ------------------------------------------------------------------
    # STT â‡„ TTS coordination
    # ------------------------------------------------------------------
    def on_tts_started(self):
        # Pulse the orb while speaking and pause mic to avoid echo
        if hasattr(self.orb, "start_pulsing"):
            self.orb.start_pulsing()
        if self.stt and hasattr(self.stt, "pause"):
            self.stt.pause()
        if self.stt:
            self.mic_label.setText("ðŸŽ¤ paused")
            self.mic_label.setStyleSheet("color:#f5a623; font-weight:600;")

    def on_tts_finished(self):
        if hasattr(self.orb, "stop_pulsing"):
            self.orb.stop_pulsing()
        if self.reminder_queue and not self.tts.is_speaking():
            self._speak_next_reminder()
        if self.stt and hasattr(self.stt, "resume"):
            self.stt.resume()
        if self.stt:
            self.mic_label.setText("ðŸŽ¤ listening")
            self.mic_label.setStyleSheet("color:#9ee37d; font-weight:600;")

    # ------------------------------------------------------------------
    # Voice phrases
    # ------------------------------------------------------------------
    def on_stt_phrase(self, text: str):
        s = (text or "").strip().lower()
        if not s:
            return

        # Voice confirmation for pending plan
        if self.awaiting_confirmation and self.pending_plan:
            if s in ("confirm", "okay", "ok", "do it", "yes", "yep", "sure"):
                self._execute_control_plan(self.pending_plan)
                self.pending_plan = None
                self.awaiting_confirmation = False
                return
            if s in ("cancel", "stop", "no", "nope"):
                self.console.add_message("PC Control: cancelled.")
                self.pending_plan = None
                self.awaiting_confirmation = False
                return

        # If GUI is dormant, ignore regular phrases (wake handled by status hook)
        try:
            if self.state_mgr.state.current_state == SystemState.GUI_DORMANT:
                return
        except Exception:
            pass

        # Normal handling
        self.console.prompt_input.setText(text)
        self.handle_user_prompt(text)

    # ------------------------------------------------------------------
    # Prompt handling â†’ backend
    # ------------------------------------------------------------------
    def handle_user_prompt(self, text: str):
        text = (text or "").strip()
        if not text:
            return

        # record activity
        self._enter_active()

        # Console + history (roles backend expects: 'user' / 'assistant')
        self.console.add_message(f"You: {text}")
        self.message_history.append({"role": "user", "content": text})

        # Fire the request
        self.worker = BackendWorker(self.message_history)
        self.worker.response_received.connect(self.handle_backend_response)
        self.worker.error_occurred.connect(self.handle_error)
        self.worker.start()

    def handle_backend_response(self, data: dict):
        # Backend returns: {"final_response": str|None, "control_plan": {...}|None}
        reply = data.get("final_response") or data.get("reply") or ""
        plan = data.get("control_plan") or data.get("plan")

        if reply:
            self.console.add_message(f"ARCHER: {reply}")
            self.message_history.append({"role": "assistant", "content": reply})
            # track conversation to state manager (optional)
            try:
                self.state_mgr.add_conversation_turn(
                    self._last_user_text(), reply
                )
            except Exception:
                pass
            self.tts.speak(reply)

        if plan and isinstance(plan, dict):
            actions = plan.get("actions") or []
            if not actions:
                return

            # Short confirmation UX
            human_desc = self._short_plan_summary(actions)
            self.pending_plan = plan
            self.awaiting_confirmation = True

            # Ask verbally if we have STT; otherwise show a concise dialog.
            if not self._maybe_voice_only_confirm(human_desc):
                if self._confirm_box(human_desc):
                    self._execute_control_plan(plan)
                    self.pending_plan = None
                    self.awaiting_confirmation = False
                else:
                    self.console.add_message("PC Control: cancelled.")
                    self.pending_plan = None
                    self.awaiting_confirmation = False

    def _last_user_text(self) -> str:
        for m in reversed(self.message_history):
            if m.get("role") == "user":
                return m.get("content", "")
        return ""

    def handle_error(self, msg: str):
        self.console.add_message(f"Error: {msg}")

    # ------------------------------------------------------------------
    # Control plan helpers
    # ------------------------------------------------------------------
    def _short_plan_summary(self, actions: list[dict]) -> str:
        a = actions[0]
        kind = a.get("kind", "")
        params = a.get("params", {}) or {}
        if kind == "open_url":
            url = params.get("url", "")
            domain = self._domain_from_url(url) or url
            return f"Open {domain}"
        if kind == "open_app":
            name = params.get("name", "")
            return f"Open {name or 'app'}"
        if kind == "run_command":
            return "Run command"
        return "Execute requested action"

    def _maybe_voice_only_confirm(self, human_desc: str) -> bool:
        """If STT is active, ask verbally and allow 'confirm/cancel' by voice."""
        if not self.stt:
            return False
        phrase = f"{human_desc}. Say 'confirm' to proceed, or 'cancel' to stop."
        self.tts.speak(phrase)
        return True

    def _confirm_box(self, human_desc: str) -> bool:
        m = QMessageBox(self)
        m.setWindowTitle("ARCHER â€” Confirm PC Control")
        m.setText(f"{human_desc}. OK to proceed?")
        m.setStandardButtons(QMessageBox.StandardButton.Ok | QMessageBox.StandardButton.Cancel)
        m.setDefaultButton(QMessageBox.StandardButton.Ok)
        res = m.exec()
        return res == QMessageBox.StandardButton.Ok

    def _execute_control_plan(self, plan: dict):
        actions = plan.get("actions") or []
        for action in actions:
            kind = action.get("kind")
            params = action.get("params") or {}
            try:
                if kind == "open_url":
                    url = params.get("url", "")
                    if url:
                        webbrowser.open(url, new=2)
                        self.console.add_message(f"EXECUTED: Opened URL: {url}")
                elif kind == "open_app":
                    name = params.get("name", "")
                    if name:
                        try:
                            os.startfile(name)  # Windows only
                            self.console.add_message(f"EXECUTED: Launched app: {name}")
                        except Exception:
                            webbrowser.open(f"https://www.google.com/search?q={name}", new=2)
                            self.console.add_message(f"EXECUTED: Web search for: {name}")
                elif kind == "run_command":
                    cmd = params.get("cmd", "")
                    if cmd:
                        os.system(cmd)
                        self.console.add_message(f"EXECUTED: {cmd}")
                else:
                    self.console.add_message(f"(Unsupported action: {kind})")
            except Exception as e:
                self.console.add_message(f"Execution error: {e}")

    # ------------------------------------------------------------------
    # Console buttons (mic/cam)
    # ------------------------------------------------------------------
    def _on_mic_toggled(self, on: bool):
        if not self.stt:
            self.console.add_message("(Mic control unavailable: STT not configured)")
            return
        if on:
            if hasattr(self.stt, "resume"):
                self.stt.resume()
            self.mic_label.setText("ðŸŽ¤ listening")
            self.mic_label.setStyleSheet("color:#9ee37d; font-weight:600;")
            self.console.add_message("Mic: on")
        else:
            if hasattr(self.stt, "pause"):
                self.stt.pause()
            self.mic_label.setText("ðŸŽ¤ muted")
            self.mic_label.setStyleSheet("color:#aaa; font-weight:600;")
            self.console.add_message("Mic: muted")

    def _on_cam_toggled(self, on: bool):
        # Our WebcamWidget reopens the camera automatically if capture is None.
        # To stop: shutdown; To resume: set capture None and let its retry loop reopen.
        self._cam_enabled = bool(on)
        if not self._cam_enabled:
            try:
                self.webcam.shutdown()
            except Exception:
                pass
            self.console.add_message("Camera: stopped")
        else:
            try:
                # nudge it to reopen soon
                setattr(self.webcam, "_retry_ticks", 0)
                self.webcam.capture = None
            except Exception:
                pass
            self.console.add_message("Camera: startingâ€¦")

    # ------------------------------------------------------------------
    # Utilities
    # ------------------------------------------------------------------
    @staticmethod
    def _domain_from_url(url: str) -> str:
        try:
            from urllib.parse import urlparse
            netloc = urlparse(url).netloc
            return netloc or ""
        except Exception:
            return ""

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------
    def showEvent(self, event):
        super().showEvent(event)
        # Start STT once window is visible (avoids mic device races)
        if self.stt and hasattr(self.stt, "start") and not getattr(self.stt, "_started", False):
            try:
                self.stt.start()
                self.stt._started = True  # soft mark
                self.mic_label.setText("ðŸŽ¤ listening")
                self.mic_label.setStyleSheet("color:#9ee37d; font-weight:600;")
            except Exception:
                pass

    def closeEvent(self, event):
        # Release camera to observer
        try:
            self.GUI_LOCK.unlink(missing_ok=True)
        except Exception:
            pass

        # Clean up workers
        try:
            self.webcam.shutdown()
        except Exception:
            pass
        try:
            if self.worker and self.worker.isRunning():
                self.worker.quit()
                self.worker.wait()
        except Exception:
            pass

        # Stop STT softly
        if self.stt and hasattr(self.stt, "stop"):
            try:
                self.stt.stop()
            except Exception:
                pass

        # Inform state manager
        try:
            self.state_mgr.gui_closed()
        except Exception:
            pass

        event.accept()