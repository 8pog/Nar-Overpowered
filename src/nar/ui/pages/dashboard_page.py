"""Dashboard page: Live hardware telemetry, sparkline graphs, Quick Scan, and quick actions."""

from __future__ import annotations

from collections.abc import Callable

from PySide6.QtWidgets import (
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from nar.modules.cleaner import SystemCleaner
from nar.modules.dashboard import run_quick_scan
from nar.monitoring.telemetry import SystemTelemetry
from nar.recovery.engine import BackupRecoveryEngine
from nar.ui.components.widgets import NarCard, SparklineWidget, StatusBadge
from nar.ui.pages.base_page import BasePage


class DashboardPage(BasePage):
    def __init__(
        self,
        cleaner: SystemCleaner,
        recovery: BackupRecoveryEngine,
        on_navigate: Callable[[str], None],
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(
            "System Overview", "Real-time hardware telemetry, health checks, and quick controls", parent
        )
        self.cleaner = cleaner
        self.recovery = recovery
        self.on_navigate = on_navigate
        self._last_telemetry: SystemTelemetry | None = None

        from nar.core.paths import get_asset_path
        from PySide6.QtGui import QPixmap
        from PySide6.QtCore import Qt

        self.hero = QLabel()
        self.hero.setMinimumHeight(134)
        self.hero.setMaximumHeight(180)
        from PySide6.QtWidgets import QSizePolicy

        self.hero.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
        self.hero.setScaledContents(True)
        self.hero.setPixmap(QPixmap(str(get_asset_path("branding", "panel.jpg"))))
        self.main_layout.insertWidget(0, self.hero)
        # Top telemetry grid (CPU, GPU, RAM, Storage)
        grid = QGridLayout()
        grid.setSpacing(16)

        self.cpu_card = NarCard()
        self.cpu_title = QLabel("CPU")
        self.cpu_title.setObjectName("MutedText")
        self.cpu_val = QLabel("—")
        self.cpu_val.setObjectName("PageTitle")
        self.cpu_sub = QLabel("Detecting...")
        self.cpu_sub.setObjectName("MutedText")
        self.cpu_sub.setWordWrap(True)
        self.cpu_spark = SparklineWidget("#FF6500")
        self.cpu_card.layout_box.addWidget(self.cpu_title)
        self.cpu_card.layout_box.addWidget(self.cpu_val)
        self.cpu_card.layout_box.addWidget(self.cpu_sub)
        self.cpu_card.layout_box.addWidget(self.cpu_spark)
        grid.addWidget(self.cpu_card, 0, 0)

        self.gpu_card = NarCard()
        self.gpu_title = QLabel("GPU")
        self.gpu_title.setObjectName("MutedText")
        self.gpu_val = QLabel("Unavailable")
        self.gpu_val.setObjectName("PageTitle")
        self.gpu_sub = QLabel("No telemetry sensor detected")
        self.gpu_sub.setObjectName("MutedText")
        self.gpu_sub.setWordWrap(True)
        self.gpu_card.layout_box.addWidget(self.gpu_title)
        self.gpu_card.layout_box.addWidget(self.gpu_val)
        self.gpu_card.layout_box.addWidget(self.gpu_sub)
        self.gpu_spark = SparklineWidget()
        self.gpu_card.layout_box.addWidget(self.gpu_spark)
        grid.addWidget(self.gpu_card, 0, 1)

        self.ram_card = NarCard()
        self.ram_title = QLabel("Memory")
        self.ram_title.setObjectName("MutedText")
        self.ram_val = QLabel("—")
        self.ram_val.setObjectName("PageTitle")
        self.ram_sub = QLabel("0 / 0 GB")
        self.ram_sub.setObjectName("MutedText")
        self.ram_spark = SparklineWidget("#60A5FA")
        self.ram_card.layout_box.addWidget(self.ram_title)
        self.ram_card.layout_box.addWidget(self.ram_val)
        self.ram_card.layout_box.addWidget(self.ram_sub)
        self.ram_card.layout_box.addWidget(self.ram_spark)
        grid.addWidget(self.ram_card, 0, 2)

        self.disk_card = NarCard()
        self.disk_title = QLabel("Storage")
        self.disk_title.setObjectName("MutedText")
        self.disk_val = QLabel("—")
        self.disk_val.setObjectName("PageTitle")
        self.disk_sub = QLabel("0 / 0 GB")
        self.disk_sub.setObjectName("MutedText")
        self.disk_bar = QProgressBar()
        self.disk_bar.setTextVisible(False)
        self.disk_card.layout_box.addWidget(self.disk_title)
        self.disk_card.layout_box.addWidget(self.disk_val)
        self.disk_card.layout_box.addWidget(self.disk_sub)
        self.disk_card.layout_box.addWidget(self.disk_bar)
        self.disk_card.layout_box.addStretch(1)
        grid.addWidget(self.disk_card, 0, 3)

        for col in range(4):
            grid.setColumnStretch(col, 1)
        self.ram_sub.setWordWrap(True)
        self.disk_sub.setWordWrap(True)
        self.main_layout.addLayout(grid)

        # OS / Power row
        info_row = QHBoxLayout()
        info_row.setSpacing(16)

        self.os_card = NarCard()
        self.os_lbl = QLabel("System & Build")
        self.os_lbl.setObjectName("SectionTitle")
        self.os_detail = QLabel("Loading...")
        self.os_detail.setObjectName("MutedText")
        self.os_detail.setWordWrap(True)
        self.os_card.layout_box.addWidget(self.os_lbl)
        self.os_card.layout_box.addWidget(self.os_detail)
        info_row.addWidget(self.os_card, 1)

        self.power_card = NarCard()
        self.power_lbl = QLabel("Power, Battery & Snapshots")
        self.power_lbl.setObjectName("SectionTitle")
        self.power_detail = QLabel("Loading...")
        self.power_detail.setObjectName("MutedText")
        self.power_detail.setWordWrap(True)
        self.power_card.layout_box.addWidget(self.power_lbl)
        self.power_card.layout_box.addWidget(self.power_detail)
        info_row.addWidget(self.power_card, 1)

        self.main_layout.addLayout(info_row)

        # Quick Scan card
        self.scan_card = NarCard()
        scan_hdr = QHBoxLayout()
        scan_title = QLabel("Quick Scan & System Health")
        scan_title.setObjectName("SectionTitle")
        scan_hdr.addWidget(scan_title, 1)
        self.btn_quick_scan = QPushButton("Run Read-Only Quick Scan")
        self.btn_quick_scan.setObjectName("PrimaryButton")
        self.btn_quick_scan.setEnabled(False)
        self.btn_quick_scan.clicked.connect(self.run_scan)
        scan_hdr.addWidget(self.btn_quick_scan)
        self.scan_card.layout_box.addLayout(scan_hdr)

        self.scan_results_box = QVBoxLayout()
        self.scan_results_box.setSpacing(8)
        self.scan_hint = QLabel(
            "Click 'Run Read-Only Quick Scan' to inspect storage, memory, pending restarts, and backup journal integrity."
        )
        self.scan_hint.setObjectName("MutedText")
        self.scan_hint.setWordWrap(True)
        self.scan_results_box.addWidget(self.scan_hint)
        self.scan_card.layout_box.addLayout(self.scan_results_box)
        self.main_layout.addWidget(self.scan_card)

        # Quick Launch Modules
        quick_card = NarCard()
        ql_title = QLabel("Quick Launch")
        ql_title.setObjectName("SectionTitle")
        quick_card.layout_box.addWidget(ql_title)

        ql_row = QGridLayout()
        ql_row.setSpacing(12)
        for pid, label in [
            ("performance", "Recommended Tweaks"),
            ("gaming", "Gaming Mode"),
            ("cleaner", "System Cleanup"),
            ("startup", "Startup Manager"),
            ("recovery", "Recovery"),
        ]:
            b = QPushButton(label)
            b.clicked.connect(lambda _=False, target=pid: self.on_navigate(target))
            i = ql_row.count()
            ql_row.addWidget(b, i // 3, i % 3)
        quick_card.layout_box.addLayout(ql_row)
        self.main_layout.addWidget(quick_card)
        self.main_layout.addStretch(1)

    def update_telemetry(self, t: SystemTelemetry) -> None:
        self._last_telemetry = t
        self.cpu_val.setText(f"{t.cpu_percent:.0f}%")
        temp_str = f" | {t.cpu_temp_c:.0f}°C" if t.cpu_temp_c is not None else ""
        self.cpu_sub.setText(f"{t.cpu_model[:42]}{temp_str}")
        self.cpu_spark.set_values(t.cpu_history)

        if t.gpu_percent is not None and hasattr(self, "gpu_spark"):
            self.gpu_spark.set_values((self.gpu_spark._values + [t.gpu_percent])[-45:])
        if t.gpu_model:
            self.gpu_val.setText(f"{t.gpu_percent:.0f}%" if t.gpu_percent is not None else "Active")
            g_temp = f" | {t.gpu_temp_c:.0f}°C" if t.gpu_temp_c is not None else ""
            self.gpu_sub.setText(f"{t.gpu_model}{g_temp}")
        else:
            self.gpu_val.setText("Unavailable")
            self.gpu_sub.setText("No supported GPU sensor detected")

        self.ram_val.setText(f"{t.ram_percent:.0f}%")
        self.ram_sub.setText(
            f"{t.ram_used_gb:.1f} / {t.ram_total_gb:.1f} GB ({t.ram_available_gb:.1f} GB free)"
        )
        self.ram_spark.set_values(t.ram_history)

        self.disk_val.setText(f"{t.storage_percent:.0f}%")
        self.disk_sub.setText(f"{t.storage_used_gb:.0f} / {t.storage_total_gb:.0f} GB used")
        self.disk_bar.setValue(int(min(100, t.storage_percent)))

        hrs, rem = divmod(t.uptime_seconds, 3600)
        mins = rem // 60
        self.os_detail.setText(
            f"OS: {t.env.edition} (Build {t.env.build_number or 'N/A'}) | Arch: {t.env.architecture}\n"
            f"Uptime: {hrs}h {mins}m | Processes: {t.process_count} | Pending Restart: {'Yes' if t.pending_restart else 'No'}"
        )

        batt_txt = (
            f"{t.battery_percent:.0f}% ({'Plugged In' if t.battery_plugged else 'On Battery'})"
            if t.battery_percent is not None
            else "Desktop / No Battery"
        )
        snaps = self.recovery.list_transactions()
        latest = snaps[0].description if snaps else "None yet"
        self.power_detail.setText(
            f"Power Plan: {t.active_power_plan} | Battery: {batt_txt}\n"
            f"Recovery Snapshots: {len(snaps)} | Latest: {latest}"
        )

    def run_scan(self) -> None:
        if self._last_telemetry is None:
            return
        while self.scan_results_box.count():
            item = self.scan_results_box.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        checks = run_quick_scan(self._last_telemetry, self.cleaner, self.recovery)
        sev_colors = {"good": "#22C55E", "warning": "#F59E0B", "info": "#60A5FA"}
        for chk in checks:
            row = QWidget()
            rl = QHBoxLayout(row)
            rl.setContentsMargins(0, 2, 0, 2)
            rl.addWidget(StatusBadge(chk.status_label, sev_colors.get(chk.severity, "#60A5FA")))
            lbl = QLabel(f"<b>{chk.title}:</b> {chk.explanation}")
            lbl.setWordWrap(True)
            rl.addWidget(lbl, 1)
            self.scan_results_box.addWidget(row)
