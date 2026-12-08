"""
main.py – JARVIS Assistant entry point.

Responsibilities:
  1. Single-instance guard (PID lock file).
  2. Bootstrap QApplication with translucent palette.
  3. Wire all components together.
  4. System tray icon.
  5. Clean shutdown.
"""

import logging
import os
import signal
import sys
from pathlib import Path

# ── Single-instance guard ──────────────────────────────────────────────────── #
_BASE = Path(__file__).parent
_PID_FILE = _BASE / "data" / "jarvis.pid"
_DATA_DIR = _BASE / "data"
_DATA_DIR.mkdir(parents=True, exist_ok=True)


def _check_single_instance() -> bool:
    """Return True if we are the only instance; False if another is running."""
    if _PID_FILE.exists():
        try:
            existing_pid = int(_PID_FILE.read_text().strip())
            if existing_pid == os.getpid():
                # Same process (re-entrant call) – fine
                return True
            try:
                import psutil
                if psutil.pid_exists(existing_pid):
                    proc = psutil.Process(existing_pid)
                    cmdline = " ".join(proc.cmdline())
                    if "main.py" in cmdline or "jarvis" in cmdline.lower():
                        return False   # Genuine duplicate
            except Exception:
                pass  # psutil unavailable or access denied – ignore
        except Exception:
            pass  # Corrupt PID file – overwrite it
    _PID_FILE.write_text(str(os.getpid()))
    return True


def _remove_pid():
    try:
        _PID_FILE.unlink(missing_ok=True)
    except Exception:
        pass


# ── Imports ────────────────────────────────────────────────────────────────── #
from PySide6.QtCore import Qt, QTimer, Slot
from PySide6.QtGui import QColor, QIcon, QPainter, QPalette, QPixmap
from PySide6.QtWidgets import QApplication, QMenu, QSystemTrayIcon

from database import DatabaseManager
from config import ConfigManager
from task_manager import TaskManager
from speech_engine import SpeechEngine
from voice_assistant import VoiceAssistant
from reminder_manager import ReminderManager
from notification_manager import NotificationManager

from ui.floating_orb import FloatingOrb
from ui.task_panel import TaskPanel
from ui.dashboard import Dashboard

logger = logging.getLogger(__name__)


# ── Tray icon helper ──────────────────────────────────────────────────────── #

def _make_tray_icon() -> QIcon:
    """Generate a simple cyan circle as the tray icon (no external file needed)."""
    pm = QPixmap(32, 32)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    from PySide6.QtGui import QRadialGradient, QBrush
    grad = QRadialGradient(16, 16, 14)
    grad.setColorAt(0.0, QColor(0, 255, 255, 220))
    grad.setColorAt(0.6, QColor(0, 128, 255, 180))
    grad.setColorAt(1.0, QColor(0, 60, 120, 60))
    p.setBrush(QBrush(grad))
    p.setPen(Qt.PenStyle.NoPen)
    p.drawEllipse(2, 2, 28, 28)
    p.end()
    return QIcon(pm)


# ── Application class ─────────────────────────────────────────────────────── #

