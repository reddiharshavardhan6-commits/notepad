"""
settings.py – Settings widget embedded in the Dashboard settings tab.
"""

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QFormLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QScrollArea, QSlider, QSpinBox, QTimeEdit, QVBoxLayout,
    QWidget, QFrame,
)
from PySide6.QtCore import QTime

from ui.styles import (
    BORDER_GLOW, CYAN, SETTINGS_STYLE, TEXT_PRIMARY, TEXT_SECONDARY,
    WARNING_AMBER, SUCCESS_GREEN,
)


class _GroupBox(QWidget):
    """Section with a title and content."""

    def __init__(self, title: str, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 4, 0, 8)
        layout.setSpacing(6)
        t = QLabel(title.upper())
        t.setObjectName("settings_group_title")
        t.setStyleSheet(SETTINGS_STYLE)
        layout.addWidget(t)
        self._content_layout = QFormLayout()
        self._content_layout.setSpacing(8)
        self._content_layout.setContentsMargins(12, 0, 0, 0)
        layout.addLayout(self._content_layout)

    def add_row(self, label: str, widget):
        lbl = QLabel(label)
        lbl.setStyleSheet(f"color:{TEXT_SECONDARY};font-size:11px;")
        self._content_layout.addRow(lbl, widget)


def _line(parent=None) -> QFrame:
    sep = QFrame(parent)
    sep.setFrameShape(QFrame.Shape.HLine)
    sep.setStyleSheet("color: rgba(0,191,255,30);")
    return sep


