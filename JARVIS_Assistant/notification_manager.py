"""
notification_manager.py – Windows notifications with throttling.

Uses winotify for native Windows toasts.
Falls back to QSystemTrayIcon.showMessage() when winotify is unavailable.
Notifications can be fully disabled in Settings (notifications_enabled=false).
"""

import logging

logger = logging.getLogger(__name__)

try:
    from winotify import Notification, audio as winotify_audio
    _WINOTIFY_AVAILABLE = True
except ImportError:
    _WINOTIFY_AVAILABLE = False
    logger.info("winotify not available – using tray notification fallback.")


class NotificationManager:
    """Send a Windows notification. Silently does nothing when disabled."""

    APP_ID = "JARVIS Assistant"

    def __init__(self, config, db, tray_icon=None):
        self._config    = config
        self._db        = db
        self._tray      = tray_icon   # QSystemTrayIcon, set after UI init

    def set_tray(self, tray_icon):
        self._tray = tray_icon

    def notify(
        self,
        title: str,
        message: str,
        task_id: int | None = None,
        notif_type: str = "general",
        throttle_minutes: int = 60,
    ) -> None:
        """
        Show a notification unless:
         - notifications are disabled in settings, OR
         - this task/type combo was notified within throttle_minutes.
        """
        if not self._config.notifications_enabled:
            return

        if task_id is not None:
            if self._db.was_notified_recently(task_id, notif_type, throttle_minutes):
                logger.debug("Notification throttled: task_id=%s type=%s", task_id, notif_type)
                return
            self._db.log_notification(task_id, notif_type)

        logger.info("Notification: [%s] %s", title, message)
        self._send(title, message)

    def _send(self, title: str, message: str):
        if _WINOTIFY_AVAILABLE:
            try:
                toast = Notification(
                    app_id=self.APP_ID,
                    title=title,
                    msg=message,
                    duration="short",
                )
                toast.set_audio(winotify_audio.Default, loop=False)
                toast.show()
                return
            except Exception as exc:
                logger.warning("winotify failed: %s – falling back to tray.", exc)

        # Tray fallback
        if self._tray is not None:
            try:
                from PySide6.QtWidgets import QSystemTrayIcon
                self._tray.showMessage(
                    title,
                    message,
                    QSystemTrayIcon.MessageIcon.Information,
                    4000,
                )
            except Exception as exc:
                logger.error("Tray notification failed: %s", exc)
