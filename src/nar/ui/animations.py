"""Motion design helpers matching nar.best timing & cubic-bezier(0.22, 0.8, 0.22, 1)."""

from __future__ import annotations

from PySide6.QtCore import QEasingCurve, QPropertyAnimation
from PySide6.QtWidgets import QGraphicsOpacityEffect, QWidget

FAST_MS = 150
NORMAL_MS = 280
SLOW_MS = 550
INTRO_MS = 850


def nar_easing() -> QEasingCurve:
    return QEasingCurve(QEasingCurve.Type.OutCubic)


def animate_fade_in(widget: QWidget, duration_ms: int = NORMAL_MS, reduce_motion: bool = False) -> None:
    if reduce_motion or duration_ms <= 0:
        widget.setGraphicsEffect(None)
        return
    old = getattr(widget, "_nar_fade_anim", None)
    if old:
        old.stop()
        old.deleteLater()
    effect = QGraphicsOpacityEffect(widget)
    widget.setGraphicsEffect(effect)
    anim = QPropertyAnimation(effect, b"opacity", widget)
    anim.setDuration(duration_ms)
    anim.setStartValue(0.2)
    anim.setEndValue(1.0)
    anim.setEasingCurve(nar_easing())
    anim.finished.connect(lambda: widget.setGraphicsEffect(None))
    widget._nar_fade_anim = anim  # type: ignore[attr-defined]
    anim.start()
