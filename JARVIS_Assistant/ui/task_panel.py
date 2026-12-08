"""
task_panel.py  –  JARVIS holographic slide-out task panel.

Opens next to the micro-dot when clicked.
Closes automatically after 20 s of inactivity (configurable).

Auto-minimize rules
-------------------
  Timer resets on: any mouse press, mouse move, key press, scroll wheel.
  Timer is BLOCKED (stopped + re-armed after) while:
    - An AddTask / EditTask dialog is open.
    - A delete-confirmation dialog is open.
    - The evening-review dialog sequence is running.
    - A voice interaction is active (set_voice_active(True) called).
  Timeout=0 or auto_minimize_enabled=false → feature disabled entirely.
"""

import math
from datetime import datetime

from PySide6.QtCore import (
    QDateTime, QRect, QTimer, Qt, Signal, Slot,
)
from PySide6.QtGui import (
    QColor, QFont, QLinearGradient, QPainter, QPainterPath, QPen,
)
from PySide6.QtWidgets import (
    QApplication, QCheckBox, QComboBox, QDateTimeEdit, QDialog,
    QDialogButtonBox, QFormLayout, QFrame, QHBoxLayout, QLabel,
    QLineEdit, QMessageBox, QPushButton, QScrollArea, QSpinBox,
    QTextEdit, QVBoxLayout, QWidget,
)

from ui.animations import create_slide_animation
from ui.styles import (
    BORDER_GLOW, CYAN, DANGER_RED, DARK_BG, DIALOG_STYLE, ELECTRIC_BLUE,
    PANEL_STYLE, PRIORITY_COLORS, SUCCESS_GREEN, TASK_ROW_STYLE,
    TEXT_DIM, TEXT_PRIMARY, TEXT_SECONDARY, WARNING_AMBER,
)

PANEL_WIDTH = 360
MIN_HEIGHT  = 420


# ══════════════════════════════════════════════════════════════════════ #
#  Sub-widgets
# ══════════════════════════════════════════════════════════════════════ #

