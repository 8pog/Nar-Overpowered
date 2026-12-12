"""Reusable TweakListPage for Performance, AI Manager, Explorer, and Privacy & Security."""

from __future__ import annotations

from collections.abc import Callable

from PySide6.QtWidgets import (
    QComboBox,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QWidget,
)

from nar.core.models import OperationResult, TweakDefinition
from nar.modules.explorer import ExplorerManager
from nar.modules.performance import POWER_PLANS, PerformanceManager
from nar.modules.privacy import PrivacySecurityManager
from nar.modules.tweak_engine import TweakEngine
from nar.ui.components.widgets import NarCard, StatusBadge, TweakRowCard
from nar.ui.pages.base_page import BasePage


class TweakListPage(BasePage):
    def __init__(
        self,
        title: str,
        subtitle: str,
        tweaks: list[TweakDefinition],
        engine: TweakEngine,
        on_result: Callable[[OperationResult], None],
        perf_manager: PerformanceManager | None = None,
        explorer_manager: ExplorerManager | None = None,
        privacy_manager: PrivacySecurityManager | None = None,
        notice_banner: str | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(title, subtitle, parent)
        self.tweaks = tweaks
        self.engine = engine
        self.on_result = on_result
        self.perf_manager = perf_manager
        self.explorer_manager = explorer_manager
        self.privacy_manager = privacy_manager
        self.cards: dict[str, TweakRowCard] = {}

        if notice_banner:
            banner = NarCard(elevated=True)
            lbl = QLabel(notice_banner)
            lbl.setWordWrap(True)
            banner.layout_box.addWidget(lbl)
            self.main_layout.addWidget(banner)

        # Optional Power Plan header for Performance Center
        if perf_manager is not None:
            pwr_card = NarCard()
            row = QHBoxLayout()
            row.addWidget(QLabel("Active Power Plan:"), 0)
            self.power_combo = QComboBox()
            for key, (_, label) in POWER_PLANS.items():
                self.power_combo.addItem(label, key)
            row.addWidget(self.power_combo, 1)
            btn_pwr = QPushButton("Switch Power Plan")
            btn_pwr.setObjectName("PrimaryButton")
            btn_pwr.clicked.connect(self._apply_power_plan)
            row.addWidget(btn_pwr)
            pwr_card.layout_box.addLayout(row)
            self.main_layout.addWidget(pwr_card)

        # Optional Explorer visual layout & safe restart card
        if explorer_manager is not None:
            exp_card = NarCard()
            row = QHBoxLayout()
            preview = QLabel(
                "Layout Preview: Navigation Tree (This PC / Recycle Bin) + Compact View + Classic Context Menu"
            )
            preview.setObjectName("MutedText")
            preview.setWordWrap(True)
            row.addWidget(preview, 1)
            btn_restart = QPushButton("Restart Explorer")
            btn_restart.clicked.connect(self._confirm_restart_explorer)
            row.addWidget(btn_restart)
            exp_card.layout_box.addLayout(row)
            self.main_layout.addWidget(exp_card)

        # Optional Read-Only Security Posture section
        if privacy_manager is not None:
            sec_card = NarCard()
            sec_title = QLabel("Windows Security Posture (Read-Only — Always Preserved)")
            sec_title.setObjectName("SectionTitle")
            sec_card.layout_box.addWidget(sec_title)
            for item in privacy_manager.inspect_security_posture():
                r = QHBoxLayout()
                color = "#22C55E" if item.healthy else ("#F59E0B" if item.healthy is False else "#60A5FA")
                r.addWidget(StatusBadge(item.status, color))
                r.addWidget(QLabel(f"<b>{item.title}:</b> {item.detail}"), 1)
                sec_card.layout_box.addLayout(r)
            self.main_layout.addWidget(sec_card)

        from PySide6.QtWidgets import QLineEdit

        self.search = QLineEdit()
        self.search.setPlaceholderText("Filter controls")
        self.search.textChanged.connect(self.filter_cards)
        self.main_layout.addWidget(self.search)
        for tw in self.tweaks:
            state = self.engine.inspect_tweak(tw)
            card = TweakRowCard(tw, state, self._apply_one, self._restore_one)
            self.cards[tw.id] = card
            self.main_layout.addWidget(card)

        self.main_layout.addStretch(1)

    def filter_cards(self, query):
        for card in self.cards.values():
            text = " ".join(lbl.text() for lbl in card.findChildren(QLabel))
            card.setVisible(query.casefold() in text.casefold())

    def refresh_states(self) -> None:
        for tw in self.tweaks:
            if tw.id in self.cards:
                self.cards[tw.id].update_state(self.engine.inspect_tweak(tw))

    def _apply_one(self, tweak: TweakDefinition) -> None:
        ar = self.layoutDirection().name == "RightToLeft"
        title = self.window().studio.words.get(tweak.title_key, tweak.title_key) if ar else tweak.title_key
        if (
            QMessageBox.question(
                self,
                "NAR",
                ("تطبيق هذا التغيير؟\n" if ar else "Apply this change?\n") + title,
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            != QMessageBox.StandardButton.Yes
        ):
            return
        res = self.engine.apply_tweak(tweak, optimize=True)
        self.on_result(res)
        self.refresh_states()

    def _restore_one(self, tweak: TweakDefinition) -> None:
        res = self.engine.apply_tweak(tweak, optimize=False)
        self.on_result(res)
        self.refresh_states()

    def _apply_power_plan(self) -> None:
        if self.perf_manager:
            key = self.power_combo.currentData()
            res = self.perf_manager.set_power_plan(str(key))
            self.on_result(res)

    def _confirm_restart_explorer(self) -> None:
        if not self.explorer_manager:
            return
        reply = QMessageBox.warning(
            self,
            "Restart File Explorer",
            "Restarting File Explorer will close open folder windows and may interrupt active file transfers. Continue?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.on_result(self.explorer_manager.restart_explorer())
