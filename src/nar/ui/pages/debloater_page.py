"""Bloatware Remover page with search, scope confirmation, and post-removal verification."""

from __future__ import annotations

from collections.abc import Callable

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QWidget,
)

from nar.core.models import OperationResult
from nar.modules.debloater import BloatwareManager, InstalledPackageInfo, PackageCategory
from nar.ui.components.widgets import NarCard
from nar.ui.pages.base_page import BasePage


class DebloaterPage(BasePage):
    def __init__(
        self,
        manager: BloatwareManager,
        on_result: Callable[[OperationResult], None],
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(
            "Bloatware Remover",
            "Exact package-identity removal with current-user default, protected component lock, and post-removal verification.",
            parent,
        )
        self.manager = manager
        self.on_result = on_result
        self._packages: list[InstalledPackageInfo] = []

        bar = NarCard()
        row = QHBoxLayout()
        self.search_box = QLineEdit()
        self.search_box.setPlaceholderText("Search installed packages by name or publisher...")
        self.search_box.textChanged.connect(self._render_table)
        row.addWidget(self.search_box, 1)

        self.chk_all_users = QCheckBox("All Users (Admin)")
        row.addWidget(self.chk_all_users)

        btn_scan = QPushButton("Scan Installed Apps")
        btn_scan.setObjectName("PrimaryButton")
        btn_scan.clicked.connect(self.scan)
        row.addWidget(btn_scan)

        self.btn_remove = QPushButton("Remove Selected")
        self.btn_remove.setObjectName("DangerButton")
        self.btn_remove.clicked.connect(self.remove_selected)
        row.addWidget(self.btn_remove)
        bar.layout_box.addLayout(row)
        self.main_layout.addWidget(bar)

        self.table = QTableWidget(0, 6)
        self.table.setHorizontalHeaderLabels(
            ["Select", "Application", "Package Identity", "Version", "Category", "Reinstall Hint"]
        )
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        self.main_layout.addWidget(self.table, 1)

        self.status_lbl = QLabel("Click 'Scan Installed Apps' to inspect installed Appx packages.")
        self.status_lbl.setObjectName("MutedText")
        self.main_layout.addWidget(self.status_lbl)

    def scan(self) -> None:
        ok, items, err = self.manager.scan_packages(all_users=self.chk_all_users.isChecked())
        if not ok:
            self.status_lbl.setText(err)
            self._packages = []
            self._render_table()
            return
        self._packages = items
        self.status_lbl.setText(f"Detected {len(items)} packages.")
        self._render_table()

    def _render_table(self) -> None:
        q = self.search_box.text().strip().lower()
        filtered = [
            p
            for p in self._packages
            if not q or q in p.display_name.lower() or q in p.name.lower() or q in p.publisher.lower()
        ]
        self.table.setRowCount(len(filtered))
        for row_idx, pkg in enumerate(filtered):
            chk = QTableWidgetItem()
            chk.setFlags(
                Qt.ItemFlag.ItemIsUserCheckable | Qt.ItemFlag.ItemIsEnabled
                if pkg.eligible_for_removal
                else Qt.ItemFlag.NoItemFlags
            )
            chk.setCheckState(Qt.CheckState.Unchecked)
            chk.setData(Qt.ItemDataRole.UserRole, pkg)
            self.table.setItem(row_idx, 0, chk)
            self.table.setItem(row_idx, 1, QTableWidgetItem(pkg.display_name))
            self.table.setItem(row_idx, 2, QTableWidgetItem(pkg.name))
            self.table.setItem(row_idx, 3, QTableWidgetItem(pkg.version))
            cat_item = QTableWidgetItem(pkg.category.value.upper())
            self.table.setItem(row_idx, 4, cat_item)
            self.table.setItem(row_idx, 5, QTableWidgetItem(pkg.reinstall_hint))

    def remove_selected(self) -> None:
        selected: list[InstalledPackageInfo] = []
        for r in range(self.table.rowCount()):
            item = self.table.item(r, 0)
            if item and item.checkState() == Qt.CheckState.Checked:
                pkg = item.data(Qt.ItemDataRole.UserRole)
                if isinstance(pkg, InstalledPackageInfo) and pkg.category != PackageCategory.PROTECTED:
                    selected.append(pkg)
        if not selected:
            self.on_result(OperationResult(False, "debloater", "No eligible packages selected."))
            return

        all_users = self.chk_all_users.isChecked()
        all_users_confirmed = False
        if all_users:
            reply = QMessageBox.warning(
                self,
                "Confirm All-Users Removal",
                f"You are about to remove {len(selected)} package(s) for ALL users on this PC. Proceed?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            if reply != QMessageBox.StandardButton.Yes:
                return
            all_users_confirmed = True

        ok_cnt = 0
        for pkg in selected:
            res = self.manager.remove_package(
                pkg.package_full_name, pkg.name, all_users=all_users, all_users_confirmed=all_users_confirmed
            )
            if res.success:
                ok_cnt += 1
            else:
                self.on_result(res)
        self.on_result(
            OperationResult(
                ok_cnt == len(selected),
                "debloater",
                f"Removed and verified {ok_cnt}/{len(selected)} package(s).",
            )
        )
        self.scan()
