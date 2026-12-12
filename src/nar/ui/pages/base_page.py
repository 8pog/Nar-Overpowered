"""Base scrollable page template with consistent 8px grid spacing."""

from __future__ import annotations

from PySide6.QtWidgets import QLabel, QScrollArea, QVBoxLayout, QWidget


class BasePage(QScrollArea):
    def __init__(self, title: str, subtitle: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWidgetResizable(True)
        self._container = QWidget()
        self.setWidget(self._container)

        self.main_layout = QVBoxLayout(self._container)
        self.main_layout.setContentsMargins(24, 20, 24, 24)
        self.main_layout.setSpacing(16)

        self.title_lbl = QLabel(title)
        self.title_lbl.setObjectName("PageTitle")
        self.main_layout.addWidget(self.title_lbl)

        self.subtitle_lbl = QLabel(subtitle)
        self.subtitle_lbl.setObjectName("MutedText")
        self.subtitle_lbl.setWordWrap(True)
        self.main_layout.addWidget(self.subtitle_lbl)

    def set_header(self, title: str, subtitle: str) -> None:
        self.title_lbl.setText(title)
        self.subtitle_lbl.setText(subtitle)
