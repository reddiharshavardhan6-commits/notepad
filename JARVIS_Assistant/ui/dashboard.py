"""
dashboard.py – Full holographic productivity dashboard.

Performance: weekly chart is rendered to QPixmap once and cached;
redrawn only when task data changes.
"""

import math
from datetime import date, datetime, timedelta

from PySide6.QtCore import QRect, QSize, Qt, Signal, Slot
from PySide6.QtGui import (
    QColor, QFont, QLinearGradient, QPainter, QPainterPath, QPen, QPixmap,
)
from PySide6.QtWidgets import (
    QHBoxLayout, QLabel, QPushButton, QScrollArea, QSizePolicy,
    QStackedWidget, QVBoxLayout, QWidget, QFrame,
)

from ui.styles import (
    BORDER_GLOW, CYAN, DASHBOARD_STYLE, ELECTRIC_BLUE, PRIORITY_COLORS,
    SUCCESS_GREEN, TEXT_DIM, TEXT_PRIMARY, TEXT_SECONDARY, WARNING_AMBER,
    DANGER_RED,
)
from ui.task_panel import AddTaskDialog, TaskRowWidget, PANEL_STYLE, TASK_ROW_STYLE

DASH_W, DASH_H = 920, 660
SIDEBAR_W       = 160


class _NavButton(QPushButton):
    def __init__(self, text, parent=None):
        super().__init__(text, parent)
        self.setObjectName("nav_btn")
        self.setStyleSheet(DASHBOARD_STYLE)
        self.setCheckable(False)
        self._active = False

    def set_active(self, active: bool):
        self._active = active
        self.setProperty("active", "true" if active else "false")
        self.setStyleSheet(DASHBOARD_STYLE)


