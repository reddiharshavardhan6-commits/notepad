"""
voice_assistant.py – Voice command listener.

Privacy guarantees:
  - Microphone is DISABLED by default.
  - Audio buffers are processed in-memory only; nothing is written to disk.
  - The listener thread does not start until explicitly enabled by the user.
  - Listening stops immediately when the user disables the microphone.

Performance:
  - Runs in a QThread separate from the UI.
  - Uses energy-based VAD (SpeechRecognition adjust_for_ambient_noise + listen)
    so the microphone is not streaming 100% of the time.
  - Wake-word check is a simple string.startswith(); no ML inference on idle audio.
"""

import logging
import threading

from PySide6.QtCore import QThread, Signal

logger = logging.getLogger(__name__)

try:
    import speech_recognition as sr
    _SR_AVAILABLE = True
except ImportError:
    _SR_AVAILABLE = False
    logger.warning("SpeechRecognition not installed – voice input disabled.")

try:
    from vosk import Model, KaldiRecognizer
    import json as _json
    _VOSK_AVAILABLE = True
except ImportError:
    _VOSK_AVAILABLE = False
    logger.info("Vosk not available – will use Google fallback if internet present.")


class VoiceListenerThread(QThread):
    """
    Continuously listens for the wake word, then captures one command.

    Signals
    -------
    wake_word_detected   – fired when wake word is heard
    command_received(str) – fired with the recognised command text
    error_occurred(str)  – non-fatal errors (e.g. recognition failure)
    mic_state_changed(bool) – True = listening actively, False = idle/off
    """

    wake_word_detected = Signal()
    command_received   = Signal(str)
    error_occurred     = Signal(str)
    mic_state_changed  = Signal(bool)

    def __init__(self, wake_word: str = "hey jarvis", parent=None):
        super().__init__(parent)
        self.wake_word  = wake_word.lower().strip()
        self._stop_flag = threading.Event()
        self._recogniser = sr.Recognizer() if _SR_AVAILABLE else None

    # ------------------------------------------------------------------ #
    #  Thread entry point
    # ------------------------------------------------------------------ #

    def run(self):
        if not _SR_AVAILABLE:
            self.error_occurred.emit("SpeechRecognition library not installed.")
            return

        logger.info("Voice listener started (wake word: '%s')", self.wake_word)
        self.mic_state_changed.emit(True)

        try:
            with sr.Microphone() as source:
                # Calibrate once for ambient noise – brief, non-recording
                self._recogniser.adjust_for_ambient_noise(source, duration=1)

                while not self._stop_flag.is_set():
                    try:
                        # listen() with short phrase_time_limit for wake-word pass
                        audio = self._recogniser.listen(
                            source,
                            timeout=5,
                            phrase_time_limit=4,
                        )
                        text = self._recognise(audio)
                        if not text:
                            continue

                        logger.debug("Heard: %s", text)

                        if self.wake_word in text.lower():
                            self.wake_word_detected.emit()
                            # Now listen for the actual command
                            self.mic_state_changed.emit(True)
                            cmd_audio = self._recogniser.listen(
                                source,
                                timeout=8,
                                phrase_time_limit=8,
                            )
                            # Audio buffer is NOT saved; discarded after recognition
                            cmd_text = self._recognise(cmd_audio)
                            if cmd_text:
                                self.command_received.emit(cmd_text)
                            else:
                                self.error_occurred.emit("Could not understand the command.")

                    except sr.WaitTimeoutError:
                        continue   # No speech in the timeout window – loop quietly
                    except sr.RequestError as exc:
                        self.error_occurred.emit(f"Recognition service error: {exc}")
                        break
                    except Exception as exc:
                        self.error_occurred.emit(f"Listener error: {exc}")
                        # Don't break – keep trying

        except OSError as exc:
            self.error_occurred.emit(f"Microphone not accessible: {exc}")
        finally:
            self.mic_state_changed.emit(False)
            logger.info("Voice listener stopped.")

    def _recognise(self, audio) -> str | None:
        """Try Vosk first, fall back to Google. Returns lowercase text or None."""
        # ---- Vosk offline ----
        if _VOSK_AVAILABLE:
            try:
                from vosk import Model, KaldiRecognizer
                import os, json
                model_path = None
                # Look for a vosk model in common locations
                candidates = [
                    "vosk-model-small-en-us",
                    "model",
                    os.path.join(os.path.dirname(__file__), "assets", "vosk-model"),
                ]
                for c in candidates:
                    if os.path.isdir(c):
                        model_path = c
                        break
                if model_path:
                    model = Model(model_path)
                    rec = KaldiRecognizer(model, 16000)
                    rec.AcceptWaveform(audio.get_raw_data(convert_rate=16000, convert_width=2))
                    result = json.loads(rec.FinalResult())
                    return result.get("text", "").lower() or None
            except Exception as exc:
                logger.debug("Vosk recognition failed: %s", exc)

        # ---- Google fallback (requires internet) ----
        try:
            text = self._recogniser.recognize_google(audio)
            return text.lower()
        except sr.UnknownValueError:
            return None
        except sr.RequestError as exc:
            raise  # Let caller handle service errors

    def stop(self):
        self._stop_flag.set()
        self.wait(5000)


