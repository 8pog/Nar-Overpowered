"""Startup Manager & Services/Process Inspector pages."""

from __future__ import annotations

from collections.abc import Callable

from PySide6.QtWidgets import (
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QWidget,
)

from nar.core.models import OperationResult
from nar.modules.services import ServicesProcessManager
from nar.modules.startup import StartupEntry, StartupManager
from nar.ui.components.widgets import NarCard
from nar.ui.pages.base_page import BasePage


class StartupPage(BasePage):
    def __init__(
        self,
        manager: StartupManager,
        on_result: Callable[[OperationResult], None],
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(
            "Startup Manager",
            "Reversible control over user and machine startup entries. Security, drivers, and anti-cheat are protected.",
            parent,
        )
        self.manager = manager
        self.on_result = on_result
        self._entries: list[StartupEntry] = []

        bar = NarCard()
        row = QHBoxLayout()
        btn_scan = QPushButton("Scan Startup Entries")
        btn_scan.setObjectName("PrimaryButton")
        btn_scan.clicked.connect(self.refresh)
        row.addWidget(btn_scan)

        self.btn_toggle = QPushButton("Disable Selected")
        self.btn_toggle.clicked.connect(self._toggle_selected)
        row.addWidget(self.btn_toggle)

        self.info_lbl = QLabel("Ready.")
        self.info_lbl.setObjectName("MutedText")
        row.addWidget(self.info_lbl, 1)
        bar.layout_box.addLayout(row)
        self.main_layout.addWidget(bar)

        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(["Name", "Scope", "Command / Path", "Protected", "Status"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.main_layout.addWidget(self.table, 1)

    def refresh(self) -> None:
        self._entries = self.manager.scan_startup_entries()
        self.table.setRowCount(len(self._entries))
        for idx, e in enumerate(self._entries):
            self.table.setItem(idx, 0, QTableWidgetItem(e.name))
            self.table.setItem(idx, 1, QTableWidgetItem(e.scope))
            self.table.setItem(idx, 2, QTableWidgetItem(e.command))
            self.table.setItem(idx, 3, QTableWidgetItem("Protected" if e.protected else "Optional"))
            self.table.setItem(idx, 4, QTableWidgetItem("Enabled" if e.enabled else "Disabled"))
        self.info_lbl.setText(f"{len(self._entries)} startup entry(ies) detected.")

    def _toggle_selected(self) -> None:
        row = self.table.currentRow()
        if row < 0 or row >= len(self._entries):
            self.on_result(OperationResult(False, "startup", "Select a startup entry first."))
            return
        entry = self._entries[row]
        res = self.manager.set_entry_enabled(entry, not entry.enabled)
        self.on_result(res)
        self.refresh()


class ServicesPage(BasePage):
    def __init__(
        self,
        manager: ServicesProcessManager,
        on_result: Callable[[OperationResult], None],
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(
            "Services & Process Inspector",
            "Read-only by default. Critical networking, audio, security, update, and gaming services are protected.",
            parent,
        )
        self.manager = manager
        self.on_result = on_result

        tabs = QTabWidget()

        # Processes Tab
        proc_tab = QWidget()
        pl = NarCard(proc_tab)
        prow = QHBoxLayout()
        btn_proc = QPushButton("Refresh Processes")
        btn_proc.setObjectName("PrimaryButton")
        btn_proc.clicked.connect(self.refresh_processes)
        prow.addWidget(btn_proc)
        prow.addWidget(QLabel("Top processes sorted by RAM usage (Read-Only)"), 1)
        pl.layout_box.addLayout(prow)

        self.proc_table = QTableWidget(0, 5)
        self.proc_table.setHorizontalHeaderLabels(["PID", "Process", "CPU %", "RAM (MB)", "Executable Path"])
        self.proc_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        pl.layout_box.addWidget(self.proc_table, 1)

        from PySide6.QtWidgets import QVBoxLayout

        p_layout = QVBoxLayout(proc_tab)
        p_layout.addWidget(pl)
        tabs.addTab(proc_tab, "Running Processes")

        # Services Tab
        svc_tab = QWidget()
        sl = NarCard(svc_tab)
        srow = QHBoxLayout()
        btn_svc = QPushButton("Refresh Supported Services")
        btn_svc.clicked.connect(self.refresh_services)
        srow.addWidget(btn_svc)
        srow.addWidget(QLabel("Only explicitly supported optional services can be configured."), 1)
        sl.layout_box.addLayout(srow)

        self.svc_table = QTableWidget(0, 5)
        self.svc_table.setHorizontalHeaderLabels(["Service", "Display Name", "State", "Start Type", "Risk"])
        self.svc_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        sl.layout_box.addWidget(self.svc_table, 1)

        s_layout = QVBoxLayout(svc_tab)
        s_layout.addWidget(sl)
        tabs.addTab(svc_tab, "Windows Services")

        self.main_layout.addWidget(tabs, 1)
        self.refresh_processes()
        self.refresh_services()

    def refresh_processes(self) -> None:
        procs = self.manager.list_processes(limit=60)
        self.proc_table.setRowCount(len(procs))
        for idx, p in enumerate(procs):
            self.proc_table.setItem(idx, 0, QTableWidgetItem(str(p.pid)))
            self.proc_table.setItem(idx, 1, QTableWidgetItem(p.name))
            self.proc_table.setItem(idx, 2, QTableWidgetItem(f"{p.cpu_percent:.1f}%"))
            self.proc_table.setItem(idx, 3, QTableWidgetItem(f"{p.memory_mb:.1f}"))
            self.proc_table.setItem(idx, 4, QTableWidgetItem(p.exe_path))

    def refresh_services(self) -> None:
        svcs = self.manager.list_supported_services()
        self.svc_table.setRowCount(len(svcs))
        for idx, s in enumerate(svcs):
            self.svc_table.setItem(idx, 0, QTableWidgetItem(s.name))
            self.svc_table.setItem(idx, 1, QTableWidgetItem(s.display_name))
            self.svc_table.setItem(idx, 2, QTableWidgetItem(s.state))
            self.svc_table.setItem(idx, 3, QTableWidgetItem(s.start_type))
            self.svc_table.setItem(idx, 4, QTableWidgetItem(s.risk.value.upper()))
