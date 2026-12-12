"""Optimization Profiles page with exact change preview and JSON import/export."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from PySide6.QtWidgets import (
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QTextEdit,
    QWidget,
)

from nar.core.models import OperationResult
from nar.modules.performance import BUILTIN_PROFILES, POWER_PLANS, PerformanceManager
from nar.ui.components.widgets import NarCard
from nar.ui.pages.base_page import BasePage


class ProfilesPage(BasePage):
    def __init__(
        self,
        perf_manager: PerformanceManager,
        on_result: Callable[[OperationResult], None],
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(
            "Optimization Profiles",
            "Preview every exact change before execution. Selecting a profile never modifies Windows silently.",
            parent,
        )
        self.perf = perf_manager
        self.on_result = on_result
        self._profiles = dict(BUILTIN_PROFILES)
        self._selected_key = "safe_optimization"

        split = QHBoxLayout()
        split.setSpacing(16)

        left_card = NarCard()
        left_card.layout_box.addWidget(QLabel("Available Profiles"))
        self.profile_list = QListWidget()
        for key, data in self._profiles.items():
            item = QListWidgetItem(data["name"])
            item.setData(256, key)
            self.profile_list.addItem(item)
        self.profile_list.currentItemChanged.connect(self._on_select)
        left_card.layout_box.addWidget(self.profile_list, 1)

        io_row = QHBoxLayout()
        btn_imp = QPushButton("Import JSON")
        btn_imp.clicked.connect(self._import_json)
        btn_exp = QPushButton("Export JSON")
        btn_exp.clicked.connect(self._export_json)
        io_row.addWidget(btn_imp)
        io_row.addWidget(btn_exp)
        left_card.layout_box.addLayout(io_row)
        split.addWidget(left_card, 1)

        right_card = NarCard()
        self.preview_title = QLabel("Proposed Changes")
        self.preview_title.setObjectName("SectionTitle")
        right_card.layout_box.addWidget(self.preview_title)

        self.preview_box = QTextEdit()
        self.preview_box.setReadOnly(True)
        right_card.layout_box.addWidget(self.preview_box, 1)

        self.btn_apply = QPushButton("Review & Apply Selected Profile")
        self.btn_apply.setObjectName("PrimaryButton")
        self.btn_apply.clicked.connect(self._apply_selected)
        right_card.layout_box.addWidget(self.btn_apply)
        split.addWidget(right_card, 2)

        self.main_layout.addLayout(split, 1)
        self.profile_list.setCurrentRow(0)

    def _on_select(self, current: QListWidgetItem | None) -> None:
        if not current:
            return
        key = current.data(256)
        self._selected_key = key
        prof = self._profiles[key]
        self.preview_title.setText(f"Proposed Changes — {prof['name']}")
        plan_label = POWER_PLANS.get(prof["power_plan"], ("", prof["power_plan"]))[1]
        lines = [
            f"Description: {prof['description']}",
            f"Target Power Plan: {plan_label}",
            "",
            "Tweaks included (all reversible via Backup & Recovery):",
        ]
        for tid in prof["tweak_ids"]:
            tw = self.perf.tweaks.get(tid)
            if tw:
                lines.append(f"  • {tw.title_key} [{tw.risk.value.upper()} | {tw.privilege.value}]")
        if not prof["tweak_ids"]:
            lines.append(
                "  (No tweaks selected yet — import a custom JSON profile or configure individually.)"
            )
        self.preview_box.setPlainText("\n".join(lines))

    def _apply_selected(self) -> None:
        prof = self._profiles[self._selected_key]
        results = self.perf.apply_profile(prof["tweak_ids"], prof["power_plan"])
        ok_count = sum(1 for r in results if r.success)
        summary = OperationResult(
            success=ok_count == len(results) and len(results) > 0,
            operation_id=f"profile:{self._selected_key}",
            message=f"Profile '{prof['name']}': {ok_count}/{len(results)} operations succeeded.",
            partial=0 < ok_count < len(results),
            verified=ok_count == len(results),
        )
        self.on_result(summary)

    def _import_json(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Import Profile JSON", "", "JSON Files (*.json)")
        if not path:
            return
        res, cleaned = self.perf.import_profile(Path(path))
        self.on_result(res)
        if res.success and cleaned:
            self._profiles["custom"] = cleaned
            self.profile_list.setCurrentRow(len(self._profiles) - 1)
            self._on_select(self.profile_list.currentItem())

    def _export_json(self) -> None:
        path, _ = QFileDialog.getSaveFileName(
            self, "Export Profile JSON", "nar-profile.json", "JSON Files (*.json)"
        )
        if not path:
            return
        prof = self._profiles[self._selected_key]
        res = self.perf.export_profile(
            Path(path), prof["name"], prof["description"], prof["power_plan"], prof["tweak_ids"]
        )
        self.on_result(res)
