"""Reusable NAR UI components: Cards, Badges, Sparkline graphs, and Tweak cards."""

from __future__ import annotations

from collections.abc import Callable

from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from nar.core.models import FeatureStatus, PrivilegeLevel, RiskLevel, TweakDefinition, TweakRuntimeState


class NarCard(QFrame):
    def __init__(self, parent: QWidget | None = None, elevated: bool = False) -> None:
        super().__init__(parent)
        self.setObjectName("ElevatedCard" if elevated else "Card")
        self.setProperty("card", True)
        self.layout_box = QVBoxLayout(self)
        self.layout_box.setContentsMargins(16, 16, 16, 16)
        self.layout_box.setSpacing(8)


class StatusBadge(QLabel):
    def __init__(self, text: str = "", color_hex: str = "#60A5FA", parent: QWidget | None = None) -> None:
        super().__init__(text, parent)
        self.set_badge(text, color_hex)

    def set_badge(self, text: str, color_hex: str) -> None:
        self.setText(text)
        self.setStyleSheet(
            f"background-color: #22{color_hex.lstrip('#')}; color: {color_hex}; "
            f"border: 1px solid #66{color_hex.lstrip('#')}; border-radius: 8px; "
            f"padding: 2px 8px; font-size: 11px; font-weight: 700;"
        )


class SparklineWidget(QWidget):
    """Lightweight QPainter historical line graph for CPU/RAM telemetry."""

    def __init__(self, line_color: str = "#FF6500", parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._values: list[float] = []
        self._color = QColor(line_color)
        self.setMinimumHeight(44)
        self.setMaximumHeight(56)

    def set_values(self, values: list[float], color_hex: str | None = None) -> None:
        self.setMouseTracking(True)
        self._values = list(values)
        if color_hex:
            self._color = QColor(color_hex)
        self.update()

    def mouseMoveEvent(self, event):
        from PySide6.QtWidgets import QToolTip

        if self._values:
            idx = round(max(0, min(1, event.position().x() / max(1, self.width()))) * (len(self._values) - 1))
            QToolTip.showText(event.globalPosition().toPoint(), f"{self._values[idx]:.1f}%", self)

    def paintEvent(self, event) -> None:
        if len(self._values) < 2:
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        w = self.width() - 4
        h = self.height() - 6
        if w <= 0 or h <= 0:
            return
        path = QPainterPath()
        n = len(self._values)
        for idx, val in enumerate(self._values):
            x = 2 + (idx / max(1, n - 1)) * w
            clamped = max(0.0, min(100.0, float(val)))
            y = 3 + h * (1.0 - clamped / 100.0)
            if idx == 0:
                path.moveTo(x, y)
            else:
                path.lineTo(x, y)
        pen = QPen(self._color, 2.0)
        painter.setPen(pen)
        painter.drawPath(path)
        painter.end()


class TweakRowCard(NarCard):
    """Rich tweak card displaying full metadata, state, and Apply/Restore actions."""

    def __init__(
        self,
        tweak: TweakDefinition,
        state: TweakRuntimeState,
        on_apply: Callable[[TweakDefinition], None],
        on_restore: Callable[[TweakDefinition], None],
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.tweak = tweak

        top = QHBoxLayout()
        top.setSpacing(8)
        title = QLabel(tweak.title_key)
        title.setWordWrap(True)
        title.setObjectName("SectionTitle")
        top.addWidget(title, 1)

        self.status_badge = StatusBadge()
        top.addWidget(self.status_badge)

        risk_colors = {
            RiskLevel.SAFE: "#22C55E",
            RiskLevel.LOW: "#60A5FA",
            RiskLevel.MODERATE: "#F59E0B",
            RiskLevel.HIGH: "#EF4444",
            RiskLevel.PROTECTED: "#FF6500",
        }
        top.addWidget(StatusBadge(tweak.risk.value.upper(), risk_colors.get(tweak.risk, "#B6B6B6")))

        if tweak.privilege == PrivilegeLevel.ADMIN:
            top.addWidget(StatusBadge("ADMIN", "#F59E0B"))
        if tweak.restart_required:
            top.addWidget(StatusBadge("RESTART", "#60A5FA"))
        self.layout_box.addLayout(top)

        desc = QLabel(tweak.desc_key)
        desc.setWordWrap(True)
        self.layout_box.addWidget(desc)

        meta = QLabel(
            f"Benefit: {tweak.benefit_key}  |  Trade-off: {tweak.disadvantage_key}\n"
            f"Builds: {tweak.supported_builds}  |  Source: {tweak.justification}"
        )
        meta.setObjectName("MutedText")
        meta.setWordWrap(True)
        self.layout_box.addWidget(meta)

        bottom = QHBoxLayout()
        self.state_lbl = QLabel()
        self.state_lbl.setObjectName("MutedText")
        bottom.addWidget(self.state_lbl, 1)

        self.btn_restore = QPushButton("Restore")
        self.btn_restore.clicked.connect(lambda: on_restore(self.tweak))
        bottom.addWidget(self.btn_restore)

        self.btn_apply = QPushButton("Apply")
        self.btn_apply.setObjectName("PrimaryButton")
        self.btn_apply.clicked.connect(lambda: on_apply(self.tweak))
        bottom.addWidget(self.btn_apply)
        self.layout_box.addLayout(bottom)

        self.update_state(state)

    def update_state(self, state: TweakRuntimeState) -> None:
        color_map = {
            FeatureStatus.ENABLED: "#22C55E",
            FeatureStatus.DISABLED: "#B6B6B6",
            FeatureStatus.UNSUPPORTED: "#666666",
            FeatureStatus.NOT_INSTALLED: "#666666",
            FeatureStatus.MANAGED_BY_ORG: "#F59E0B",
            FeatureStatus.RESTART_REQUIRED: "#60A5FA",
            FeatureStatus.UNKNOWN: "#60A5FA",
        }
        self.status_badge.set_badge(
            state.status.value.replace("_", " ").upper(), color_map.get(state.status, "#B6B6B6")
        )
        self.state_lbl.setText(
            f"Current: {state.current_value_label}  ->  Proposed: {state.proposed_value_label}"
        )
        self.btn_apply.setEnabled(state.can_modify)
        self.btn_restore.setEnabled(state.can_modify and self.tweak.reversible)
