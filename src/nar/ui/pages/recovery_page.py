"""Backup & Recovery Engine UI page."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from PySide6.QtWidgets import (
    QFileDialog,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QWidget,
)

from nar.core.models import BackupTransaction, OperationResult
from nar.recovery.engine import BackupRecoveryEngine
from nar.ui.components.widgets import NarCard
from nar.ui.pages.base_page import BasePage


class RecoveryPage(BasePage):
    def __init__(
        self,
        recovery: BackupRecoveryEngine,
        on_result: Callable[[OperationResult], None],
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(
            "Backup & Recovery Engine",
            "Atomic pre-modification snapshots capturing exact original registry, service, and power-plan states.",
            parent,
        )
        self.recovery = recovery
        self.on_result = on_result
        self._txs: list[BackupTransaction] = []

        bar = NarCard()
        row = QHBoxLayout()
        btn_undo = QPushButton("Undo Last Operation")
        btn_undo.setObjectName("PrimaryButton")
        btn_undo.clicked.connect(self._undo_last)
        row.addWidget(btn_undo)

        btn_restore_sel = QPushButton("Restore Selected")
        btn_restore_sel.clicked.connect(self._restore_selected)
        row.addWidget(btn_restore_sel)

        btn_restore_all = QPushButton("Restore All NAR Changes")
        btn_restore_all.setObjectName("DangerButton")
        btn_restore_all.clicked.connect(self._restore_all)
        row.addWidget(btn_restore_all)

        btn_exp = QPushButton("Export Backup")
        btn_exp.clicked.connect(self._export)
        row.addWidget(btn_exp)

        btn_imp = QPushButton("Import Backup")
        btn_imp.clicked.connect(self._import)
        row.addWidget(btn_imp)
        bar.layout_box.addLayout(row)
        self.main_layout.addWidget(bar)

        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(
            ["Snapshot ID", "Timestamp (UTC)", "Module", "Description", "Status"]
        )
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.main_layout.addWidget(self.table, 1)

        self.status_lbl = QLabel()
        self.status_lbl.setObjectName("MutedText")
        self.main_layout.addWidget(self.status_lbl)
        self.refresh()

    def refresh(self) -> None:
        self._txs = self.recovery.list_transactions()
        self.table.setRowCount(len(self._txs))
        for idx, tx in enumerate(self._txs):
            self.table.setItem(idx, 0, QTableWidgetItem(tx.transaction_id))
            self.table.setItem(idx, 1, QTableWidgetItem(tx.timestamp[:19].replace("T", " ")))
            self.table.setItem(idx, 2, QTableWidgetItem(tx.module))
            self.table.setItem(idx, 3, QTableWidgetItem(tx.description))
            self.table.setItem(idx, 4, QTableWidgetItem(tx.status.upper()))
        interrupted = len([t for t in self._txs if t.status == "in_progress"])
        self.status_lbl.setText(
            f"{len(self._txs)} snapshot(s) stored | Interrupted operations: {interrupted}"
        )

    def _undo_last(self) -> None:
        self.on_result(self.recovery.undo_last())
        self.refresh()

    def _restore_selected(self) -> None:
        row = self.table.currentRow()
        if row < 0 or row >= len(self._txs):
            self.on_result(OperationResult(False, "recovery", "Select a snapshot row first."))
            return
        tx = self._txs[row]
        self.on_result(self.recovery.restore_transaction(tx.transaction_id))
        self.refresh()

    def _restore_all(self) -> None:
        reply = QMessageBox.warning(
            self,
            "Restore All NAR Changes",
            "Restore all reversible changes captured by NAR OVERPOWERED?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.on_result(self.recovery.restore_all_nar_changes())
            self.refresh()

    def _export(self) -> None:
        path, _ = QFileDialog.getSaveFileName(self, "Export Backup", "nar-backup.json", "JSON Files (*.json)")
        if path:
            self.on_result(self.recovery.export_backup(Path(path)))

    def _import(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Import Backup", "", "JSON Files (*.json)")
        if path:
            self.on_result(self.recovery.import_backup(Path(path)))
            self.refresh()
