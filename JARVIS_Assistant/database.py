"""
database.py – SQLite persistence layer for JARVIS.

Design decisions (privacy & safety):
  - WAL journal mode: writers don't block readers; crash-safe.
  - Explicit transactions on every write.
  - Integrity check on open; auto-restore from backup.
  - Daily backup copy written before first backup of the day.
  - No external network calls whatsoever.
"""

import sqlite3
import shutil
import logging
import os
from datetime import date, datetime
from pathlib import Path

logger = logging.getLogger(__name__)

BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "data"
DB_PATH = DATA_DIR / "tasks.db"
BACKUP_PATH = DATA_DIR / "tasks_backup.db"
LOG_PATH = DATA_DIR / "jarvis.log"

# Ensure data directory exists
DATA_DIR.mkdir(parents=True, exist_ok=True)

# Configure file logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[
        logging.FileHandler(LOG_PATH, encoding="utf-8"),
        logging.StreamHandler(),
    ],
)

SCHEMA = """
PRAGMA journal_mode=WAL;
PRAGMA foreign_keys=ON;

CREATE TABLE IF NOT EXISTS tasks (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    name            TEXT    NOT NULL,
    description     TEXT    DEFAULT '',
    date_created    TEXT    NOT NULL,
    deadline        TEXT    DEFAULT NULL,
    priority        INTEGER DEFAULT 3,
    status          TEXT    DEFAULT 'pending',
    category        TEXT    DEFAULT 'general',
    date_completed  TEXT    DEFAULT NULL
);

CREATE TABLE IF NOT EXISTS daily_reports (
    id                   INTEGER PRIMARY KEY AUTOINCREMENT,
    report_date          TEXT    UNIQUE NOT NULL,
    total_tasks          INTEGER DEFAULT 0,
    completed_tasks      INTEGER DEFAULT 0,
    pending_tasks        INTEGER DEFAULT 0,
    completion_percentage REAL   DEFAULT 0.0,
    carried_forward      INTEGER DEFAULT 0
);

CREATE TABLE IF NOT EXISTS user_settings (
    key   TEXT PRIMARY KEY,
    value TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS notification_log (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    task_id   INTEGER,
    notif_type TEXT,
    fired_at  TEXT
);
"""