class JarvisApp(QApplication):
    def __init__(self, argv):
        super().__init__(argv)
        self.setApplicationName("JARVIS Assistant")
        self.setApplicationVersion("1.0.0")
        self.setQuitOnLastWindowClosed(False)   # keep alive in tray

        # Dark translucent palette so Qt doesn't paint white backgrounds
        palette = QPalette()
        palette.setColor(QPalette.ColorRole.Window,     QColor(0, 0, 0, 0))
        palette.setColor(QPalette.ColorRole.WindowText, QColor(200, 240, 255))
        palette.setColor(QPalette.ColorRole.Base,       QColor(8, 8, 28, 200))
        palette.setColor(QPalette.ColorRole.Text,       QColor(200, 240, 255))
        palette.setColor(QPalette.ColorRole.Button,     QColor(0, 30, 60, 180))
        palette.setColor(QPalette.ColorRole.ButtonText, QColor(0, 191, 255))
        palette.setColor(QPalette.ColorRole.Highlight,  QColor(0, 128, 255, 160))
        self.setPalette(palette)

        # ── Core services ─────────────────────────────────────────── #
        self.db      = DatabaseManager()
        self.config  = ConfigManager(self.db)
        self.tasks   = TaskManager(self.db)
        self.speech  = SpeechEngine(self.config)
        self.voice   = VoiceAssistant(self.config, self.tasks, self.speech)
        self.reminders  = ReminderManager(self.config, self.tasks, self.db)
        self.notif_mgr  = NotificationManager(self.config, self.db)

        # ── UI ────────────────────────────────────────────────────── #
        self.orb       = FloatingOrb(self.config)
        self.panel     = TaskPanel(self.config, self.tasks, self.speech)
        self.dashboard = Dashboard(self.config, self.tasks, self.speech)

        # ── System tray ───────────────────────────────────────────── #
        self.tray = QSystemTrayIcon(_make_tray_icon(), self)
        self.notif_mgr.set_tray(self.tray)
        self._build_tray_menu()
        self.tray.show()

        # ── Wire signals ──────────────────────────────────────────── #
        self._wire()

        # ── Start services ────────────────────────────────────────── #
        self.reminders.start()
        if self.config.microphone_enabled:
            self.voice.start_listening()
            self._connect_mic_signals()

        # ── Show orb ──────────────────────────────────────────────── #
        self.orb.show()

        # ── First-launch greeting ─────────────────────────────────── #
        if self.config.get_bool("first_launch"):
            self.config.set_bool("first_launch", False)
            QTimer.singleShot(1500, self._first_launch_greeting)

        logger.info("JARVIS started.")

    # ------------------------------------------------------------------ #
    #  Tray menu
    # ------------------------------------------------------------------ #

    def _build_tray_menu(self):
        menu = QMenu()
        menu.setStyleSheet(
            "QMenu{background:#08081C;border:1px solid #00BFFF;color:#C8F0FF;"
            "font-size:11px;padding:4px;}"
            "QMenu::item{padding:6px 20px;}"
            "QMenu::item:selected{background:rgba(0,191,255,40);}"
        )
        menu.addAction("Show / Hide Orb",      self._toggle_orb)
        menu.addAction("Open Dashboard",       self._show_dashboard)
        menu.addAction("Open Task Panel",      self._open_panel)
        menu.addSeparator()
        menu.addAction("Settings",             self._show_settings)
        menu.addSeparator()
        menu.addAction("Exit JARVIS",          self._quit)
        self.tray.setContextMenu(menu)
        self.tray.activated.connect(self._on_tray_activated)

    # ------------------------------------------------------------------ #
    #  Signal wiring
    # ------------------------------------------------------------------ #

    def _wire(self):
        # Orb interactions
        self.orb.clicked.connect(self._on_orb_clicked)
        self.orb.double_clicked.connect(self._show_dashboard)

        # Panel actions
        self.panel.open_dashboard.connect(self._show_dashboard)
        self.panel.panel_closed.connect(lambda: None)

        # Task manager errors → tray notification
        self.tasks.error_occurred.connect(
            lambda msg: self.notif_mgr.notify("JARVIS Error", msg, notif_type="error")
        )

        # Reminders
        self.reminders.morning_trigger.connect(self._on_morning)
        self.reminders.evening_trigger.connect(self._on_evening)
        self.reminders.deadline_approaching.connect(self._on_deadline)

        # Settings saved → reload live config in panel
        self.dashboard.settings_changed.connect(self.panel.reload_timeout)

    def _connect_mic_signals(self):
        """Connect mic thread signals after the thread has been started."""
        thread = self.voice.get_mic_thread()
        if thread:
            thread.mic_state_changed.connect(self.orb.set_mic_status)
            thread.mic_state_changed.connect(self.dashboard.set_mic_status)
            # Block panel auto-minimize while voice is active
            thread.mic_state_changed.connect(self.panel.set_voice_active)
            thread.error_occurred.connect(
                lambda msg: logger.warning("Mic: %s", msg)
            )

    # ------------------------------------------------------------------ #
    #  Orb interactions
    # ------------------------------------------------------------------ #

    @Slot()
    def _on_orb_clicked(self):
        if self.panel.isVisible():
            self.panel.hide_panel()
        else:
            self.panel.show_panel(self.orb.geometry())

    # ------------------------------------------------------------------ #
    #  Tray actions
    # ------------------------------------------------------------------ #

    def _toggle_orb(self):
        if self.orb.isVisible():
            self.orb.hide()
        else:
            self.orb.show()

    def _open_panel(self):
        self.panel.show_panel(self.orb.geometry())

    def _show_dashboard(self):
        if self.dashboard.isVisible():
            self.dashboard.raise_()
            self.dashboard.activateWindow()
        else:
            self.dashboard.show()
            self.dashboard.raise_()

    def _show_settings(self):
        self._show_dashboard()
        self.dashboard._switch_tab(5)

    def _on_tray_activated(self, reason):
        if reason == QSystemTrayIcon.ActivationReason.Trigger:
            self._on_orb_clicked()

    # ------------------------------------------------------------------ #
    #  Reminder callbacks
    # ------------------------------------------------------------------ #

    @Slot()
    def _on_morning(self):
        self.speech.speak(
            f"Good morning, {self.config.user_name}! "
            "What are your plans for today?"
        )
        self.panel.show_panel(self.orb.geometry())
        self.notif_mgr.notify(
            "Good Morning!",
            f"Time to plan your day, {self.config.user_name}.",
            notif_type="morning",
            throttle_minutes=720,
        )

    @Slot()
    def _on_evening(self):
        self.speech.speak(
            f"Good evening, {self.config.user_name}! "
            "Let's review today's tasks."
        )
        self.panel.show_panel(self.orb.geometry())
        QTimer.singleShot(500, self.panel.start_evening_review)
        self.notif_mgr.notify(
            "Evening Review",
            "Time to check on today's tasks.",
            notif_type="evening",
            throttle_minutes=720,
        )

    @Slot(int)
    def _on_deadline(self, task_id: int):
        task = self.tasks.get_task_by_id(task_id)
        if task:
            self.notif_mgr.notify(
                "Deadline in 15 minutes",
                f"Task: {task['name']}",
                task_id=task_id,
                notif_type="deadline",
                throttle_minutes=60,
            )
            self.speech.speak(f"Heads up: {task['name']} is due in 15 minutes.")

    # ------------------------------------------------------------------ #
    #  First launch
    # ------------------------------------------------------------------ #

    def _first_launch_greeting(self):
        self.speech.speak(
            f"Welcome. I am {self.config.assistant_name}. "
            "Click on the orb to open your task panel."
        )

    # ------------------------------------------------------------------ #
    #  Clean shutdown
    # ------------------------------------------------------------------ #

    def _quit(self):
        logger.info("JARVIS shutting down.")
        self.reminders.stop()
        self.voice.stop_listening()
        self.speech.stop()
        self.orb.save_position()
        self.db.close()
        _remove_pid()
        self.quit()


# ── Entry point ───────────────────────────────────────────────────────────── #

def main():
    # Ensure data dir exists for PID file
    _DATA_DIR.mkdir(parents=True, exist_ok=True)

    # Try psutil for single-instance; skip guard if not available
    try:
        import psutil
        if not _check_single_instance():
            print("JARVIS is already running.")
            sys.exit(0)
    except ImportError:
        # psutil not installed – write PID file without process check
        _PID_FILE.write_text(str(os.getpid()))

    # Catch SIGINT / SIGTERM for clean exit from terminal
    signal.signal(signal.SIGINT,  signal.SIG_DFL)

    app = JarvisApp(sys.argv)

    # Ensure PID file is cleaned up on exit
    app.aboutToQuit.connect(_remove_pid)

    exit_code = app.exec()
    _remove_pid()
    sys.exit(exit_code)


if __name__ == "__main__":
    main()
