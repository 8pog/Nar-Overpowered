"""Services & Process Inspector (read-only by default; protected core infrastructure)."""

from __future__ import annotations

from dataclasses import dataclass

import psutil

from nar.core.models import OperationResult, RiskLevel
from nar.core.operation_registry import OperationType
from nar.core.system_adapter import SystemAdapter
from nar.recovery.engine import BackupRecoveryEngine

# Explicitly supported optional services (never networking, audio, security, updates, storage, input, crypto, gaming)
SUPPORTED_OPTIONAL_SERVICES: dict[str, tuple[str, RiskLevel, str]] = {
    "DoSvc": ("Delivery Optimization", RiskLevel.LOW, "Peer-to-peer Windows Update bandwidth sharing."),
    "DiagTrack": (
        "Connected User Experiences and Telemetry",
        RiskLevel.LOW,
        "Microsoft diagnostic telemetry service.",
    ),
    "SysMain": (
        "SysMain (Superfetch)",
        RiskLevel.MODERATE,
        "Pre-loads frequently used apps into RAM (optional on fast NVMe SSDs).",
    ),
    "WSearch": (
        "Windows Search",
        RiskLevel.MODERATE,
        "File content indexing service (disabling slows Explorer search).",
    ),
    "MapsBroker": ("Downloaded Maps Manager", RiskLevel.SAFE, "Offline Windows Maps background updates."),
    "Fax": ("Fax Service", RiskLevel.SAFE, "Legacy Windows Fax sending/receiving service."),
}


@dataclass
class ProcessEntry:
    pid: int
    name: str
    cpu_percent: float
    memory_mb: float
    exe_path: str
    username: str


@dataclass
class ServiceEntry:
    name: str
    display_name: str
    state: str
    start_type: str
    risk: RiskLevel
    editable: bool
    description: str


class ServicesProcessManager:
    def __init__(self, adapter: SystemAdapter, recovery: BackupRecoveryEngine) -> None:
        self.adapter = adapter
        self.recovery = recovery

    def list_processes(self, limit: int = 80) -> list[ProcessEntry]:
        items: list[ProcessEntry] = []
        for proc in psutil.process_iter(["pid", "name", "cpu_percent", "memory_info", "exe", "username"]):
            try:
                info = proc.info
                mem_mb = round((info["memory_info"].rss if info.get("memory_info") else 0) / (1024 * 1024), 1)
                items.append(
                    ProcessEntry(
                        pid=int(info["pid"]),
                        name=str(info.get("name") or "Unknown"),
                        cpu_percent=round(float(info.get("cpu_percent") or 0.0), 1),
                        memory_mb=mem_mb,
                        exe_path=str(info.get("exe") or "System / Protected"),
                        username=str(info.get("username") or ""),
                    )
                )
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue
        items.sort(key=lambda x: x.memory_mb, reverse=True)
        return items[:limit]

    def list_supported_services(self) -> list[ServiceEntry]:
        entries: list[ServiceEntry] = []
        for svc_name, (disp, risk, desc) in SUPPORTED_OPTIONAL_SERVICES.items():
            info = self.adapter.get_service_info(svc_name) if self.adapter.is_windows else None
            entries.append(
                ServiceEntry(
                    name=svc_name,
                    display_name=disp,
                    state=info["state"] if info else "Unavailable",
                    start_type=info["start_type"] if info else "Unavailable",
                    risk=risk,
                    editable=info is not None and self.adapter.is_windows,
                    description=desc,
                )
            )
        return entries

    def set_service_startup(
        self, service_name: str, start_mode: str, stop_now: bool = False
    ) -> OperationResult:
        if service_name not in SUPPORTED_OPTIONAL_SERVICES:
            return OperationResult(
                False,
                OperationType.SET_SERVICE_CONFIG.value,
                f"Blocked: '{service_name}' is not an approved optional service.",
                exit_code=5,
            )
        if not self.adapter.is_windows:
            return OperationResult(
                False, OperationType.SET_SERVICE_CONFIG.value, "Service control requires Windows."
            )
        if not self.adapter.is_admin():
            return OperationResult(
                False,
                OperationType.SET_SERVICE_CONFIG.value,
                "Administrator privileges required to modify Windows services.",
                requires_elevation=True,
                exit_code=5,
            )

        tx = self.recovery.begin_transaction(
            "services", f"Configure service {service_name} -> {start_mode}", service_names=[service_name]
        )
        ok, err = self.adapter.set_service_start(service_name, start_mode)
        if not ok:
            self.recovery.mark_interrupted(tx)
            return OperationResult(
                False, OperationType.SET_SERVICE_CONFIG.value, err, transaction_id=tx.transaction_id
            )

        if stop_now:
            ok2, err2 = self.adapter.control_service(service_name, "stop")
            if not ok2:
                self.recovery.restore_transaction(tx.transaction_id)
                return OperationResult(
                    False, OperationType.SET_SERVICE_CONFIG.value, err2, transaction_id=tx.transaction_id
                )

        self.recovery.commit_transaction(tx)
        return OperationResult(
            True,
            OperationType.SET_SERVICE_CONFIG.value,
            f"Configured {service_name} ({start_mode}).",
            verified=True,
            transaction_id=tx.transaction_id,
        )
