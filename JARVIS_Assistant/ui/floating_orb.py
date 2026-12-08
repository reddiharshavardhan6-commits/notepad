"""
floating_orb.py  –  JARVIS micro-dot idle indicator.

Idle state  : a single 9-pixel cyan glowing dot at the right screen edge.
              No text. No logo. No labels. No large animation.
Activation  : single click  → clicked signal  (main opens task panel)
              double-click  → double_clicked   (main opens dashboard)
Drag        : hold and move to reposition; position saved to config on release.

Window      : 30 × 30 px canvas (fits the glow halo around the 9-px dot).
Transparency: WA_TranslucentBackground + FramelessWindowHint.
              Circular QRegion mask so OS hit-testing matches the dot shape.
Animation   : one QPropertyAnimation cycles the glow alpha 130 ↔ 220 over
              ~1600 ms (800 ms each half).  Paused when window is hidden.
CPU idle    : one tiny paintEvent per 800 ms — essentially zero load.
"""

from PySide6.QtCore import (
    Property, QPoint, QRect, Qt, Signal, QSequentialAnimationGroup,
)
from PySide6.QtGui import (
    QBitmap, QColor, QPainter, QRadialGradient, QRegion,
)
from PySide6.QtWidgets import QApplication, QWidget

from ui.animations import create_pulse_animation

# ── Geometry constants ──────────────────────────────────────────────── #
_WIN = 30     # window canvas (px) – must hold dot + glow halo
_DOT = 9      # solid core diameter (px)
_CX  = _WIN // 2   # 15
_CY  = _WIN // 2   # 15