class WeeklyChart(QWidget):
    """Custom bar chart for weekly productivity."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumHeight(180)
        self._data: list[dict] = []
        self._cache: QPixmap | None = None

    def set_data(self, weekly_stats: list[dict]):
        self._data  = weekly_stats
        self._cache = None
        self.update()

    def paintEvent(self, event):
        if self._cache is None or self._cache.size() != self.size():
            self._cache = self._render()
        p = QPainter(self)
        p.drawPixmap(0, 0, self._cache)
        p.end()

    def _render(self) -> QPixmap:
        pm = QPixmap(self.size())
        pm.fill(Qt.GlobalColor.transparent)
        p = QPainter(pm)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)

        w, h    = self.width(), self.height()
        pad_l   = 36
        pad_b   = 32
        pad_t   = 16
        bar_area_w = w - pad_l - 10
        chart_h    = h - pad_b - pad_t

        # Build 7-day slots
        today = date.today()
        slots = []
        stat_map = {d["day"]: d for d in self._data}
        for i in range(6, -1, -1):
            day = (today - timedelta(days=i)).isoformat()
            stat = stat_map.get(day, {"total": 0, "done": 0})
            slots.append((day, stat.get("total", 0), stat.get("done", 0)))

        max_total = max((s[1] for s in slots), default=1) or 1
        bar_w     = max(8, int(bar_area_w / 7) - 8)

        for idx, (day_str, total, done) in enumerate(slots):
            x_center = pad_l + int((idx + 0.5) * bar_area_w / 7)
            # Total bar (background)
            if total > 0:
                bar_h = int(total / max_total * chart_h)
                p.setBrush(QColor(0, 191, 255, 30))
                p.setPen(Qt.PenStyle.NoPen)
                p.drawRoundedRect(x_center - bar_w // 2, h - pad_b - bar_h, bar_w, bar_h, 3, 3)
            # Done bar (foreground)
            if done > 0:
                done_h = int(done / max_total * chart_h)
                grad = QLinearGradient(0, h - pad_b - done_h, 0, h - pad_b)
                grad.setColorAt(0, QColor(0, 255, 136, 180))
                grad.setColorAt(1, QColor(0, 191, 255, 100))
                p.setBrush(grad)
                p.drawRoundedRect(x_center - bar_w // 2, h - pad_b - done_h, bar_w, done_h, 3, 3)

            # Day label
            day_label = datetime.strptime(day_str, "%Y-%m-%d").strftime("%a")
            p.setPen(QColor(0, 191, 255, 160))
            p.setFont(QFont("Consolas", 8))
            p.drawText(QRect(x_center - 20, h - pad_b + 4, 40, 20),
                       Qt.AlignmentFlag.AlignCenter, day_label)

        # Y-axis grid lines
        p.setPen(QPen(QColor(0, 191, 255, 25), 1, Qt.PenStyle.DashLine))
        for step in range(0, 5):
            y = h - pad_b - int(step / 4 * chart_h)
            p.drawLine(pad_l, y, w - 10, y)

        p.end()
        return pm

    def resizeEvent(self, event):
        self._cache = None
        super().resizeEvent(event)


class _StatCard(QWidget):
    def __init__(self, label: str, value: str, color: str = ELECTRIC_BLUE, parent=None):
        super().__init__(parent)
        self.setFixedSize(120, 80)
        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._val_lbl = QLabel(value)
        self._val_lbl.setObjectName("stat_value")
        self._val_lbl.setStyleSheet(DASHBOARD_STYLE + f"QLabel#stat_value{{color:{color};}}")
        self._val_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._lbl = QLabel(label)
        self._lbl.setObjectName("stat_label")
        self._lbl.setStyleSheet(DASHBOARD_STYLE)
        self._lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self._val_lbl)
        layout.addWidget(self._lbl)

    def update_value(self, v: str):
        self._val_lbl.setText(v)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        path = QPainterPath()
        path.addRoundedRect(0, 0, self.width(), self.height(), 8, 8)
        p.fillPath(path, QColor(0, 20, 50, 160))
        p.setPen(QPen(QColor(0, 191, 255, 50), 1))
        p.drawRoundedRect(0, 0, self.width() - 1, self.height() - 1, 8, 8)
        p.end()
        super().paintEvent(event)


class Dashboard(QWidget):
    """Full holographic dashboard window."""

    closed_signal    = Signal()
    settings_changed = Signal()   # emitted after user saves settings

    def __init__(self, config, task_manager, speech_engine, parent=None):
        super().__init__(parent)
        self._config  = config
        self._tasks   = task_manager
        self._speech  = speech_engine

        self.setObjectName("Dashboard")
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Window
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setMinimumSize(DASH_W, DASH_H)
        self.resize(DASH_W, DASH_H)
        self.setStyleSheet(DASHBOARD_STYLE)

        self._drag_offset = None
        self._build_ui()
        self._tasks.tasks_changed.connect(self._refresh_current_tab)

    # ------------------------------------------------------------------ #
    #  Build
    # ------------------------------------------------------------------ #

    def _build_ui(self):
        root = QHBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # ── Sidebar ───────────────────────────────────────────────── #
        sidebar = QWidget()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(SIDEBAR_W)
        sidebar.setStyleSheet(DASHBOARD_STYLE)
        sb_layout = QVBoxLayout(sidebar)
        sb_layout.setContentsMargins(0, 0, 0, 0)
        sb_layout.setSpacing(0)

        # Title
        title = QLabel(" J.A.R.V.I.S.")
        title.setStyleSheet(f"color:{CYAN};font-size:12px;font-weight:bold;"
                            f"padding:16px 10px 8px 10px;letter-spacing:2px;")
        sb_layout.addWidget(title)

        self._nav_btns: list[_NavButton] = []
        nav_items = [
            ("🗂  Today",       0),
            ("📊  Weekly",      1),
            ("📋  History",     2),
            ("📈  Statistics",  3),
            ("⏰  Reminders",   4),
            ("⚙  Settings",    5),
            ("🎙  Voice",       6),
        ]
        for label, idx in nav_items:
            btn = _NavButton(label, sidebar)
            btn.clicked.connect(lambda _, i=idx: self._switch_tab(i))
            sb_layout.addWidget(btn)
            self._nav_btns.append(btn)

        sb_layout.addStretch()

        # Close button
        close_btn = QPushButton("✕  Close")
        close_btn.setStyleSheet(
            f"QPushButton{{background:transparent;color:{TEXT_DIM};border:none;"
            f"padding:10px 20px;font-size:10px;}}"
            f"QPushButton:hover{{color:{DANGER_RED};}}"
        )
        close_btn.clicked.connect(self.hide)
        sb_layout.addWidget(close_btn)

        root.addWidget(sidebar)

        # ── Content area ──────────────────────────────────────────── #
        content = QWidget()
        content.setObjectName("content_area")
        content.setStyleSheet(DASHBOARD_STYLE)
        self._stack = QStackedWidget(content)
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(0, 0, 0, 0)
        content_layout.addWidget(self._stack)
        root.addWidget(content, 1)

        # Build tab pages
        self._stack.addWidget(self._build_today_tab())       # 0
        self._stack.addWidget(self._build_weekly_tab())      # 1
        self._stack.addWidget(self._build_history_tab())     # 2
        self._stack.addWidget(self._build_statistics_tab())  # 3
        self._stack.addWidget(self._build_reminders_tab())   # 4
        self._stack.addWidget(self._build_settings_tab())    # 5
        self._stack.addWidget(self._build_voice_tab())       # 6

        self._switch_tab(0)

    # ------------------------------------------------------------------ #
    #  Tab builders
    # ------------------------------------------------------------------ #

    def _tab_wrapper(self, title: str) -> tuple[QWidget, QVBoxLayout]:
        """Return (page_widget, content_layout) with standard header."""
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(12)
        h = QLabel(title)
        h.setObjectName("dash_title")
        h.setStyleSheet(DASHBOARD_STYLE)
        layout.addWidget(h)
        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.HLine)
        sep.setStyleSheet("color: rgba(0,191,255,40);")
        layout.addWidget(sep)
        return page, layout

    def _build_today_tab(self) -> QWidget:
        page, layout = self._tab_wrapper("Today's Tasks")

        add_btn = QPushButton("＋  Add Task")
        add_btn.setObjectName("add_btn")
        add_btn.setStyleSheet(PANEL_STYLE)
        add_btn.setFixedWidth(140)
        add_btn.clicked.connect(self._on_add_task)
        layout.addWidget(add_btn, alignment=Qt.AlignmentFlag.AlignLeft)

        self._today_container = QWidget()
        self._today_task_layout = QVBoxLayout(self._today_container)
        self._today_task_layout.setContentsMargins(0, 0, 0, 0)
        self._today_task_layout.setSpacing(4)

        scroll = QScrollArea()
        scroll.setWidget(self._today_container)
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("QScrollArea{background:transparent;border:none;}")
        layout.addWidget(scroll, 1)

        return page

    def _build_weekly_tab(self) -> QWidget:
        page, layout = self._tab_wrapper("Weekly Productivity")
        self._weekly_chart = WeeklyChart()
        layout.addWidget(self._weekly_chart)
        self._weekly_summary = QLabel()
        self._weekly_summary.setStyleSheet(f"color:{TEXT_SECONDARY};font-size:11px;")
        layout.addWidget(self._weekly_summary)
        layout.addStretch()
        return page

    def _build_history_tab(self) -> QWidget:
        page, layout = self._tab_wrapper("Task History")
        self._history_container = QWidget()
        self._history_layout = QVBoxLayout(self._history_container)
        self._history_layout.setContentsMargins(0, 0, 0, 0)
        self._history_layout.setSpacing(4)
        scroll = QScrollArea()
        scroll.setWidget(self._history_container)
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("QScrollArea{background:transparent;border:none;}")
        layout.addWidget(scroll, 1)
        return page

    def _build_statistics_tab(self) -> QWidget:
        page, layout = self._tab_wrapper("Statistics")

        cards_row = QHBoxLayout()
        self._stat_total_card   = _StatCard("Total Tasks",   "0", ELECTRIC_BLUE)
        self._stat_done_card    = _StatCard("Completed",     "0", SUCCESS_GREEN)
        self._stat_pending_card = _StatCard("Pending",       "0", WARNING_AMBER)
        self._stat_pct_card     = _StatCard("Completion",    "0%", CYAN)
        for card in (self._stat_total_card, self._stat_done_card,
                     self._stat_pending_card, self._stat_pct_card):
            cards_row.addWidget(card)
        cards_row.addStretch()
        layout.addLayout(cards_row)
        layout.addStretch()
        return page

    def _build_reminders_tab(self) -> QWidget:
        page, layout = self._tab_wrapper("Upcoming Reminders")
        self._reminders_container = QWidget()
        self._reminders_layout = QVBoxLayout(self._reminders_container)
        self._reminders_layout.setContentsMargins(0, 0, 0, 0)
        self._reminders_layout.setSpacing(6)
        scroll = QScrollArea()
        scroll.setWidget(self._reminders_container)
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("QScrollArea{background:transparent;border:none;}")
        layout.addWidget(scroll, 1)
        return page

    def _build_settings_tab(self) -> QWidget:
        from ui.settings import SettingsWidget
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        sw = SettingsWidget(self._config, parent=page)
        sw.settings_saved.connect(self._on_settings_saved)
        self._settings_widget = sw
        layout.addWidget(sw)
        return page

    def _on_settings_saved(self):
        """Propagate setting changes that need live updates."""
        self.settings_changed.emit()

    def _build_voice_tab(self) -> QWidget:
        page, layout = self._tab_wrapper("Voice Assistant")
        info = QLabel(
            "Wake word: \"hey jarvis\"\n\n"
            "Available commands:\n"
            "  \u2022 Add task <name>\n"
            "  \u2022 Show today's tasks\n"
            "  \u2022 Mark <task name> completed\n"
            "  \u2022 How many tasks are pending?\n"
            "  \u2022 Show my productivity\n"
            "  \u2022 Open dashboard\n"
            "  \u2022 Minimize JARVIS"
        )
        info.setStyleSheet(f"color:{TEXT_PRIMARY};font-size:12px;line-height:1.6;")
        info.setWordWrap(True)
        layout.addWidget(info)

        self._mic_status_lbl = QLabel("Microphone: disabled")
        self._mic_status_lbl.setStyleSheet(f"color:{WARNING_AMBER};font-size:11px;")
        layout.addWidget(self._mic_status_lbl)
        layout.addStretch()
        return page

    # ------------------------------------------------------------------ #
    #  Navigation
    # ------------------------------------------------------------------ #

    def _switch_tab(self, index: int):
        for i, btn in enumerate(self._nav_btns):
            btn.set_active(i == index)
        self._stack.setCurrentIndex(index)
        self._refresh_tab(index)

    def _refresh_current_tab(self):
        self._refresh_tab(self._stack.currentIndex())

    def _refresh_tab(self, index: int):
        if index == 0:
            self._refresh_today()
        elif index == 1:
            self._refresh_weekly()
        elif index == 2:
            self._refresh_history()
        elif index == 3:
            self._refresh_statistics()
        elif index == 4:
            self._refresh_reminders()

    # ------------------------------------------------------------------ #
    #  Data refresh per tab
    # ------------------------------------------------------------------ #

    def _refresh_today(self):
        while self._today_task_layout.count():
            item = self._today_task_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        tasks = self._tasks.get_today_tasks()
        sorted_tasks = sorted(tasks, key=lambda t: (t["status"] == "completed", -t["priority"]))
        for task in sorted_tasks:
            row = TaskRowWidget(task, self._config, self._today_container)
            row.complete_requested.connect(self._tasks.complete_task)
            row.delete_requested.connect(self._tasks.delete_task)
            row.edit_requested.connect(self._on_edit_task)
            self._today_task_layout.addWidget(row)

        if not tasks:
            lbl = QLabel("No tasks today. Click + Add Task to get started.")
            lbl.setStyleSheet(f"color:{TEXT_DIM};font-size:11px;")
            lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self._today_task_layout.addWidget(lbl)

    def _refresh_weekly(self):
        stats = self._tasks.get_weekly_stats()
        self._weekly_chart.set_data(stats)
        total = sum(s.get("total", 0) for s in stats)
        done  = sum(s.get("done",  0) for s in stats)
        pct   = int(done / total * 100) if total else 0
        self._weekly_summary.setText(
            f"This week: {done}/{total} tasks completed  ({pct}%)"
        )

    def _refresh_history(self):
        while self._history_layout.count():
            item = self._history_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        reports = self._tasks.get_daily_reports(30)
        if not reports:
            lbl = QLabel("No daily reports yet.")
            lbl.setStyleSheet(f"color:{TEXT_DIM};font-size:11px;")
            self._history_layout.addWidget(lbl)
            return

        for r in reports:
            row = QWidget()
            row.setStyleSheet(
                "QWidget{background:rgba(0,191,255,8);border:1px solid rgba(0,191,255,25);"
                "border-radius:6px;margin:1px 0;}"
            )
            rl = QHBoxLayout(row)
            rl.setContentsMargins(12, 6, 12, 6)
            date_lbl = QLabel(r["report_date"])
            date_lbl.setStyleSheet(f"color:{BORDER_GLOW};font-size:11px;font-family:Consolas;")
            pct_lbl  = QLabel(f"{r['completion_percentage']:.0f}%")
            pct_lbl.setStyleSheet(f"color:{SUCCESS_GREEN};font-size:11px;font-weight:bold;")
            detail   = QLabel(f"{r['completed_tasks']}/{r['total_tasks']} completed")
            detail.setStyleSheet(f"color:{TEXT_SECONDARY};font-size:10px;")
            rl.addWidget(date_lbl)
            rl.addStretch()
            rl.addWidget(detail)
            rl.addWidget(pct_lbl)
            self._history_layout.addWidget(row)

    def _refresh_statistics(self):
        all_tasks = self._tasks.get_all_tasks()
        total     = len(all_tasks)
        done      = sum(1 for t in all_tasks if t["status"] == "completed")
        pending   = total - done
        pct       = int(done / total * 100) if total else 0
        self._stat_total_card.update_value(str(total))
        self._stat_done_card.update_value(str(done))
        self._stat_pending_card.update_value(str(pending))
        self._stat_pct_card.update_value(f"{pct}%")

    def _refresh_reminders(self):
        while self._reminders_layout.count():
            item = self._reminders_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        now     = datetime.now()
        pending = self._tasks.get_pending_tasks()
        upcoming = []
        for t in pending:
            if not t["deadline"]:
                continue
            try:
                dl = datetime.fromisoformat(t["deadline"])
                delta = dl - now
                if timedelta(0) <= delta <= timedelta(days=7):
                    upcoming.append((t, dl, delta))
            except Exception:
                pass

        upcoming.sort(key=lambda x: x[1])

        if not upcoming:
            lbl = QLabel("No upcoming deadlines in the next 7 days.")
            lbl.setStyleSheet(f"color:{TEXT_DIM};font-size:11px;")
            self._reminders_layout.addWidget(lbl)
            return

        for task, dl, delta in upcoming:
            row = QWidget()
            row.setStyleSheet(
                "QWidget{background:rgba(255,176,32,8);border:1px solid rgba(255,176,32,30);"
                "border-radius:6px;}"
            )
            rl  = QHBoxLayout(row)
            rl.setContentsMargins(12, 6, 12, 6)
            name = QLabel(task["name"])
            name.setStyleSheet(f"color:{TEXT_PRIMARY};font-size:12px;")
            hours = int(delta.total_seconds() / 3600)
            if hours < 1:
                time_str = f"< 1 hour"
            elif hours < 24:
                time_str = f"{hours}h"
            else:
                time_str = f"{hours // 24}d {hours % 24}h"
            eta = QLabel(f"⏰ in {time_str}")
            eta.setStyleSheet(f"color:{WARNING_AMBER};font-size:10px;font-family:Consolas;")
            rl.addWidget(name, 1)
            rl.addWidget(eta)
            self._reminders_layout.addWidget(row)

    # ------------------------------------------------------------------ #
    #  Task actions
    # ------------------------------------------------------------------ #

    def _on_add_task(self):
        from PySide6.QtWidgets import QDialog
        dlg = AddTaskDialog(self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            data = dlg.get_data()
            if data["name"]:
                self._tasks.add_task(**data)

    def _on_edit_task(self, task_id: int):
        from PySide6.QtWidgets import QDialog
        task = self._tasks.get_task_by_id(task_id)
        if not task:
            return
        dlg = AddTaskDialog(self, task=task)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            data = dlg.get_data()
            if data["name"]:
                self._tasks.update_task(task_id, **data)

    def set_mic_status(self, enabled: bool):
        txt = "enabled (listening for wake word)" if enabled else "disabled"
        self._mic_status_lbl.setText(f"Microphone: {txt}")
        color = SUCCESS_GREEN if enabled else WARNING_AMBER
        self._mic_status_lbl.setStyleSheet(f"color:{color};font-size:11px;")

    # ------------------------------------------------------------------ #
    #  Drag to move
    # ------------------------------------------------------------------ #

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_offset = event.globalPosition().toPoint() - self.frameGeometry().topLeft()

    def mouseMoveEvent(self, event):
        if event.buttons() & Qt.MouseButton.LeftButton and self._drag_offset:
            self.move(event.globalPosition().toPoint() - self._drag_offset)

    def mouseReleaseEvent(self, event):
        self._drag_offset = None

    # ------------------------------------------------------------------ #
    #  Paint
    # ------------------------------------------------------------------ #

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()
        path = QPainterPath()
        path.addRoundedRect(0, 0, w, h, 14, 14)
        p.fillPath(path, QColor(5, 5, 20, 230))
        p.setPen(QPen(QColor(0, 191, 255, 70), 1.5))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRoundedRect(1, 1, w - 2, h - 2, 14, 14)
        p.end()
