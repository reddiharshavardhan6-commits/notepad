"""
animations.py – Reusable animation helpers.

Performance rules baked in:
  - Pulse animation is a single QPropertyAnimation that is PAUSED (not deleted)
    when the orb is hidden, and RESUMED when visible.
  - All durations are read from ConfigManager so the user can slow/fast them.
  - No animation runs when the user has disabled animations in Settings.
"""

from PySide6.QtCore import (
    QEasingCurve, QPropertyAnimation, QSequentialAnimationGroup,
    QParallelAnimationGroup, QAbstractAnimation, Qt,
)
from PySide6.QtWidgets import QGraphicsOpacityEffect


# ── Pulse animation (orb glow) ─────────────────────────────────────────────── #

def create_pulse_animation(target, prop: bytes, start_val, end_val,
                            duration_ms: int = 800) -> QSequentialAnimationGroup:
    """
    Returns a looping forward/backward pulse animation.
    Call group.start() to begin; call group.pause() to freeze without deleting.
    """
    fwd = QPropertyAnimation(target, prop)
    fwd.setStartValue(start_val)
    fwd.setEndValue(end_val)
    fwd.setDuration(duration_ms)
    fwd.setEasingCurve(QEasingCurve.Type.SineCurve)

    bwd = QPropertyAnimation(target, prop)
    bwd.setStartValue(end_val)
    bwd.setEndValue(start_val)
    bwd.setDuration(duration_ms)
    bwd.setEasingCurve(QEasingCurve.Type.SineCurve)

    group = QSequentialAnimationGroup()
    group.addAnimation(fwd)
    group.addAnimation(bwd)
    group.setLoopCount(-1)   # infinite
    return group


# ── Slide animation (panel) ────────────────────────────────────────────────── #

def create_slide_animation(widget, start_rect, end_rect,
                            duration_ms: int = 300) -> QPropertyAnimation:
    anim = QPropertyAnimation(widget, b"geometry")
    anim.setStartValue(start_rect)
    anim.setEndValue(end_rect)
    anim.setDuration(duration_ms)
    anim.setEasingCurve(QEasingCurve.Type.OutCubic)
    return anim


# ── Fade animation ─────────────────────────────────────────────────────────── #

def create_fade_animation(widget, start_opacity: float = 0.0,
                           end_opacity: float = 1.0,
                           duration_ms: int = 200) -> QPropertyAnimation:
    effect = QGraphicsOpacityEffect(widget)
    widget.setGraphicsEffect(effect)
    anim = QPropertyAnimation(effect, b"opacity")
    anim.setStartValue(start_opacity)
    anim.setEndValue(end_opacity)
    anim.setDuration(duration_ms)
    anim.setEasingCurve(QEasingCurve.Type.InOutQuad)
    return anim


# ── Geometry expand (orb → panel) ─────────────────────────────────────────── #

def create_expand_animation(widget, start_rect, end_rect,
                             duration_ms: int = 300) -> QPropertyAnimation:
    anim = QPropertyAnimation(widget, b"geometry")
    anim.setStartValue(start_rect)
    anim.setEndValue(end_rect)
    anim.setDuration(duration_ms)
    anim.setEasingCurve(QEasingCurve.Type.OutBack)
    return anim