class DatabaseManager:
    """Thread-safe (single-connection) SQLite manager."""

    def __init__(self, db_path: Path = DB_PATH):
        self.db_path = db_path
        self._conn: sqlite3.Connection | None = None
        self._open()

    # ------------------------------------------------------------------ #
    #  Connection lifecycle
    # ------------------------------------------------------------------ #

    def _open(self):
        """Open or create the database, run integrity check, restore if needed."""
        if not self.db_path.exists():
            logger.info("Database not found – creating fresh schema.")
            self._connect_and_init()
            return

        # Integrity check before trusting existing file
        try:
            conn = sqlite3.connect(self.db_path)
            result = conn.execute("PRAGMA integrity_check").fetchone()
            conn.close()
            if result[0] != "ok":
                raise sqlite3.DatabaseError(f"integrity_check: {result[0]}")
        except Exception as exc:
            logger.error("Database corrupt (%s) – attempting restore from backup.", exc)
            self._restore_from_backup()

        self._connect_and_init()
        self._maybe_backup()

    def _connect_and_init(self):
        self._conn = sqlite3.connect(self.db_path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._conn.executescript(SCHEMA)
        self._conn.commit()
        logger.info("Database ready: %s", self.db_path)

    def _restore_from_backup(self):
        if BACKUP_PATH.exists():
            shutil.copy2(BACKUP_PATH, self.db_path)
            logger.info("Restored database from backup.")
        else:
            logger.warning("No backup available – starting with empty database.")
            if self.db_path.exists():
                self.db_path.rename(self.db_path.with_suffix(".corrupt"))

    def _maybe_backup(self):
        """Create a backup once per day."""
        try:
            if not BACKUP_PATH.exists():
                shutil.copy2(self.db_path, BACKUP_PATH)
                logger.info("Initial backup created.")
                return
            backup_mtime = date.fromtimestamp(BACKUP_PATH.stat().st_mtime)
            if backup_mtime < date.today():
                shutil.copy2(self.db_path, BACKUP_PATH)
                logger.info("Daily backup updated.")
        except Exception as exc:
            logger.warning("Backup failed: %s", exc)

    def close(self):
        if self._conn:
            self._conn.close()
            self._conn = None

    # ------------------------------------------------------------------ #
    #  Generic helpers
    # ------------------------------------------------------------------ #

    def execute(self, sql: str, params: tuple = ()) -> sqlite3.Cursor:
        try:
            return self._conn.execute(sql, params)
        except Exception as exc:
            logger.error("DB execute error: %s | SQL: %s", exc, sql)
            raise

    def execute_many(self, sql: str, params_list: list) -> None:
        try:
            with self._conn:
                self._conn.executemany(sql, params_list)
        except Exception as exc:
            logger.error("DB executemany error: %s", exc)
            raise

    def commit(self):
        self._conn.commit()

    # ------------------------------------------------------------------ #
    #  Tasks
    # ------------------------------------------------------------------ #

    def add_task(self, name: str, description: str = "", deadline: str = None,
                 priority: int = 3, category: str = "general") -> int:
        now = datetime.now().isoformat(timespec="seconds")
        with self._conn:
            cur = self._conn.execute(
                "INSERT INTO tasks (name, description, date_created, deadline, priority, category) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (name, description, now, deadline, priority, category),
            )
        return cur.lastrowid

    def update_task(self, task_id: int, **fields) -> None:
        allowed = {"name", "description", "deadline", "priority", "status", "category", "date_completed"}
        updates = {k: v for k, v in fields.items() if k in allowed}
        if not updates:
            return
        set_clause = ", ".join(f"{k}=?" for k in updates)
        values = list(updates.values()) + [task_id]
        with self._conn:
            self._conn.execute(f"UPDATE tasks SET {set_clause} WHERE id=?", values)

    def delete_task(self, task_id: int) -> None:
        with self._conn:
            self._conn.execute("DELETE FROM tasks WHERE id=?", (task_id,))

    def complete_task(self, task_id: int) -> None:
        now = datetime.now().isoformat(timespec="seconds")
        with self._conn:
            self._conn.execute(
                "UPDATE tasks SET status='completed', date_completed=? WHERE id=?",
                (now, task_id),
            )

    def get_tasks_for_date(self, day: str) -> list[sqlite3.Row]:
        """Return tasks created on `day` (YYYY-MM-DD) or with deadline on `day`."""
        return self._conn.execute(
            "SELECT * FROM tasks WHERE date(date_created)=? OR date(deadline)=? ORDER BY priority DESC",
            (day, day),
        ).fetchall()

    def get_today_tasks(self) -> list[sqlite3.Row]:
        return self.get_tasks_for_date(date.today().isoformat())

    def get_pending_tasks(self) -> list[sqlite3.Row]:
        return self._conn.execute(
            "SELECT * FROM tasks WHERE status != 'completed' ORDER BY priority DESC"
        ).fetchall()

    def get_all_tasks(self) -> list[sqlite3.Row]:
        return self._conn.execute(
            "SELECT * FROM tasks ORDER BY date_created DESC"
        ).fetchall()

    def get_task_by_id(self, task_id: int) -> sqlite3.Row | None:
        return self._conn.execute(
            "SELECT * FROM tasks WHERE id=?", (task_id,)
        ).fetchone()

    def get_weekly_stats(self) -> list[dict]:
        """Return completion counts for the last 7 days."""
        rows = self._conn.execute("""
            SELECT date(date_created) as day,
                   COUNT(*) as total,
                   SUM(CASE WHEN status='completed' THEN 1 ELSE 0 END) as done
            FROM tasks
            WHERE date(date_created) >= date('now','-6 days')
            GROUP BY day
            ORDER BY day
        """).fetchall()
        return [dict(r) for r in rows]

    def move_task_to_tomorrow(self, task_id: int) -> None:
        tomorrow = datetime.now().replace(hour=23, minute=59, second=0).isoformat(timespec="seconds")
        # Update date_created to tomorrow so it shows up in tomorrow's list
        from datetime import timedelta
        new_date = (date.today() + timedelta(days=1)).isoformat()
        with self._conn:
            self._conn.execute(
                "UPDATE tasks SET date_created=?, status='pending' WHERE id=?",
                (new_date + "T00:00:00", task_id),
            )

    # ------------------------------------------------------------------ #
    #  Daily reports
    # ------------------------------------------------------------------ #

    def save_daily_report(self, report_date: str, total: int, completed: int,
                          pending: int, pct: float, carried: int) -> None:
        with self._conn:
            self._conn.execute(
                """INSERT INTO daily_reports
                   (report_date, total_tasks, completed_tasks, pending_tasks,
                    completion_percentage, carried_forward)
                   VALUES (?,?,?,?,?,?)
                   ON CONFLICT(report_date) DO UPDATE SET
                       total_tasks=excluded.total_tasks,
                       completed_tasks=excluded.completed_tasks,
                       pending_tasks=excluded.pending_tasks,
                       completion_percentage=excluded.completion_percentage,
                       carried_forward=excluded.carried_forward""",
                (report_date, total, completed, pending, pct, carried),
            )

    def get_daily_reports(self, limit: int = 30) -> list[sqlite3.Row]:
        return self._conn.execute(
            "SELECT * FROM daily_reports ORDER BY report_date DESC LIMIT ?", (limit,)
        ).fetchall()

    # ------------------------------------------------------------------ #
    #  Settings
    # ------------------------------------------------------------------ #

    def get_setting(self, key: str) -> str | None:
        row = self._conn.execute(
            "SELECT value FROM user_settings WHERE key=?", (key,)
        ).fetchone()
        return row["value"] if row else None

    def set_setting(self, key: str, value: str) -> None:
        with self._conn:
            self._conn.execute(
                "INSERT INTO user_settings (key, value) VALUES (?,?) "
                "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                (key, str(value)),
            )

    # ------------------------------------------------------------------ #
    #  Notification log (throttle duplicate notifications)
    # ------------------------------------------------------------------ #

    def log_notification(self, task_id: int | None, notif_type: str) -> None:
        with self._conn:
            self._conn.execute(
                "INSERT INTO notification_log (task_id, notif_type, fired_at) VALUES (?,?,?)",
                (task_id, notif_type, datetime.now().isoformat(timespec="seconds")),
            )

    def was_notified_recently(self, task_id: int, notif_type: str, within_minutes: int = 60) -> bool:
        row = self._conn.execute(
            """SELECT 1 FROM notification_log
               WHERE task_id=? AND notif_type=?
               AND fired_at >= datetime('now', ? || ' minutes')
               LIMIT 1""",
            (task_id, notif_type, f"-{within_minutes}"),
        ).fetchone()
        return row is not None
