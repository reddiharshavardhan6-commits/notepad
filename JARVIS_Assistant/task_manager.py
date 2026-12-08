"""
task_manager.py – High-level task operations with Qt signals.

All heavy lifting (DB calls) is synchronous but fast (local SQLite).
Signals let the UI update reactively without polling.
"""

import logging
from datetime import date, datetime

from PySide6.QtCore import QObject, Signal

logger = logging.getLogger(__name__)


class TaskManager(QObject):
    # Signals emitted after each mutating operation
    task_added    = Signal(int)         # task_id
    task_updated  = Signal(int)         # task_id
    task_deleted  = Signal(int)         # task_id
    task_completed = Signal(int)        # task_id
    tasks_changed  = Signal()           # generic refresh signal
    error_occurred = Signal(str)

    def __init__(self, db, parent=None):
        super().__init__(parent)
        self._db = db

    # ------------------------------------------------------------------ #
    #  Read
    # ------------------------------------------------------------------ #

    def get_today_tasks(self) -> list:
        try:
            return self._db.get_today_tasks()
        except Exception as exc:
            self.error_occurred.emit(str(exc))
            return []

    def get_all_tasks(self) -> list:
        try:
            return self._db.get_all_tasks()
        except Exception as exc:
            self.error_occurred.emit(str(exc))
            return []

    def get_pending_tasks(self) -> list:
        try:
            return self._db.get_pending_tasks()
        except Exception as exc:
            self.error_occurred.emit(str(exc))
            return []

    def get_pending_count(self) -> int:
        tasks = self.get_today_tasks()
        return sum(1 for t in tasks if t["status"] != "completed")

    def get_today_progress(self) -> tuple[int, int]:
        """Return (completed, total) for today."""
        tasks = self.get_today_tasks()
        total = len(tasks)
        done = sum(1 for t in tasks if t["status"] == "completed")
        return done, total

    def get_weekly_stats(self) -> list[dict]:
        try:
            return self._db.get_weekly_stats()
        except Exception as exc:
            self.error_occurred.emit(str(exc))
            return []

    def get_task_by_id(self, task_id: int):
        try:
            return self._db.get_task_by_id(task_id)
        except Exception as exc:
            self.error_occurred.emit(str(exc))
            return None

    # ------------------------------------------------------------------ #
    #  Write
    # ------------------------------------------------------------------ #

    def add_task(self, name: str, description: str = "", deadline: str = None,
                 priority: int = 3, category: str = "general") -> int | None:
        if not name.strip():
            self.error_occurred.emit("Task name cannot be empty.")
            return None
        try:
            task_id = self._db.add_task(
                name.strip(), description.strip(), deadline, priority, category
            )
            self.task_added.emit(task_id)
            self.tasks_changed.emit()
            logger.info("Task added: id=%d name=%s", task_id, name)
            return task_id
        except Exception as exc:
            self.error_occurred.emit(str(exc))
            return None

    def update_task(self, task_id: int, **fields) -> bool:
        try:
            self._db.update_task(task_id, **fields)
            self.task_updated.emit(task_id)
            self.tasks_changed.emit()
            return True
        except Exception as exc:
            self.error_occurred.emit(str(exc))
            return False

    def delete_task(self, task_id: int) -> bool:
        try:
            self._db.delete_task(task_id)
            self.task_deleted.emit(task_id)
            self.tasks_changed.emit()
            logger.info("Task deleted: id=%d", task_id)
            return True
        except Exception as exc:
            self.error_occurred.emit(str(exc))
            return False

    def complete_task(self, task_id: int) -> bool:
        try:
            self._db.complete_task(task_id)
            self.task_completed.emit(task_id)
            self.tasks_changed.emit()
            logger.info("Task completed: id=%d", task_id)
            return True
        except Exception as exc:
            self.error_occurred.emit(str(exc))
            return False

    def set_in_progress(self, task_id: int) -> bool:
        return self.update_task(task_id, status="in_progress")

    def move_to_tomorrow(self, task_id: int) -> bool:
        try:
            self._db.move_task_to_tomorrow(task_id)
            self.tasks_changed.emit()
            logger.info("Task moved to tomorrow: id=%d", task_id)
            return True
        except Exception as exc:
            self.error_occurred.emit(str(exc))
            return False

    # ------------------------------------------------------------------ #
    #  Daily report
    # ------------------------------------------------------------------ #

    def generate_daily_report(self, report_date: str | None = None) -> dict:
        d = report_date or date.today().isoformat()
        tasks = self._db.get_tasks_for_date(d)
        total = len(tasks)
        completed = sum(1 for t in tasks if t["status"] == "completed")
        pending = total - completed
        pct = (completed / total * 100) if total > 0 else 0.0
        carried = 0  # updated after move_to_tomorrow calls

        try:
            self._db.save_daily_report(d, total, completed, pending, round(pct, 1), carried)
        except Exception as exc:
            self.error_occurred.emit(str(exc))

        return {
            "date": d,
            "total": total,
            "completed": completed,
            "pending": pending,
            "percentage": round(pct, 1),
            "carried_forward": carried,
        }

    def get_daily_reports(self, limit: int = 30) -> list:
        try:
            return self._db.get_daily_reports(limit)
        except Exception as exc:
            self.error_occurred.emit(str(exc))
            return []

    def save_carried_forward(self, report_date: str, carried: int) -> None:
        """Update the carried_forward count after the evening review."""
        try:
            self._db.execute(
                "UPDATE daily_reports SET carried_forward=? WHERE report_date=?",
                (carried, report_date),
            )
            self._db.commit()
        except Exception as exc:
            self.error_occurred.emit(str(exc))

    # ------------------------------------------------------------------ #
    #  Voice command helpers
    # ------------------------------------------------------------------ #

    def find_task_by_name_fragment(self, fragment: str):
        """Return the first task whose name contains `fragment` (case-insensitive)."""
        all_tasks = self.get_today_tasks()
        fragment = fragment.lower()
        for t in all_tasks:
            if fragment in t["name"].lower():
                return t
        return None
