"""NAR Gaming Mode UI page."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from PySide6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QWidget,
)

from nar.core.models import AppSettings, OperationResult
from nar.modules.gaming import BUILTIN_GAME_PROFILES, GamingModeManager
from nar.ui.components.widgets import NarCard, StatusBadge
from nar.ui.pages.base_page import BasePage


class GamingPage(BasePage):
    def __init__(
        self,
        gaming: GamingModeManager,
        settings: AppSettings,
        on_result: Callable[[OperationResult], None],
        on_session_changed: Callable[[bool], None],
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(
            "NAR Gaming Mode",
            "Frame-time stability, allowlisted background management, and automatic post-session restoration.",
            parent,
        )
        self.gaming = gaming
        self.settings = settings
        self.on_result = on_result
        self.on_session_changed = on_session_changed

        notice = NarCard(elevated=True)
        n_lbl = QLabel(
            "Safety Guarantee: NAR Gaming Mode never injects into games, reads game memory, "
            "modifies anti-cheat (VAC/Vanguard/EAC/FACEIT), or disables Defender/Firewall. "
            "No unsupported FPS gains are claimed."
        )
        n_lbl.setWordWrap(True)
        notice.layout_box.addWidget(n_lbl)
        self.main_layout.addWidget(notice)

        ctrl_card = NarCard()
        top_row = QHBoxLayout()
        top_row.addWidget(QLabel("Game Profile:"))
        self.game_combo = QComboBox()
        for gid, prof in BUILTIN_GAME_PROFILES.items():
            self.game_combo.addItem(prof.name, gid)
        self.game_combo.currentIndexChanged.connect(self._refresh_profile_notes)
        top_row.addWidget(self.game_combo, 1)
        self.session_badge = StatusBadge("IDLE", "#B6B6B6")
        top_row.addWidget(self.session_badge)
        ctrl_card.layout_box.addLayout(top_row)

        exe_row = QHBoxLayout()
        exe_row.addWidget(QLabel("Custom Exe Path:"))
        self.exe_input = QLineEdit()
        self.exe_input.setPlaceholderText("Optional path to game .exe for auto-detection")
        exe_row.addWidget(self.exe_input, 1)
        btn_browse = QPushButton("Browse")
        btn_browse.clicked.connect(self._browse_exe)
        exe_row.addWidget(btn_browse)
        ctrl_card.layout_box.addLayout(exe_row)

        self.notes_lbl = QLabel()
        self.notes_lbl.setObjectName("MutedText")
        self.notes_lbl.setWordWrap(True)
        ctrl_card.layout_box.addWidget(self.notes_lbl)

        btn_row = QHBoxLayout()
        self.btn_start = QPushButton("Activate Gaming Mode")
        self.btn_start.setObjectName("PrimaryButton")
        self.btn_start.clicked.connect(self._start_session)
        btn_row.addWidget(self.btn_start)

        self.btn_end = QPushButton("End Session & Restore")
        self.btn_end.setEnabled(False)
        self.btn_end.clicked.connect(self._end_session)
        btn_row.addWidget(self.btn_end)

        btn_detect = QPushButton("Detect Running Game")
        btn_detect.clicked.connect(self._detect_running)
        btn_row.addWidget(btn_detect)
        ctrl_card.layout_box.addLayout(btn_row)
        self.main_layout.addWidget(ctrl_card)

        allow_card = NarCard()
        allow_title = QLabel("Protected Allowlist (Never Closed or Throttled)")
        allow_title.setObjectName("SectionTitle")
        allow_card.layout_box.addWidget(allow_title)
        allow_lbl = QLabel(", ".join(self.settings.gaming_allowlist))
        allow_lbl.setObjectName("MutedText")
        allow_lbl.setWordWrap(True)
        allow_card.layout_box.addWidget(allow_lbl)
        self.main_layout.addWidget(allow_card)

        bench_card = NarCard()
        bench_title = QLabel("External Benchmark Comparison (PresentMon / CapFrameX CSV or JSON)")
        bench_title.setObjectName("SectionTitle")
        bench_card.layout_box.addWidget(bench_title)
        b_row = QHBoxLayout()
        btn_imp = QPushButton("Import Benchmark Log")
        btn_imp.clicked.connect(self._import_benchmark)
        b_row.addWidget(btn_imp)
        self.bench_lbl = QLabel("No benchmark log loaded.")
        self.bench_lbl.setObjectName("MutedText")
        b_row.addWidget(self.bench_lbl, 1)
        bench_card.layout_box.addLayout(b_row)
        self.main_layout.addWidget(bench_card)

        self.main_layout.addStretch(1)
        self._refresh_profile_notes()

    def _refresh_profile_notes(self) -> None:
        gid = self.game_combo.currentData()
        prof = BUILTIN_GAME_PROFILES.get(gid)
        if prof:
            self.notes_lbl.setText(f"Executables: {', '.join(prof.executables) or 'Custom'}  |  {prof.notes}")

    def _browse_exe(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, "Select Game Executable", "", "Executables (*.exe);;All Files (*)"
        )
        if path:
            self.exe_input.setText(path)

    def _detect_running(self) -> None:
        found = self.gaming.detect_running_game()
        if found:
            idx = self.game_combo.findData(found.id)
            if idx >= 0:
                self.game_combo.setCurrentIndex(idx)
            self.on_result(OperationResult(True, "gaming_detect", f"Detected running game: {found.name}"))
        else:
            self.on_result(
                OperationResult(True, "gaming_detect", "No supported game process currently running.")
            )

    def _start_session(self) -> None:
        gid = self.game_combo.currentData()
        prof = BUILTIN_GAME_PROFILES[gid]
        if self.exe_input.text().strip():
            prof.custom_path = self.exe_input.text().strip()
        from PySide6.QtWidgets import QMessageBox

        text = (
            "تفعيل جلسة عالية الأداء مع حفظ خطة الطاقة وإعدادات تسارع الماوس؟"
            if self.layoutDirection().name == "RightToLeft"
            else "Start a performance session with a backup of the power plan and mouse acceleration settings?"
        )
        if (
            QMessageBox.question(
                self,
                "NAR",
                text,
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            != QMessageBox.StandardButton.Yes
        ):
            return
        res = self.gaming.activate_session(prof, self.settings.gaming_allowlist)
        self.on_result(res)
        if res.success:
            self.session_badge.set_badge("ACTIVE", "#22C55E")
            self.btn_start.setEnabled(False)
            self.btn_end.setEnabled(True)
            self.on_session_changed(True)

    def _end_session(self) -> None:
        res = self.gaming.end_session_and_restore()
        self.on_result(res)
        if not res.success:
            return
        self.session_badge.set_badge("IDLE", "#B6B6B6")
        self.btn_start.setEnabled(True)
        self.btn_end.setEnabled(False)
        self.on_session_changed(False)

    def _import_benchmark(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, "Import Frame-Time Log", "", "Benchmark Logs (*.csv *.json)"
        )
        if not path:
            return
        res, summary = self.gaming.import_benchmark_log(Path(path))
        self.on_result(res)
        if summary:
            self.bench_lbl.setText(
                f"{summary.source_file}: {summary.sample_count} samples | "
                f"Avg FPS: {summary.avg_fps} | 1% Low: {summary.one_percent_low_fps} | "
                f"Avg Frame Time: {summary.avg_frametime_ms} ms"
            )