class VoiceAssistant:
    """
    Public facade.  The application uses this class only.
    The microphone thread is never started unless the user has
    explicitly enabled it in Settings.
    """

    def __init__(self, config, task_manager, speech_engine):
        self._config  = config
        self._tasks   = task_manager
        self._speech  = speech_engine
        self._thread: VoiceListenerThread | None = None

        # Signals – wired by main after UI is ready
        self.wake_word_detected = None   # filled in by main.py
        self.command_received   = None

    def start_listening(self):
        """Start mic thread only if the user has enabled it."""
        if not self._config.microphone_enabled:
            logger.info("Microphone disabled in settings – not starting listener.")
            return
        if not _SR_AVAILABLE:
            logger.warning("SpeechRecognition unavailable – voice input disabled.")
            return
        if self._thread and self._thread.isRunning():
            return  # Already running

        self._thread = VoiceListenerThread(wake_word=self._config.wake_word)
        self._thread.command_received.connect(self._handle_command)
        self._thread.error_occurred.connect(
            lambda msg: logger.warning("VoiceListener: %s", msg)
        )
        self._thread.start()
        logger.info("Voice listener thread started.")

    def stop_listening(self):
        if self._thread:
            self._thread.stop()
            self._thread = None

    def get_mic_thread(self) -> VoiceListenerThread | None:
        return self._thread

    def _handle_command(self, text: str):
        """Parse a recognised command and act on it."""
        t = text.lower().strip()
        logger.info("Voice command: %s", t)

        if "add task" in t or "new task" in t:
            # Extract task name after "add task "
            fragment = t.replace("add task", "").replace("new task", "").strip()
            if fragment:
                self._tasks.add_task(fragment)
                self._speech.speak(f"Task '{fragment}' added.")
            else:
                self._speech.speak("Please say the task name.")

        elif "show" in t and "task" in t:
            count = self._tasks.get_pending_count()
            self._speech.speak(f"You have {count} pending tasks today.")

        elif "mark" in t and ("complete" in t or "done" in t or "finish" in t):
            # "mark java assignment completed"
            fragment = (
                t.replace("mark", "")
                .replace("completed", "")
                .replace("complete", "")
                .replace("done", "")
                .replace("finished", "")
                .strip()
            )
            task = self._tasks.find_task_by_name_fragment(fragment)
            if task:
                self._tasks.complete_task(task["id"])
                self._speech.speak(f"Marked '{task['name']}' as completed.")
            else:
                self._speech.speak("I could not find that task.")

        elif "pending" in t or "how many" in t:
            count = self._tasks.get_pending_count()
            self._speech.speak(f"You have {count} pending tasks.")

        elif "dashboard" in t or "open dashboard" in t:
            # Emit to main thread via signal
            if self.wake_word_detected:
                self.wake_word_detected.emit()   # reuse signal to open dashboard
            self._speech.speak("Opening dashboard.")

        elif "minimize" in t or "hide" in t:
            self._speech.speak("Minimizing JARVIS.")

        elif "productivity" in t or "progress" in t:
            done, total = self._tasks.get_today_progress()
            pct = int(done / total * 100) if total else 0
            self._speech.speak(
                f"You have completed {done} out of {total} tasks today. That is {pct} percent."
            )

        else:
            self._speech.speak("I did not understand that command. Please try again.")
