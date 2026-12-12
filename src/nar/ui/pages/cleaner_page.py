"""Safe System Cleaner UI page."""

from __future__ import annotations

from collections.abc import Callable

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QWidget,
)

from nar.core.models import OperationResult
from nar.modules.cleaner import CleanCategoryEstimate, SystemCleaner
from nar.ui.components.widgets import NarCard
from nar.ui.pages.base_page import BasePage


class CleanerPage(BasePage):
    def __init__(
        self,
        cleaner: SystemCleaner,
        on_result: Callable[[OperationResult], None],
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(
            "Safe System Cleaner",
            "Scan, preview, and clean verified temporary/cache paths. Never touches personal files, Event Logs, or Prefetch.",
            parent,
        )
        self.cleaner = cleaner
        self.on_result = on_result
        self._estimates: list[CleanCategoryEstimate] = []

        bar = NarCard()
        row = QHBoxLayout()
        btn_scan = QPushButton("Scan Recoverable Storage")
        btn_scan.setObjectName("PrimaryButton")
        btn_scan.clicked.connect(self.scan)
        row.addWidget(btn_scan)

        self.btn_clean = QPushButton("Clean Selected Categories")
        self.btn_clean.setObjectName("DangerButton")
        self.btn_clean.setEnabled(False)
        self.btn_clean.clicked.connect(self.clean_selected)
        row.addWidget(self.btn_clean)

        self.summary_lbl = QLabel("Ready to scan.")
        self.summary_lbl.setObjectName("MutedText")
        row.addWidget(self.summary_lbl, 1)
        bar.layout_box.addLayout(row)
        self.main_layout.addWidget(bar)

        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(["Select", "Category", "Files", "Estimated Size"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        self.main_layout.addWidget(self.table, 1)

    def scan(self) -> None:
        self._estimates = self.cleaner.scan()
        self.table.setRowCount(len(self._estimates))
        total_bytes = 0
        for idx, est in enumerate(self._estimates):
            total_bytes += est.total_bytes
            chk = QTableWidgetItem()
            chk.setFlags(Qt.ItemFlag.ItemIsUserCheckable | Qt.ItemFlag.ItemIsEnabled)
            chk.setCheckState(Qt.CheckState.Checked if est.file_count > 0 else Qt.CheckState.Unchecked)
            chk.setData(Qt.ItemDataRole.UserRole, est.id)
            self.table.setItem(idx, 0, chk)
            self.table.setItem(idx, 1, QTableWidgetItem(f"{est.title} — {est.description}"))
            self.table.setItem(idx, 2, QTableWidgetItem(str(est.file_count)))
            self.table.setItem(idx, 3, QTableWidgetItem(f"{est.total_bytes / (1024 * 1024):.2f} MB"))

        self.summary_lbl.setText(f"Estimated recoverable: {total_bytes / (1024 * 1024):.2f} MB")
        self.btn_clean.setEnabled(True)

    def clean_selected(self) -> None:
        ids = []
        for r in range(self.table.rowCount()):
            item = self.table.item(r, 0)
            if item and item.checkState() == Qt.CheckState.Checked:
                ids.append(str(item.data(Qt.ItemDataRole.UserRole)))
        if not ids:
            self.on_result(OperationResult(False, "cleaner", "No categories selected."))
            return
        reply = QMessageBox.question(
            self,
            "Confirm Cleanup",
            f"Clean {len(ids)} selected temporary/cache category(ies)? Locked files will be skipped safely.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return
        res = self.cleaner.clean_categories(ids)
        self.summary_lbl.setText(res.message)
        self.on_result(res)
        self.scan()
