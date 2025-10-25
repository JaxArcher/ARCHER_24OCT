# ==============================================================================
# File: ARCHER/gui/tts_service.py (REPLACE existing content)
# ==============================================================================
# This file is updated to be more robust and prevent crashes.

import pyttsx3
from PyQt6.QtCore import QObject, pyqtSignal, QRunnable, QThreadPool

class TTSWorker(QRunnable):
    def __init__(self, text, signals):
        super().__init__()
        self.text = text
        self.signals = signals

    def run(self):
        try:
            engine = pyttsx3.init()
            engine.say(self.text)
            engine.runAndWait()
        except Exception as e:
            print(f"TTS Worker Error: {e}")
        finally:
            # Always emit the finished signal
            self.signals.finished.emit()

class TTSSignals(QObject):
    """Custom signals for the TTS worker."""
    finished = pyqtSignal()

class TTSService(QObject):
    speaking_started = pyqtSignal()
    speaking_finished = pyqtSignal()

    def __init__(self):
        super().__init__()
        self.threadpool = QThreadPool()
        self._is_speaking = False

    def speak(self, text):
        if self._is_speaking:
            print("TTS Service is busy, request ignored.")
            return

        self._is_speaking = True
        self.speaking_started.emit()
        
        # Create custom signals for this specific worker
        worker_signals = TTSSignals()
        worker_signals.finished.connect(self.on_speak_finished)
        
        worker = TTSWorker(text, worker_signals)
        self.threadpool.start(worker)

    def on_speak_finished(self):
        self._is_speaking = False
        self.speaking_finished.emit()

    def is_speaking(self):
        return self._is_speaking