class ProgressRing(QWidget):
    """Circular arc-based progress indicator."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(90, 90)
        self._pct = 0.0

    def set_pct(self, pct: float):
        self._pct = max(0.0, min(100.0, pct))
        self.update()

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        cx, cy, r = 45, 45, 36

        # Background track
        p.setPen(QPen(QColor(0, 191, 255, 30), 6,
                      Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.drawArc(cx - r, cy - r, r * 2, r * 2, 0, 360 * 16)

        # Progress arc
        if self._pct > 0:
            span = int(-self._pct / 100 * 360 * 16)
            p.setPen(QPen(QColor(0, 255, 136, 220), 6,
                          Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            p.drawArc(cx - r, cy - r, r * 2, r * 2, 90 * 16, span)

        # Text
        p.setPen(QColor(200, 240, 255, 230))
        p.setFont(QFont("Consolas", 11, QFont.Weight.Bold))
        p.drawText(0, 0, 90, 90, Qt.AlignmentFlag.AlignCenter,
                   f"{int(self._pct)}%")
        p.end()


class TaskRowWidget(QWidget):
    """One row per task: priority dot, checkbox, name, deadline, actions."""

    complete_requested = Signal(int)
    delete_requested   = Signal(int)
    edit_requested     = Signal(int)

    def __init__(self, task, config=None, parent=None):
        super().__init__(parent)
        self._tid    = task["id"]
        self._done   = task["status"] == "completed"
        self._config = config
        self._build(task)

    def _build(self, task):
        self.setObjectName("task_row_done" if self._done else "task_row")
        self.setStyleSheet(TASK_ROW_STYLE)

        row = QHBoxLayout(self)
        row.setContentsMargins(8, 6, 8, 6)
        row.setSpacing(6)

        # Priority colour dot
        dot = QLabel("●")
        pri = task["priority"] or 3
        dot.setStyleSheet(
            f"color:{PRIORITY_COLORS.get(pri, BORDER_GLOW)};font-size:10px;"
        )
        dot.setFixedWidth(12)
        row.addWidget(dot)

        # Completion checkbox
        cb = QCheckBox()
        cb.setChecked(self._done)
        cb.setEnabled(not self._done)
        cb.stateChanged.connect(lambda _s: self.complete_requested.emit(self._tid))
        row.addWidget(cb)

        # Name + deadline
        col = QVBoxLayout()
        col.setSpacing(1)
        nm = QLabel(task["name"])
        nm.setObjectName("task_name_done" if self._done else "task_name")
        nm.setStyleSheet(TASK_ROW_STYLE)
        nm.setWordWrap(True)
        col.addWidget(nm)
        if task["deadline"]:
            try:
                dl_str = datetime.fromisoformat(task["deadline"]).strftime("%d %b %H:%M")
            except Exception:
                dl_str = task["deadline"]
            dl = QLabel(f"\u23f0 {dl_str}")
            dl.setObjectName("task_deadline")
            dl.setStyleSheet(TASK_ROW_STYLE)
            col.addWidget(dl)
        row.addLayout(col, 1)

        # Edit button (pending tasks only)
        if not self._done:
            eb = QPushButton("\u270e")
            eb.setFixedSize(22, 22)
            eb.setStyleSheet(
                f"QPushButton{{background:transparent;color:{TEXT_SECONDARY};"
                f"border:none;font-size:13px;}}"
                f"QPushButton:hover{{color:{CYAN};}}"
            )
            eb.clicked.connect(lambda: self.edit_requested.emit(self._tid))
            row.addWidget(eb)

        # Delete button (if enabled in config)
        show_del = True  # Default to true if no config
        if self._config:
            show_del = self._config.get_bool("show_delete_button")

        if show_del:
            xb = QPushButton("\u2715")
            xb.setFixedSize(22, 22)
            xb.setStyleSheet(
                f"QPushButton{{background:transparent;color:{TEXT_DIM};"
                f"border:none;font-size:11px;}}"
                f"QPushButton:hover{{color:{DANGER_RED};}}"
            )
            xb.clicked.connect(lambda: self.delete_requested.emit(self._tid))
            row.addWidget(xb)


class AddTaskDialog(QDialog):
    """Add or edit a task."""

    def __init__(self, parent=None, task=None):
        super().__init__(parent)
        self.setObjectName("AddTaskDialog")
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint | Qt.WindowType.Dialog
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setStyleSheet(DIALOG_STYLE)
        self.setMinimumWidth(380)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 16)
        layout.setSpacing(10)

        hdr = QLabel("Edit Task" if task else "Add New Task")
        hdr.setStyleSheet(f"color:{CYAN};font-size:14px;font-weight:bold;")
        layout.addWidget(hdr)

        form = QFormLayout()
        form.setSpacing(8)

        self.name_edit = QLineEdit()
        self.name_edit.setPlaceholderText("Task name *")
        form.addRow("Name:", self.name_edit)

        self.desc_edit = QTextEdit()
        self.desc_edit.setPlaceholderText("Description (optional)")
        self.desc_edit.setMaximumHeight(70)
        form.addRow("Description:", self.desc_edit)

        self.deadline_edit = QDateTimeEdit()
        self.deadline_edit.setDisplayFormat("dd/MM/yyyy HH:mm")
        self.deadline_edit.setDateTime(QDateTime.currentDateTime().addSecs(3600))
        self.deadline_edit.setCalendarPopup(True)
        form.addRow("Deadline:", self.deadline_edit)

        self.priority_spin = QSpinBox()
        self.priority_spin.setRange(1, 5)
        self.priority_spin.setValue(3)
        self.priority_spin.setToolTip("1 = lowest  |  5 = critical")
        form.addRow("Priority (1-5):", self.priority_spin)

        self.category_edit = QComboBox()
        self.category_edit.addItems(
            ["general", "work", "personal", "study", "health", "other"]
        )
        self.category_edit.setEditable(True)
        form.addRow("Category:", self.category_edit)

        layout.addLayout(form)

        if task:
            self.name_edit.setText(task["name"] or "")
            self.desc_edit.setPlainText(task["description"] or "")
            if task["deadline"]:
                dt = QDateTime.fromString(task["deadline"], Qt.DateFormat.ISODate)
                if dt.isValid():
                    self.deadline_edit.setDateTime(dt)
            self.priority_spin.setValue(task["priority"] or 3)
            idx = self.category_edit.findText(task["category"] or "general")
            if idx >= 0:
                self.category_edit.setCurrentIndex(idx)
            else:
                self.category_edit.setCurrentText(task["category"] or "general")

        btns = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok
            | QDialogButtonBox.StandardButton.Cancel
        )
        btns.accepted.connect(self.accept)
        btns.rejected.connect(self.reject)
        layout.addWidget(btns)

    def get_data(self) -> dict:
        return {
            "name":        self.name_edit.text().strip(),
            "description": self.desc_edit.toPlainText().strip(),
            "deadline":    self.deadline_edit.dateTime().toString(
                               Qt.DateFormat.ISODate),
            "priority":    self.priority_spin.value(),
            "category":    self.category_edit.currentText().strip() or "general",
        }


class EveningReviewDialog(QDialog):
    """Shown for each unfinished task during the evening review."""

    COMPLETED     = 1
    NOT_DONE      = 2
    MOVE_TOMORROW = 3

    def __init__(self, task, parent=None):
        super().__init__(parent)
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint | Qt.WindowType.Dialog
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setStyleSheet(DIALOG_STYLE)
        self.setMinimumWidth(360)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 16)
        layout.setSpacing(14)

        layout.addWidget(
            self._lbl("Evening Review", f"color:{CYAN};font-size:14px;font-weight:bold;")
        )

        q = self._lbl(
            f"Did you complete:\n\"{task['name']}\"?",
            f"color:{TEXT_PRIMARY};font-size:12px;"
        )
        q.setWordWrap(True)
        layout.addWidget(q)

        for label, code, color in [
            ("\u2713  Completed",        self.COMPLETED,     SUCCESS_GREEN),
            ("\u2717  Not Completed",    self.NOT_DONE,      DANGER_RED),
            ("\u2192  Move to Tomorrow", self.MOVE_TOMORROW, WARNING_AMBER),
        ]:
            btn = QPushButton(label)
            btn.setStyleSheet(
                f"QPushButton{{background:transparent;color:{color};"
                f"border:1px solid {color};border-radius:5px;"
                f"padding:7px 14px;font-size:11px;}}"
                f"QPushButton:hover{{background:rgba(255,255,255,15);}}"
            )
            btn.clicked.connect(lambda _checked, c=code: self.done(c))
            layout.addWidget(btn)

    @staticmethod
    def _lbl(text: str, style: str) -> QLabel:
        l = QLabel(text)
        l.setStyleSheet(style)
        return l


# ══════════════════════════════════════════════════════════════════════ #
#  TaskPanel
# ══════════════════════════════════════════════════════════════════════ #

class TaskPanel(QWidget):
    """The holographic slide-out panel that opens when the micro-dot is clicked."""

    open_dashboard = Signal()
    panel_closed   = Signal()

    def __init__(self, config, task_manager, speech_engine, parent=None):
        super().__init__(parent)
        self._config = config
        self._tasks  = task_manager
        self._speech = speech_engine

        # State flags
        self._visible      = False
        self._dialog_open  = False   # True while any modal dialog is open
        self._voice_active = False   # True while voice is processing
        self._slide_anim   = None

        # Window setup
        self.setObjectName("TaskPanel")
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setStyleSheet(PANEL_STYLE)

        self._build_ui()

        # Clock – only ticks while the panel is visible
        self._clock_timer = QTimer(self)
        self._clock_timer.setInterval(1000)
        self._clock_timer.timeout.connect(self._tick_clock)

        # Inactivity / auto-minimize timer
        self._idle_timer = QTimer(self)
        self._idle_timer.setSingleShot(True)
        self._idle_timer.timeout.connect(self._on_idle_timeout)

        # Refresh tasks whenever the manager reports a change
        self._tasks.tasks_changed.connect(self.refresh_tasks)

    # ------------------------------------------------------------------ #
    #  Build the UI skeleton
    # ------------------------------------------------------------------ #

    def _build_ui(self):
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        self._inner = QWidget()
        self._inner.setFixedWidth(PANEL_WIDTH)
        il = QVBoxLayout(self._inner)
        il.setContentsMargins(16, 16, 16, 16)
        il.setSpacing(10)

        # Greeting
        self._lbl_greeting = QLabel()
        self._lbl_greeting.setObjectName("greeting")
        self._lbl_greeting.setStyleSheet(PANEL_STYLE)
        il.addWidget(self._lbl_greeting)

        # Date / time
        self._lbl_dt = QLabel()
        self._lbl_dt.setObjectName("datetime")
        self._lbl_dt.setStyleSheet(PANEL_STYLE)
        il.addWidget(self._lbl_dt)

        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.HLine)
        sep.setStyleSheet("color: rgba(0,191,255,40);")
        il.addWidget(sep)

        # Progress ring + stats
        prog_row = QHBoxLayout()
        self._ring = ProgressRing()
        prog_row.addWidget(self._ring)
        prog_row.addStretch()
        sc = QVBoxLayout()
        self._lbl_total   = QLabel("0 tasks")
        self._lbl_done    = QLabel("0 completed")
        self._lbl_pending = QLabel("0 pending")
        for lbl in (self._lbl_total, self._lbl_done, self._lbl_pending):
            lbl.setStyleSheet(f"color:{TEXT_SECONDARY};font-size:10px;")
            sc.addWidget(lbl)
        prog_row.addLayout(sc)
        il.addLayout(prog_row)

        # Section header
        sec = QLabel("TODAY'S TASKS")
        sec.setObjectName("section_title")
        sec.setStyleSheet(PANEL_STYLE)
        il.addWidget(sec)

        # Task list (scrollable)
        self._task_container = QWidget()
        self._task_layout    = QVBoxLayout(self._task_container)
        self._task_layout.setContentsMargins(0, 0, 0, 0)
        self._task_layout.setSpacing(4)

        scroll = QScrollArea()
        scroll.setWidget(self._task_container)
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setStyleSheet("QScrollArea{background:transparent;border:none;}")
        scroll.setMaximumHeight(300)
        il.addWidget(scroll)

        # Action buttons
        btn_row = QHBoxLayout()
        add_btn = QPushButton("\uff0b  Add Task")
        add_btn.setObjectName("add_btn")
        add_btn.setStyleSheet(PANEL_STYLE)
        add_btn.clicked.connect(self._on_add_task)
        btn_row.addWidget(add_btn)

        dash_btn = QPushButton("Dashboard")
        dash_btn.setObjectName("dash_btn")
        dash_btn.setStyleSheet(PANEL_STYLE)
        dash_btn.clicked.connect(self.open_dashboard.emit)
        btn_row.addWidget(dash_btn)
        il.addLayout(btn_row)

        il.addStretch()
        outer.addWidget(self._inner)
        self.setFixedWidth(PANEL_WIDTH)

    # ------------------------------------------------------------------ #
    #  Show / hide / toggle
    # ------------------------------------------------------------------ #

    def show_panel(self, orb_geometry):
        screen  = QApplication.primaryScreen().availableGeometry()

        self._refresh_greeting()
        self.refresh_tasks()
        self._tick_clock()

        # Dynamic height
        task_count = len(self._tasks.get_today_tasks())
        height = max(MIN_HEIGHT, min(
            MIN_HEIGHT + task_count * 60,
            int(screen.height() * 0.80),
        ))
        self.setFixedHeight(height)

        # Horizontal position: prefer left of orb; fall back to right
        orb_x   = orb_geometry.left()
        orb_mid_y = orb_geometry.top() + orb_geometry.height() // 2
        tx = orb_x - PANEL_WIDTH - 8
        if tx < screen.left():
            tx = orb_geometry.right() + 8

        # Vertical: centre on orb, clamped to screen
        ty = orb_mid_y - height // 2
        ty = max(screen.top() + 8, min(ty, screen.bottom() - height - 8))

        start_rect = QRect(tx - 15, ty, PANEL_WIDTH, height)
        end_rect   = QRect(tx,      ty, PANEL_WIDTH, height)

        self.setGeometry(start_rect)
        self.show()
        self.raise_()

        if self._config.animations_enabled:
            self._slide_anim = create_slide_animation(
                self, start_rect, end_rect,
                self._config.animation_speed_ms,
            )
            self._slide_anim.start()

        self._visible = True
        self._clock_timer.start()
        self._arm_idle_timer()

    def hide_panel(self):
        self._idle_timer.stop()
        self._clock_timer.stop()
        self._visible = False
        self.hide()
        self.panel_closed.emit()

    def toggle(self, orb_geometry):
        if self._visible:
            self.hide_panel()
        else:
            self.show_panel(orb_geometry)

    # ------------------------------------------------------------------ #
    #  Inactivity / auto-minimize
    # ------------------------------------------------------------------ #

    def _arm_idle_timer(self):
        """Start (or restart) the inactivity countdown."""
        if not self._config.get_bool("auto_minimize_enabled"):
            return
        secs = self._config.get_int("auto_minimize_seconds")
        if secs <= 0:
            return
        self._idle_timer.start(secs * 1000)

    def _disarm_idle_timer(self):
        """Stop the timer while a dialog or voice interaction is active."""
        self._idle_timer.stop()

    def _on_idle_timeout(self):
        """Fired when the panel has been idle for the configured duration."""
        if self._dialog_open or self._voice_active:
            # Still busy — re-arm and check again later
            self._arm_idle_timer()
            return
        if self._visible:
            self.hide_panel()

    def reload_timeout(self):
        """Re-read timeout setting (called after Settings are saved)."""
        if self._visible:
            self._arm_idle_timer()

    def set_voice_active(self, active: bool):
        """main.py calls this when mic state changes."""
        self._voice_active = active
        if active:
            self._disarm_idle_timer()
        else:
            self._arm_idle_timer()

    # Reset timer on any user interaction with the panel
    def mousePressEvent(self, event):
        self._arm_idle_timer()
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        self._arm_idle_timer()
        super().mouseMoveEvent(event)

    def keyPressEvent(self, event):
        self._arm_idle_timer()
        super().keyPressEvent(event)

    def wheelEvent(self, event):
        self._arm_idle_timer()
        super().wheelEvent(event)

    # ------------------------------------------------------------------ #
    #  Data refresh
    # ------------------------------------------------------------------ #

    @Slot()
    def refresh_tasks(self):
        # Remove old rows
        while self._task_layout.count():
            item = self._task_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        tasks = self._tasks.get_today_tasks()
        done  = sum(1 for t in tasks if t["status"] == "completed")
        total = len(tasks)
        pct   = done / total * 100 if total else 0.0

        self._ring.set_pct(pct)
        self._lbl_total.setText(f"{total} task{'s' if total != 1 else ''}")
        self._lbl_done.setText(f"{done} completed")
        self._lbl_pending.setText(f"{total - done} pending")

        # Pending tasks first, highest priority first; completed tasks last
        ordered = sorted(
            tasks,
            key=lambda t: (t["status"] == "completed", -(t["priority"] or 3)),
        )
        for task in ordered:
            row = TaskRowWidget(task, self._config, self._task_container)
            row.complete_requested.connect(self._on_complete_task)
            row.delete_requested.connect(self._on_delete_task)
            row.edit_requested.connect(self._on_edit_task)
            self._task_layout.addWidget(row)

        if not tasks:
            empty = QLabel("No tasks today.\nTap + to add one.")
            empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
            empty.setStyleSheet(f"color:{TEXT_DIM};font-size:11px;")
            self._task_layout.addWidget(empty)

    def _refresh_greeting(self):
        h = datetime.now().hour
        if h < 12:
            g = "Good Morning"
        elif h < 18:
            g = "Good Afternoon"
        else:
            g = "Good Evening"
        self._lbl_greeting.setText(f"{g}, {self._config.user_name}")

    def _tick_clock(self):
        self._lbl_dt.setText(
            datetime.now().strftime("%A, %d %B %Y   %H:%M:%S")
        )

    # ------------------------------------------------------------------ #
    #  Task actions  (each stops / restores the idle timer)
    # ------------------------------------------------------------------ #

    @Slot()
    def _on_add_task(self):
        self._dialog_open = True
        self._disarm_idle_timer()
        try:
            dlg = AddTaskDialog(self)
            if dlg.exec() == QDialog.DialogCode.Accepted:
                data = dlg.get_data()
                if data["name"]:
                    self._tasks.add_task(**data)
        finally:
            self._dialog_open = False
            self._arm_idle_timer()

    @Slot(int)
    def _on_edit_task(self, task_id: int):
        task = self._tasks.get_task_by_id(task_id)
        if not task:
            return
        self._dialog_open = True
        self._disarm_idle_timer()
        try:
            dlg = AddTaskDialog(self, task=task)
            if dlg.exec() == QDialog.DialogCode.Accepted:
                data = dlg.get_data()
                if data["name"]:
                    self._tasks.update_task(task_id, **data)
        finally:
            self._dialog_open = False
            self._arm_idle_timer()

    @Slot(int)
    def _on_complete_task(self, task_id: int):
        self._tasks.complete_task(task_id)

    @Slot(int)
    def _on_delete_task(self, task_id: int):
        task = self._tasks.get_task_by_id(task_id)
        name = task["name"] if task else "this task"
        self._dialog_open = True
        self._disarm_idle_timer()
        try:
            msg = QMessageBox(self)
            msg.setWindowFlags(
                Qt.WindowType.FramelessWindowHint | Qt.WindowType.Dialog
            )
            msg.setStyleSheet(DIALOG_STYLE)
            msg.setText(f"Delete \"{name}\"?")
            msg.setStandardButtons(
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            if msg.exec() == QMessageBox.StandardButton.Yes:
                self._tasks.delete_task(task_id)
        finally:
            self._dialog_open = False
            self._arm_idle_timer()

    # ------------------------------------------------------------------ #
    #  Evening review
    # ------------------------------------------------------------------ #

    @Slot()
    def start_evening_review(self):
        self._dialog_open = True
        self._disarm_idle_timer()
        self._speech.speak("Good evening! Let me check your tasks.")

        pending  = [
            t for t in self._tasks.get_today_tasks()
            if t["status"] != "completed"
        ]
        carried = 0

        try:
            for task in pending:
                dlg    = EveningReviewDialog(task, self)
                result = dlg.exec()
                if result == EveningReviewDialog.COMPLETED:
                    self._tasks.complete_task(task["id"])
                elif result == EveningReviewDialog.MOVE_TOMORROW:
                    self._tasks.move_to_tomorrow(task["id"])
                    carried += 1
        finally:
            self._dialog_open = False
            self._arm_idle_timer()

        report = self._tasks.generate_daily_report()
        if carried:
            self._tasks.save_carried_forward(report["date"], carried)

        pct = int(report["percentage"])
        self._speech.speak(
            f"Today you completed {report['completed']} out of "
            f"{report['total']} tasks — {pct} percent."
            + (f" {carried} tasks moved to tomorrow." if carried else "")
        )
        self.refresh_tasks()

    # ------------------------------------------------------------------ #
    #  Paint  –  glass panel background
    # ------------------------------------------------------------------ #

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()

        # Dark translucent fill
        path = QPainterPath()
        path.addRoundedRect(0, 0, w, h, 12, 12)
        p.fillPath(path, QColor(8, 8, 28, 210))

        # Cyan border
        p.setPen(QPen(QColor(0, 191, 255, 80), 1.5))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRoundedRect(1, 1, w - 2, h - 2, 12, 12)

        # Top glow line
        grad = QLinearGradient(0, 0, w, 0)
        grad.setColorAt(0.0, QColor(0, 191, 255, 0))
        grad.setColorAt(0.5, QColor(0, 191, 255, 120))
        grad.setColorAt(1.0, QColor(0, 191, 255, 0))
        p.setPen(QPen(grad, 1.5))
        p.drawLine(14, 1, w - 14, 1)
        p.end()
