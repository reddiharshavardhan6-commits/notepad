"""
config.py – Application-wide settings with typed getters/setters.

All values are stored in SQLite (user_settings table).
Default values live here; a corrupt/missing value always falls back to the default.
Windows startup integration (registry) is handled here too.
"""

import logging
import os
import sys
import winreg
from pathlib import Path

logger = logging.getLogger(__name__)

STARTUP_REG_PATH = r"Software\Microsoft\Windows\CurrentVersion\Run"
STARTUP_KEY_NAME = "JarvisAssistant"

DEFAULTS: dict[str, str] = {
    # Identity
    "assistant_name": "JARVIS",
    "user_name": "User",
    # Orb
    "orb_x": "-1",           # -1 = auto-position (right edge)
    "orb_y": "-1",
    "orb_size": "120",
    "transparency": "85",    # percentage (40–95)
    # Animations
    "animation_speed": "normal",   # slow | normal | fast
    "animations_enabled": "true",
    # Voice
    "voice_enabled": "false",      # TTS on/off
    "microphone_enabled": "false", # mic off by default (privacy)
    "wake_word": "hey jarvis",
    "voice_rate": "175",
    "voice_volume": "0.9",
    # Schedule
    "morning_time": "08:00",
    "evening_time": "20:00",
    "morning_enabled": "true",
    "evening_enabled": "true",
    # Windows
    "start_with_windows": "false",
    "notifications_enabled": "true",
    "minimize_to_tray": "true",
    # Auto-minimize (inactivity timeout)
    "auto_minimize_enabled": "true",
    "auto_minimize_seconds": "20",    # 0 = disabled
    # Task panel
    "show_delete_button": "true",     # Show delete button on task rows
    # Misc
    "first_launch": "true",
    "theme": "jarvis_dark",
}


class ConfigManager:
    """Typed accessor for user settings stored in the database."""

    def __init__(self, db):
        self._db = db
        self._cache: dict[str, str] = {}
        self._load_cache()

    def _load_cache(self):
        """Pre-load all settings into memory to avoid per-access DB queries."""
        rows = self._db._conn.execute("SELECT key, value FROM user_settings").fetchall()
        self._cache = {r["key"]: r["value"] for r in rows}

    # ------------------------------------------------------------------ #
    #  Generic get / set
    # ------------------------------------------------------------------ #

    def get(self, key: str) -> str:
        if key in self._cache:
            return self._cache[key]
        default = DEFAULTS.get(key, "")
        # Persist missing key so future reads are fast
        self._db.set_setting(key, default)
        self._cache[key] = default
        return default

    def set(self, key: str, value: str) -> None:
        self._cache[key] = str(value)
        self._db.set_setting(key, str(value))

    # ------------------------------------------------------------------ #
    #  Typed helpers
    # ------------------------------------------------------------------ #

    def get_bool(self, key: str) -> bool:
        return self.get(key).lower() in ("true", "1", "yes")

    def set_bool(self, key: str, value: bool) -> None:
        self.set(key, "true" if value else "false")

    def get_int(self, key: str) -> int:
        try:
            return int(self.get(key))
        except (ValueError, TypeError):
            default = DEFAULTS.get(key, "0")
            logger.warning("Invalid int for setting '%s', using default %s", key, default)
            return int(default)

    def set_int(self, key: str, value: int) -> None:
        self.set(key, str(value))

    def get_float(self, key: str) -> float:
        try:
            return float(self.get(key))
        except (ValueError, TypeError):
            default = DEFAULTS.get(key, "0.0")
            logger.warning("Invalid float for setting '%s', using default %s", key, default)
            return float(default)

    # ------------------------------------------------------------------ #
    #  Convenience properties
    # ------------------------------------------------------------------ #

    @property
    def assistant_name(self) -> str:
        return self.get("assistant_name")

    @property
    def user_name(self) -> str:
        return self.get("user_name")

    @property
    def transparency(self) -> int:
        v = self.get_int("transparency")
        return max(40, min(95, v))

    @property
    def animation_speed_ms(self) -> int:
        mapping = {"slow": 500, "normal": 300, "fast": 150}
        return mapping.get(self.get("animation_speed"), 300)

    @property
    def pulse_duration_ms(self) -> int:
        mapping = {"slow": 1200, "normal": 800, "fast": 500}
        return mapping.get(self.get("animation_speed"), 800)

    @property
    def animations_enabled(self) -> bool:
        return self.get_bool("animations_enabled")

    @property
    def voice_enabled(self) -> bool:
        return self.get_bool("voice_enabled")

    @property
    def microphone_enabled(self) -> bool:
        return self.get_bool("microphone_enabled")

    @property
    def wake_word(self) -> str:
        return self.get("wake_word").lower().strip()

    @property
    def morning_time(self) -> str:
        return self.get("morning_time")

    @property
    def evening_time(self) -> str:
        return self.get("evening_time")

    @property
    def notifications_enabled(self) -> bool:
        return self.get_bool("notifications_enabled")

    @property
    def start_with_windows(self) -> bool:
        return self.get_bool("start_with_windows")

    # ------------------------------------------------------------------ #
    #  Windows startup registry
    # ------------------------------------------------------------------ #

    def set_startup_with_windows(self, enable: bool) -> bool:
        """Add or remove the registry startup entry. Returns True on success."""
        try:
            key = winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                STARTUP_REG_PATH,
                0,
                winreg.KEY_SET_VALUE,
            )
            if enable:
                # pythonw.exe hides the console window
                exe = Path(sys.executable)
                pythonw = exe.parent / "pythonw.exe"
                if not pythonw.exists():
                    pythonw = exe  # fall back to python.exe
                script = Path(__file__).parent / "main.py"
                cmd = f'"{pythonw}" "{script}"'
                winreg.SetValueEx(key, STARTUP_KEY_NAME, 0, winreg.REG_SZ, cmd)
                logger.info("Startup registry entry set: %s", cmd)
            else:
                try:
                    winreg.DeleteValue(key, STARTUP_KEY_NAME)
                    logger.info("Startup registry entry removed.")
                except FileNotFoundError:
                    pass  # Already absent
            winreg.CloseKey(key)
            self.set_bool("start_with_windows", enable)
            return True
        except Exception as exc:
            logger.error("Failed to modify startup registry: %s", exc)
            return False

    def is_startup_registered(self) -> bool:
        """Check whether the registry entry actually exists."""
        try:
            key = winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                STARTUP_REG_PATH,
                0,
                winreg.KEY_READ,
            )
            winreg.QueryValueEx(key, STARTUP_KEY_NAME)
            winreg.CloseKey(key)
            return True
        except FileNotFoundError:
            return False
        except Exception:
            return False