class FloatingOrb(QWidget):
    """Tiny always-on-top micro-dot.  Public API unchanged from old orb."""

    clicked          = Signal()
    double_clicked   = Signal()
    position_changed = Signal(int, int)   # emitted after drag

    ORB_SIZE = _WIN   # kept for backward-compat with main.py

    def __init__(self, config, parent=None):
        super().__init__(parent)
        self._config       = config
        self._alpha: float = 170.0   # animated; range 130–220
        self._mic_active   = False
        self._drag_offset  = QPoint()
        self._dragging     = False
        self._pulse        = None    # QSequentialAnimationGroup

        self._init_window()
        self._restore_position()
        self._init_pulse()

    # ------------------------------------------------------------------ #
    #  Window initialisation
    # ------------------------------------------------------------------ #

    def _init_window(self):
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool           # keeps it off the taskbar
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, False)
        self.setFixedSize(_WIN, _WIN)

        # Circular mask – only the circle receives mouse events / paints
        bm = QBitmap(_WIN, _WIN)
        bm.clear()
        p = QPainter(bm)
        p.setBrush(Qt.GlobalColor.color1)
        p.setPen(Qt.PenStyle.NoPen)
        p.drawEllipse(0, 0, _WIN, _WIN)
        p.end()
        self.setMask(QRegion(bm))

    def _restore_position(self):
        screen = QApplication.primaryScreen().availableGeometry()
        x = self._config.get_int("orb_x")
        y = self._config.get_int("orb_y")
        # -1 means "not yet set" – default to right edge, vertical centre
        if x < 0 or y < 0:
            x = screen.right()  - _WIN - 2
            y = screen.center().y() - _WIN // 2
        x = max(screen.left(),   min(x, screen.right()  - _WIN))
        y = max(screen.top(),    min(y, screen.bottom() - _WIN))
        self.move(x, y)

    # ------------------------------------------------------------------ #
    #  Animated alpha property
    # ------------------------------------------------------------------ #

    def _get_alpha(self) -> float:
        return self._alpha

    def _set_alpha(self, v: float):
        self._alpha = max(0.0, min(255.0, v))
        self.update()          # schedule a repaint

    # Qt property – used by QPropertyAnimation
    glow_radius = Property(float, _get_alpha, _set_alpha)   # name kept for compat

    def _init_pulse(self):
        if not self._config.animations_enabled:
            return
        duration = self._config.pulse_duration_ms   # 800–1200 ms per half
        self._pulse = create_pulse_animation(
            self, b"glow_radius", 130.0, 220.0, duration
        )
        self._pulse.start()

    def _pause_pulse(self):
        if self._pulse and self._pulse.state() == QSequentialAnimationGroup.State.Running:
            self._pulse.pause()

    def _resume_pulse(self):
        if not self._config.animations_enabled:
            return
        if self._pulse:
            st = self._pulse.state()
            if st == QSequentialAnimationGroup.State.Paused:
                self._pulse.resume()
            elif st == QSequentialAnimationGroup.State.Stopped:
                self._pulse.start()

    # ------------------------------------------------------------------ #
    #  Show / hide
    # ------------------------------------------------------------------ #

    def showEvent(self, event):
        super().showEvent(event)
        self._resume_pulse()

    def hideEvent(self, event):
        super().hideEvent(event)
        self._pause_pulse()

    # ------------------------------------------------------------------ #
    #  Paint – the entire idle UI: one glowing dot
    # ------------------------------------------------------------------ #

    def paintEvent(self, _event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        a = int(self._alpha)   # 130–220

        # 1. Soft outer halo (radial gradient fills the whole canvas)
        halo = QRadialGradient(_CX, _CY, _WIN / 2)
        halo.setColorAt(0.00, QColor(0, 210, 255, min(a, 190)))
        halo.setColorAt(0.30, QColor(0, 191, 255, a // 4))
        halo.setColorAt(0.65, QColor(0, 128, 255, a // 10))
        halo.setColorAt(1.00, QColor(0,   0,   0,  0))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(halo)
        painter.drawEllipse(0, 0, _WIN, _WIN)

        # 2. Solid dot core
        r  = _DOT // 2       # 4
        core = QRadialGradient(_CX, _CY, r + 3)
        core.setColorAt(0.0, QColor(230, 250, 255, 255))
        core.setColorAt(0.4, QColor(0,   220, 255, a))
        core.setColorAt(1.0, QColor(0,   150, 220, a // 3))
        painter.setBrush(core)
        painter.drawEllipse(_CX - r, _CY - r, _DOT, _DOT)

        # 3. Microphone active indicator – a 3-px green dot, bottom-right
        #    Only shown when mic is enabled; contributes < 1 px visually
        if self._mic_active:
            painter.setBrush(QColor(0, 255, 136, 230))
            painter.drawEllipse(_CX + 4, _CY + 4, 3, 3)

        painter.end()

    # ------------------------------------------------------------------ #
    #  Mouse events – drag + click
    # ------------------------------------------------------------------ #

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_offset = event.position().toPoint()
            self._dragging    = False

    def mouseMoveEvent(self, event):
        if not (event.buttons() & Qt.MouseButton.LeftButton):
            return
        delta = event.position().toPoint() - self._drag_offset
        if not self._dragging and delta.manhattanLength() > 4:
            self._dragging = True
        if self._dragging:
            screen = QApplication.primaryScreen().availableGeometry()
            nx = max(screen.left(), min(self.x() + delta.x(), screen.right()  - _WIN))
            ny = max(screen.top(),  min(self.y() + delta.y(), screen.bottom() - _WIN))
            self.move(nx, ny)

    def mouseReleaseEvent(self, event):
        if event.button() != Qt.MouseButton.LeftButton:
            return
        if self._dragging:
            self._config.set_int("orb_x", self.x())
            self._config.set_int("orb_y", self.y())
            self.position_changed.emit(self.x(), self.y())
        else:
            self.clicked.emit()
        self._dragging = False

    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.double_clicked.emit()

    # ------------------------------------------------------------------ #
    #  Public API
    # ------------------------------------------------------------------ #

    def set_mic_status(self, enabled: bool):
        """Update the mic indicator dot on the orb."""
        self._mic_active = enabled
        self.update()

    def save_position(self):
        """Persist current position to config (called on clean exit)."""
        self._config.set_int("orb_x", self.x())
        self._config.set_int("orb_y", self.y())
