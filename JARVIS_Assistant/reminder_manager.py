"""
reminder_manager.py – Time-based triggers using a single QTimer.

Performance: one timer fires every 60 seconds (not every second).
This is enough resolution for morning/evening greetings and 15-minute deadline warnings.
"""

import logging
from datetime import datetime, timedelta

from PySide6.QtCore import QObject, QTimer, Signal

logger = logging.getLogger(__name__)


class ReminderManager(QObject):
    morning_trigger           = Signal()     # fires at morning_time once per day
    evening_trigger           = Signal()     # fires at evening_time once per day
    deadline_approaching      = Signal(int)  # task_id – fires 15 min before deadline

    def __init__(self, config, task_manager, db, parent=None):
        super().__init__(parent)
        self._config  = config
        self._tasks   = task_manager
        self._db      = db

        self._last_morning_date: str | None = None
        self._last_evening_date: str | None = None

        self._timer = QTimer(self)
        self._timer.setInterval(60_000)  # 60 seconds
        self._timer.timeout.connect(self._tick)

    def start(self):
        self._timer.start()
        logger.info("ReminderManager started (60 s interval).")

    def stop(self):
        self._timer.stop()

    def _tick(self):
        if not self._config.notifications_enabled:
            return

        now = datetime.now()
        today = now.date().isoformat()
        hhmm  = now.strftime("%H:%M")

        # Morning greeting
        if (
            self._config.get_bool("morning_enabled")
            and hhmm == self._config.morning_time
            and self._last_morning_date != today
        ):
            self._last_morning_date = today
            logger.info("Morning trigger fired.")
            self.morning_trigger.emit()

        # Evening review
        if (
            self._config.get_bool("evening_enabled")
            and hhmm == self._config.evening_time
            and self._last_evening_date != today
        ):
            self._last_evening_date = today
            logger.info("Evening trigger fired.")
            self.evening_trigger.emit()

        # Deadline approaching (15 min window)
        self._check_deadlines(now)

    def _check_deadlines(self, now: datetime):
        try:
            tasks = self._tasks.get_pending_tasks()
        except Exception as exc:
            logger.error("ReminderManager deadline check error: %s", exc)
            return

        window_start = now + timedelta(minutes=14)
        window_end   = now + timedelta(minutes=16)

        for task in tasks:
            if not task["deadline"]:
                continue
            try:
                dl = datetime.fromisoformat(task["deadline"])
            except (ValueError, TypeError):
                continue

            if window_start <= dl <= window_end:
                task_id = task["id"]
                if not self._db.was_notified_recently(task_id, "deadline"):
                    self._db.log_notification(task_id, "deadline")
                    self.deadline_approaching.emit(task_id)
                    logger.info("Deadline notification for task id=%d", task_id)
