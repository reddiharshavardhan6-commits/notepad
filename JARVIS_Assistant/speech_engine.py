"""
speech_engine.py – Offline TTS via pyttsx3, running in a QThread.

Privacy: speaks only; never records audio.
Performance: runs in a worker thread so it never blocks the UI.
"""

import logging
import queue

from PySide6.QtCore import QThread, Signal, Slot

logger = logging.getLogger(__name__)

try:
    import pyttsx3
    _PYTTSX3_AVAILABLE = True
except ImportError:
    _PYTTSX3_AVAILABLE = False
    logger.warning("pyttsx3 not installed – TTS disabled.")


class SpeechWorker(QThread):
    """Runs pyttsx3 in a background thread; accepts text via a queue."""

    finished  = Signal()
    error_occurred = Signal(str)

    def __init__(self, rate: int = 175, volume: float = 0.9, parent=None):
        super().__init__(parent)
        self._rate   = rate
        self._volume = volume
        self._queue: queue.Queue[str | None] = queue.Queue()
        self._engine = None
        self._running = True

    def run(self):
        if not _PYTTSX3_AVAILABLE:
            return
        try:
            self._engine = pyttsx3.init()
            self._engine.setProperty("rate", self._rate)
            self._engine.setProperty("volume", self._volume)
            # Pick a decent Windows voice if available
            voices = self._engine.getProperty("voices")
            for v in voices:
                if "david" in v.name.lower() or "zira" in v.name.lower():
                    self._engine.setProperty("voice", v.id)
                    break
        except Exception as exc:
            self.error_occurred.emit(f"TTS init failed: {exc}")
            return

        while self._running:
            try:
                text = self._queue.get(timeout=0.5)
                if text is None:
                    break
                self._engine.say(text)
                self._engine.runAndWait()
            except queue.Empty:
                continue
            except Exception as exc:
                self.error_occurred.emit(f"TTS error: {exc}")

        self.finished.emit()

    @Slot(str)
    def speak(self, text: str) -> None:
        """Thread-safe: enqueue text for speaking. Silently dropped if TTS unavailable."""
        if _PYTTSX3_AVAILABLE:
            self._queue.put(text)
        else:
            logger.debug("TTS unavailable – would have said: %s", text)

    def stop(self):
        self._running = False
        self._queue.put(None)   # unblock the queue.get()
        self.wait(3000)


class SpeechEngine:
    """Public facade used by the application."""

    def __init__(self, config):
        self._config = config
        self._worker: SpeechWorker | None = None
        if config.voice_enabled:
            self.start()

    def start(self):
        if self._worker and self._worker.isRunning():
            return
        self._worker = SpeechWorker(
            rate=self._config.get_int("voice_rate"),
            volume=self._config.get_float("voice_volume"),
        )
        self._worker.error_occurred.connect(
            lambda msg: logger.error("SpeechWorker: %s", msg)
        )
        self._worker.start()

    def speak(self, text: str) -> None:
        if not self._config.voice_enabled:
            logger.debug("Voice disabled – skipping: %s", text)
            return
        if self._worker is None or not self._worker.isRunning():
            self.start()
        if self._worker:
            self._worker.speak(text)

    def stop(self):
        if self._worker:
            self._worker.stop()
            self._worker = None

    def reload_config(self):
        """Restart worker with updated settings."""
        self.stop()
        if self._config.voice_enabled:
            self.start()