class SettingsWidget(QWidget):
    settings_saved = Signal()

    def __init__(self, config, parent=None):
        super().__init__(parent)
        self._config = config
        self.setObjectName("SettingsWidget")
        self.setStyleSheet(SETTINGS_STYLE)
        self._build()

    def _build(self):
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("QScrollArea{background:transparent;border:none;}")
        inner = QWidget()
        inner.setStyleSheet("background:transparent;")
        layout = QVBoxLayout(inner)
        layout.setContentsMargins(24, 16, 24, 16)
        layout.setSpacing(4)

        h = QLabel("Settings")
        h.setStyleSheet(f"color:{CYAN};font-size:16px;font-weight:bold;letter-spacing:2px;")
        layout.addWidget(h)
        layout.addWidget(_line())

        # ── Identity ─────────────────────────────────────────────── #
        grp_id = _GroupBox("Identity")
        self._name_edit = QLineEdit(self._config.user_name)
        self._name_edit.setStyleSheet(
            f"background:rgba(0,20,40,180);color:{TEXT_PRIMARY};border:1px solid rgba(0,191,255,50);"
            f"border-radius:4px;padding:4px 8px;font-size:11px;"
        )
        grp_id.add_row("Your Name:", self._name_edit)

        self._asst_edit = QLineEdit(self._config.assistant_name)
        self._asst_edit.setStyleSheet(self._name_edit.styleSheet())
        grp_id.add_row("Assistant Name:", self._asst_edit)
        layout.addWidget(grp_id)
        layout.addWidget(_line())

        # ── Visual ───────────────────────────────────────────────── #
        grp_vis = _GroupBox("Visual")
        self._trans_slider = QSlider(Qt.Orientation.Horizontal)
        self._trans_slider.setRange(40, 95)
        self._trans_slider.setValue(self._config.transparency)
        self._trans_label = QLabel(f"{self._config.transparency}%")
        self._trans_label.setStyleSheet(f"color:{TEXT_SECONDARY};font-size:10px;")
        self._trans_slider.valueChanged.connect(lambda v: self._trans_label.setText(f"{v}%"))
        trans_row = QHBoxLayout()
        trans_row.addWidget(self._trans_slider)
        trans_row.addWidget(self._trans_label)
        trans_w = QWidget()
        trans_w.setLayout(trans_row)
        grp_vis.add_row("Transparency:", trans_w)

        self._anim_combo = QComboBox()
        self._anim_combo.addItems(["slow", "normal", "fast"])
        self._anim_combo.setCurrentText(self._config.get("animation_speed"))
        self._anim_combo.setStyleSheet(
            f"background:rgba(0,20,40,180);color:{TEXT_PRIMARY};border:1px solid rgba(0,191,255,50);"
            f"border-radius:4px;padding:3px 6px;font-size:11px;"
        )
        grp_vis.add_row("Animation Speed:", self._anim_combo)

        self._anim_enabled = QCheckBox("Enable animations")
        self._anim_enabled.setChecked(self._config.animations_enabled)
        grp_vis.add_row("", self._anim_enabled)

        # Auto-minimize
        self._auto_min_cb = QCheckBox("Auto-minimize panel when idle")
        self._auto_min_cb.setChecked(self._config.get_bool("auto_minimize_enabled"))
        grp_vis.add_row("", self._auto_min_cb)

        self._auto_min_spin = QSpinBox()
        self._auto_min_spin.setRange(5, 300)
        self._auto_min_spin.setValue(self._config.get_int("auto_minimize_seconds"))
        self._auto_min_spin.setSuffix(" s")
        self._auto_min_spin.setToolTip("Seconds of inactivity before the panel collapses (5–300). Set to 0 to disable.")
        self._auto_min_spin.setStyleSheet(
            f"background:rgba(0,20,40,180);color:#C8F0FF;border:1px solid rgba(0,191,255,50);"
            f"border-radius:4px;padding:3px 6px;font-size:11px;"
        )
        grp_vis.add_row("Idle timeout:", self._auto_min_spin)

        # Show delete button
        self._show_delete_btn_cb = QCheckBox("Show delete button on tasks")
        self._show_delete_btn_cb.setChecked(self._config.get_bool("show_delete_button"))
        grp_vis.add_row("", self._show_delete_btn_cb)

        layout.addWidget(grp_vis)
        layout.addWidget(_line())

        # ── Voice ────────────────────────────────────────────────── #
        grp_voice = _GroupBox("Voice")
        self._voice_cb  = QCheckBox("Enable voice output (TTS)")
        self._voice_cb.setChecked(self._config.voice_enabled)
        grp_voice.add_row("", self._voice_cb)

        self._mic_cb = QCheckBox("Enable microphone (voice commands)")
        self._mic_cb.setChecked(self._config.microphone_enabled)
        # Warn user
        mic_warn = QLabel("⚠ Microphone processes audio locally. No audio is saved to disk.")
        mic_warn.setStyleSheet(f"color:{WARNING_AMBER};font-size:9px;")
        mic_warn.setWordWrap(True)
        grp_voice.add_row("", self._mic_cb)
        grp_voice.add_row("", mic_warn)

        self._wake_edit = QLineEdit(self._config.wake_word)
        self._wake_edit.setStyleSheet(self._name_edit.styleSheet())
        grp_voice.add_row("Wake Word:", self._wake_edit)

        self._voice_rate = QSpinBox()
        self._voice_rate.setRange(100, 300)
        self._voice_rate.setValue(self._config.get_int("voice_rate"))
        self._voice_rate.setStyleSheet(
            f"background:rgba(0,20,40,180);color:{TEXT_PRIMARY};border:1px solid rgba(0,191,255,50);"
            f"border-radius:4px;padding:3px 6px;font-size:11px;"
        )
        grp_voice.add_row("Speech Rate (wpm):", self._voice_rate)
        layout.addWidget(grp_voice)
        layout.addWidget(_line())

        # ── Schedule ─────────────────────────────────────────────── #
        grp_sched = _GroupBox("Daily Schedule")
        self._morning_cb = QCheckBox("Enable morning greeting")
        self._morning_cb.setChecked(self._config.get_bool("morning_enabled"))
        grp_sched.add_row("", self._morning_cb)

        self._morning_time = QTimeEdit()
        self._morning_time.setDisplayFormat("HH:mm")
        self._morning_time.setStyleSheet(self._voice_rate.styleSheet())
        t = QTime.fromString(self._config.morning_time, "HH:mm")
        self._morning_time.setTime(t if t.isValid() else QTime(8, 0))
        grp_sched.add_row("Morning Time:", self._morning_time)

        self._evening_cb = QCheckBox("Enable evening review")
        self._evening_cb.setChecked(self._config.get_bool("evening_enabled"))
        grp_sched.add_row("", self._evening_cb)

        self._evening_time = QTimeEdit()
        self._evening_time.setDisplayFormat("HH:mm")
        self._evening_time.setStyleSheet(self._voice_rate.styleSheet())
        t = QTime.fromString(self._config.evening_time, "HH:mm")
        self._evening_time.setTime(t if t.isValid() else QTime(20, 0))
        grp_sched.add_row("Evening Time:", self._evening_time)
        layout.addWidget(grp_sched)
        layout.addWidget(_line())

        # ── Windows ──────────────────────────────────────────────── #
        grp_win = _GroupBox("Windows Integration")
        self._startup_cb = QCheckBox("Start with Windows")
        self._startup_cb.setChecked(self._config.is_startup_registered())
        startup_note = QLabel("Adds/removes a registry entry under HKCU\\...\\Run")
        startup_note.setStyleSheet(f"color:{TEXT_SECONDARY};font-size:9px;")
        grp_win.add_row("", self._startup_cb)
        grp_win.add_row("", startup_note)

        self._notif_cb = QCheckBox("Enable Windows notifications")
        self._notif_cb.setChecked(self._config.notifications_enabled)
        grp_win.add_row("", self._notif_cb)
        layout.addWidget(grp_win)

        layout.addStretch()

        # Save button
        save_btn = QPushButton("💾  Save Settings")
        save_btn.setObjectName("save_btn")
        save_btn.setStyleSheet(SETTINGS_STYLE)
        save_btn.clicked.connect(self._save)
        layout.addWidget(save_btn, alignment=Qt.AlignmentFlag.AlignLeft)

        self._status_lbl = QLabel()
        self._status_lbl.setStyleSheet(f"color:{SUCCESS_GREEN};font-size:10px;")
        layout.addWidget(self._status_lbl)

        scroll.setWidget(inner)
        outer.addWidget(scroll)

    def _save(self):
        cfg = self._config
        cfg.set("user_name",           self._name_edit.text().strip() or "User")
        cfg.set("assistant_name",      self._asst_edit.text().strip() or "JARVIS")
        cfg.set_int("transparency",    self._trans_slider.value())
        cfg.set("animation_speed",     self._anim_combo.currentText())
        cfg.set_bool("animations_enabled", self._anim_enabled.isChecked())
        cfg.set_bool("auto_minimize_enabled", self._auto_min_cb.isChecked())
        cfg.set_int("auto_minimize_seconds",  self._auto_min_spin.value())
        cfg.set_bool("show_delete_button", self._show_delete_btn_cb.isChecked())
        cfg.set_bool("voice_enabled",  self._voice_cb.isChecked())
        cfg.set_bool("microphone_enabled", self._mic_cb.isChecked())
        cfg.set("wake_word",           self._wake_edit.text().strip().lower() or "hey jarvis")
        cfg.set_int("voice_rate",      self._voice_rate.value())
        cfg.set_bool("morning_enabled", self._morning_cb.isChecked())
        cfg.set("morning_time",        self._morning_time.time().toString("HH:mm"))
        cfg.set_bool("evening_enabled", self._evening_cb.isChecked())
        cfg.set("evening_time",        self._evening_time.time().toString("HH:mm"))
        cfg.set_bool("notifications_enabled", self._notif_cb.isChecked())

        # Windows startup registry
        cfg.set_startup_with_windows(self._startup_cb.isChecked())

        self._status_lbl.setText("✓ Settings saved.")
        self.settings_saved.emit()

    def paintEvent(self, event):
        p = QPainter(self)
        p.fillRect(self.rect(), QColor(0, 0, 0, 0))
        p.end()
