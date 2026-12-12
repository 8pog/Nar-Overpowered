"""Ctrl+K Command Palette & Global Search dialog (Escape closes safely)."""

from __future__ import annotations

from collections.abc import Callable

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QVBoxLayout,
    QWidget,
)


class CommandPaletteDialog(QDialog):
    def __init__(
        self,
        entries: list[tuple[str, str, Callable[[], None]]],
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle("Command Palette (Ctrl+K)")
        self.setMinimumSize(560, 380)
        self._entries = entries

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(10)

        hint = QLabel("Navigate to any module or search tweaks (Esc to close)")
        hint.setObjectName("MutedText")
        layout.addWidget(hint)

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Type a page or tweak name...")
        self.search_input.textChanged.connect(self._filter)
        layout.addWidget(self.search_input)

        self.list_widget = QListWidget()
        self.list_widget.itemActivated.connect(self._activate)
        layout.addWidget(self.list_widget, 1)

        self._filter("")
        self.search_input.setFocus()

    def _filter(self, text: str) -> None:
        q = text.strip().lower()
        self.list_widget.clear()
        for idx, (label, category, _) in enumerate(self._entries):
            if not q or q in label.lower() or q in category.lower():
                item = QListWidgetItem(f"[{category}]  {label}")
                item.setData(Qt.ItemDataRole.UserRole, idx)
                self.list_widget.addItem(item)
        if self.list_widget.count() > 0:
            self.list_widget.setCurrentRow(0)

    def _activate(self, item: QListWidgetItem) -> None:
        idx = item.data(Qt.ItemDataRole.UserRole)
        if isinstance(idx, int) and 0 <= idx < len(self._entries):
            _, _, cb = self._entries[idx]
            self.accept()
            cb()

    def keyPressEvent(self, event) -> None:
        if event.key() == Qt.Key.Key_Escape:
            self.reject()
            return
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            cur = self.list_widget.currentItem()
            if cur:
                self._activate(cur)
                return
        super().keyPressEvent(event)
