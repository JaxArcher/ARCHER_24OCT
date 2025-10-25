# ==============================================================================
# File: ARCHER/gui/stt_service.py   (DROP-IN with wake-word gate)
# ==============================================================================
from __future__ import annotations

import os
import threading
import queue
import time
from typing import Optional, Iterable

import numpy as np
from PyQt6.QtCore import QObject, pyqtSignal

import sounddevice as sd
import webrtcvad
from faster_whisper import WhisperModel


def _norm(txt: str) -> str:
    return "".join(ch.lower() for ch in txt if ch.isalnum() or ch.isspace()).strip()


class STTService(QObject):
    """
    Continuous STT with WebRTC VAD + Whisper (faster-whisper).
    - Emits `final_text(str)` for each recognized phrase that passes wake-word gating.
    - Public controls: start(), stop(), pause(), resume()
    - Wake gating: require saying "archer ..." (or "hey archer ...") first; then stays
      awake for a short window so follow-ups don't need the wake word.

    Signals:
      - final_text(str): phrase ready for the app
      - status(str): small state/debug breadcrumbs (optional to display)
    """
    final_text = pyqtSignal(str)
    status = pyqtSignal(str)

    def __init__(
        self,
        sample_rate: int = 16000,
        vad_aggressiveness: int = 2,   # 0..3
        min_voice_ms: int = 200,
        max_silence_ms: int = 800,
    ):
        super().__init__()
        self.sample_rate = sample_rate
        self.block_ms = 20
        self.block_size = int(self.sample_rate * self.block_ms / 1000)

        # runtime state
        self._running = False
        self._paused = False
        self._stop_evt = threading.Event()
        self._audio_q: "queue.Queue[bytes]" = queue.Queue(maxsize=200)
        self._thread: Optional[threading.Thread] = None
        self._stream: Optional[sd.InputStream] = None

        # VAD + segmentation
        self.vad = webrtcvad.Vad(vad_aggressiveness)
        self._segment_bytes: bytearray = bytearray()
        self._voiced_ms = 0
        self._silence_ms = 0
        self._in_segment = False
        self._min_voice_ms = min_voice_ms
        self._max_silence_ms = max_silence_ms

        # ASR model (lazy)
        self._model: Optional[WhisperModel] = None
        self._model_lock = threading.Lock()
        self.model_name = os.environ.get("FAST_WHISPER_MODEL", "base.en")
        self.model_device = os.environ.get("FAST_WHISPER_DEVICE", "auto")

        # -------- Wake-word gate --------
        # require saying one of these to "wake"
        self.require_wake_word: bool = True
        self.wake_phrases: tuple[str, ...] = ("archer", "hey archer")
        self.sleep_phrases: tuple[str, ...] = ("go to sleep", "archer sleep")
        self._awake_until: float = 0.0
        self.awake_timeout_sec: float = 12.0

        # confirmations can pass even when sleeping (so you can approve a pending plan)
        self.confirm_passthrough: tuple[str, ...] = ("confirm", "okay", "ok", "cancel", "no")

    # -------------------- lifecycle --------------------

    def start(self):
        if self._running:
            return
        self._running = True
        self._paused = False
        self._stop_evt.clear()
        try:
            self._stream = sd.InputStream(
                channels=1,
                dtype="int16",
                samplerate=self.sample_rate,
                blocksize=self.block_size,
                callback=self._on_audio,
            )
            self._stream.start()
        except Exception as e:
            self.status.emit(f"stt_mic_error:{e}")
            self._running = False
            return
        self._thread = threading.Thread(target=self._loop, name="STTService", daemon=True)
        self._thread.start()
        self.status.emit("stt_started")

    def stop(self):
        self._paused = True
        self._running = False
        self._stop_evt.set()
        try:
            if self._stream:
                self._stream.close()
        except Exception:
            pass
        self._stream = None
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=1.5)
        self._thread = None
        self.status.emit("stt_stopped")

    def pause(self):
        self._paused = True
        self.status.emit("stt_paused")

    def resume(self):
        self._paused = False
        self.status.emit("stt_resumed")

    # -------------------- audio/VAD loop --------------------

    def _on_audio(self, indata, frames, time_info, status):
        if not self._running:
            return
        try:
            self._audio_q.put_nowait(bytes(indata))
        except queue.Full:
            # drop if overflowing
            pass

    def _loop(self):
        while not self._stop_evt.is_set():
            try:
                frame = self._audio_q.get(timeout=0.1)
            except queue.Empty:
                continue

            if self._paused or not self._running:
                self._reset_segment()
                continue

            try:
                voiced = self.vad.is_speech(frame, self.sample_rate)
            except Exception:
                voiced = False

            if voiced:
                self._segment_bytes.extend(frame)
                self._voiced_ms += self.block_ms
                self._silence_ms = 0
                if not self._in_segment and self._voiced_ms >= self._min_voice_ms:
                    self._in_segment = True
            else:
                if self._in_segment:
                    self._silence_ms += self.block_ms
                    if self._silence_ms >= self._max_silence_ms:
                        self._finalize_segment()
                        self._reset_segment()
                else:
                    self._voiced_ms = max(0, self._voiced_ms - self.block_ms)

        # flush on exit
        if self._in_segment and self._segment_bytes:
            self._finalize_segment()
        try:
            if self._stream:
                self._stream.close()
        except Exception:
            pass

    def _reset_segment(self):
        self._segment_bytes = bytearray()
        self._voiced_ms = 0
        self._silence_ms = 0
        self._in_segment = False

    # -------------------- ASR --------------------

    def _ensure_model(self):
        with self._model_lock:
            if self._model is None:
                # int8 is fast and CPU-friendly
                self._model = WhisperModel(self.model_name, device=self.model_device, compute_type="int8")
                self.status.emit(f"stt_model_loaded:{self.model_name}")

    def _transcribe_numpy(self, audio_f32: np.ndarray) -> str:
        try:
            self._ensure_model()
            segments, info = self._model.transcribe(
                audio_f32,
                language="en",
                vad_filter=False,  # we already VAD
                beam_size=1,
                word_timestamps=False,
            )
            out: list[str] = []
            for seg in segments:
                t = getattr(seg, "text", "") or ""
                t = t.strip()
                if t:
                    out.append(t)
            return " ".join(out).strip()
        except Exception as e:
            self.status.emit(f"stt_asr_error:{e}")
            return ""

    def _finalize_segment(self):
        if not self._segment_bytes:
            return
        pcm = np.frombuffer(self._segment_bytes, dtype=np.int16).astype(np.float32) / 32768.0
        text = self._transcribe_numpy(pcm)
        if not text:
            return
        if self._passes_wake_gate(text):
            cleaned = self._strip_wake(text)
            if cleaned:
                self.final_text.emit(cleaned)

    # -------------------- Wake-word logic --------------------

    def _now(self) -> float:
        return time.monotonic()

    def _awake(self) -> bool:
        return self._now() < self._awake_until

    def _wake(self):
        self._awake_until = self._now() + self.awake_timeout_sec
        self.status.emit("wake:awake")

    def _sleep(self):
        self._awake_until = 0.0
        self.status.emit("wake:sleep")

    def _has_any(self, text_norm: str, phrases: Iterable[str]) -> bool:
        for p in phrases:
            if p in text_norm:
                return True
        return False

    def _strip_wake(self, text: str) -> str:
        """Remove the wake phrase prefix if present; keep the rest as the command."""
        t = text.strip()
        tn = _norm(t)
        for w in self.wake_phrases:
            wn = _norm(w)
            if tn.startswith(wn + " "):
                # drop the wake token(s)
                return t[len(w):].lstrip(" ,.-")
            if tn == wn:
                return ""  # user only said "archer" -> nothing to send
        return t

    def _passes_wake_gate(self, text: str) -> bool:
        """
        Returns True if this phrase should be forwarded to the app.
        Rules:
          - If gating disabled -> pass.
          - If phrase contains a sleep phrase -> put to sleep, do not pass.
          - If phrase contains a wake phrase -> wake and pass (stripped).
          - If awake window active -> pass.
          - If phrase is a short confirm/cancel -> pass (even if sleeping).
          - Otherwise -> block.
        """
        if not self.require_wake_word:
            return True

        tn = _norm(text)

        # sleep command
        if self._has_any(tn, (_norm(s) for s in self.sleep_phrases)):
            self._sleep()
            return False

        # confirmations always slip through
        if self._has_any(tn, (_norm(c) for c in self.confirm_passthrough)):
            return True

        # wake on explicit wake phrase
        if self._has_any(tn, (_norm(w) for w in self.wake_phrases)):
            self._wake()
            return True

        # within awake window?
        if self._awake():
            return True

        # otherwise ignore silently
        self.status.emit("wake:blocked")
        return False