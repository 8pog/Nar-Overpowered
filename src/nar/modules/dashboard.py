"""Read-only Quick Scan & explained System Health checks for the Dashboard."""

from __future__ import annotations

from dataclasses import dataclass

from nar.modules.cleaner import SystemCleaner
from nar.monitoring.telemetry import SystemTelemetry
from nar.recovery.engine import BackupRecoveryEngine


@dataclass
class HealthCheckItem:
    id: str
    title: str
    status_label: str
    severity: str  # "good" | "warning" | "info"
    explanation: str


def run_quick_scan(
    telemetry: SystemTelemetry,
    cleaner: SystemCleaner,
    recovery: BackupRecoveryEngine,
) -> list[HealthCheckItem]:
    """Read-only system health summary using explained checks (never an arbitrary score)."""
    checks: list[HealthCheckItem] = []

    # 1. Storage capacity check
    if telemetry.storage_percent >= 90:
        checks.append(
            HealthCheckItem(
                "storage",
                "System Drive Free Space",
                f"{telemetry.storage_percent}% used",
                "warning",
                "System drive is above 90% capacity; consider running Safe System Cleaner.",
            )
        )
    else:
        checks.append(
            HealthCheckItem(
                "storage",
                "System Drive Free Space",
                f"{telemetry.storage_percent}% used",
                "good",
                "Healthy free space available on system drive.",
            )
        )

    # 2. Memory pressure check
    if telemetry.ram_percent >= 88:
        checks.append(
            HealthCheckItem(
                "memory",
                "Memory Pressure",
                f"{telemetry.ram_percent}% used",
                "warning",
                "High RAM utilization detected; inspect background processes.",
            )
        )
    else:
        checks.append(
            HealthCheckItem(
                "memory",
                "Memory Pressure",
                f"{telemetry.ram_percent}% used",
                "good",
                f"{telemetry.ram_available_gb:.1f} GB available.",
            )
        )

    # 3. Recoverable temporary storage (read-only)
    cats = cleaner.scan()
    total_bytes = sum(c.total_bytes for c in cats)
    mb = total_bytes / (1024 * 1024)
    checks.append(
        HealthCheckItem(
            "cleaner",
            "Recoverable Temporary Cache",
            f"{mb:.1f} MB",
            "info" if mb > 250 else "good",
            "Safe temporary & thumbnail caches available for optional cleanup.",
        )
    )

    # 4. Pending restart check
    if telemetry.pending_restart:
        checks.append(
            HealthCheckItem(
                "reboot",
                "Pending Windows Restart",
                "Restart Required",
                "warning",
                "Windows Update or policy changes are waiting for a system restart.",
            )
        )
    else:
        checks.append(
            HealthCheckItem(
                "reboot",
                "Pending Windows Restart",
                "None",
                "good",
                "No pending system restart flags detected.",
            )
        )

    # 5. Recovery journal integrity
    interrupted = recovery.list_interrupted()
    if interrupted:
        checks.append(
            HealthCheckItem(
                "recovery",
                "Backup Journal",
                f"{len(interrupted)} Interrupted",
                "warning",
                "An interrupted operation was detected; open Recovery to restore.",
            )
        )
    else:
        snaps = len(recovery.list_transactions())
        checks.append(
            HealthCheckItem(
                "recovery",
                "Backup Journal",
                f"{snaps} Snapshot(s)",
                "good",
                "Atomic backup journal is clean and ready.",
            )
        )

    return checks
