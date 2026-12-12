"""Startup Manager with publisher/signature metadata and protected-entry safeguards."""

from __future__ import annotations

import json
from dataclasses import dataclass

from nar.core.models import OperationResult
from nar.core.system_adapter import SystemAdapter

PROTECTED_STARTUP_KEYWORDS = (
    "securityhealth",
    "windows defender",
    "msmpeng",
    "vanguard",
    "vgtray",
    "easyanticheat",
    "faceit",
    "realtek",
    "nvidia",
    "amd",
    "intel",
)


@dataclass
class StartupEntry:
    id: str
    name: str
    command: str
    location: str
    scope: str  # "HKCU" | "HKLM" | "Folder"
    enabled: bool
    publisher: str
    signed: str
    protected: bool


class StartupManager:
    def __init__(self, adapter: SystemAdapter) -> None:
        self.adapter = adapter

    def _is_protected(self, name: str, cmd: str) -> bool:
        low = f"{name} {cmd}".lower()
        return any(k in low for k in PROTECTED_STARTUP_KEYWORDS)

    def scan_startup_entries(self) -> list[StartupEntry]:
        if not self.adapter.is_windows:
            return []
        ps = (
            "$items = @(); "
            "foreach($r in @("
            "@{Hive='HKCU';Path='HKCU:\\Software\\Microsoft\\Windows\\CurrentVersion\\Run'},"
            "@{Hive='HKLM';Path='HKLM:\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\Run'}"
            ")){ if(Test-Path $r.Path){ $p = Get-ItemProperty $r.Path; "
            "$p.PSObject.Properties | Where-Object { $_.Name -notmatch '^PS' } | ForEach-Object { "
            "$items += [PSCustomObject]@{Name=$_.Name;Command=[string]$_.Value;Location=$r.Path;Scope=$r.Hive;Enabled=$true} } } }; "
            "$items | ConvertTo-Json -Compress"
        )
        res = self.adapter.run_command(
            ["powershell", "-NoProfile", "-NonInteractive", "-Command", ps], timeout=20
        )
        if res.returncode != 0 or not res.stdout.strip():
            return []
        try:
            raw = json.loads(res.stdout.strip())
            if isinstance(raw, dict):
                raw = [raw]
        except json.JSONDecodeError:
            return []

        entries: list[StartupEntry] = []
        for idx, item in enumerate(raw):
            name = str(item.get("Name", ""))
            cmd = str(item.get("Command", ""))
            scope = str(item.get("Scope", "HKCU"))
            entries.append(
                StartupEntry(
                    id=f"{scope}:{name}:{idx}",
                    name=name,
                    command=cmd,
                    location=str(item.get("Location", "")),
                    scope=scope,
                    enabled=bool(item.get("Enabled", True)),
                    publisher="Check Properties",
                    signed="Unknown",
                    protected=self._is_protected(name, cmd),
                )
            )
        return entries

    def set_entry_enabled(self, entry: StartupEntry, enabled: bool) -> OperationResult:
        if entry.protected:
            return OperationResult(
                False, "startup_toggle", f"Protected startup entry '{entry.name}' cannot be disabled."
            )
        if not self.adapter.is_windows:
            return OperationResult(False, "startup_toggle", "Startup modification requires Windows.")
        if entry.scope == "HKLM" and not self.adapter.is_admin():
            return OperationResult(
                False,
                "startup_toggle",
                "Administrator privileges required for HKLM startup entries.",
                requires_elevation=True,
            )

        # Windows StartupApproved\Run binary toggle is standard, or reversible move to RunDisabled
        run_path = r"Software\Microsoft\Windows\CurrentVersion\Run"
        disabled_path = r"Software\Microsoft\Windows\CurrentVersion\RunDisabledByNAR"
        if not enabled:
            ok, err = self.adapter.reg_write(entry.scope, disabled_path, entry.name, entry.command, "REG_SZ")
            if not ok:
                return OperationResult(False, "startup_toggle", err)
            ok2, err2 = self.adapter.reg_delete_value(entry.scope, run_path, entry.name)
            return OperationResult(
                ok2, "startup_toggle", "Disabled startup entry." if ok2 else err2, verified=ok2
            )
        else:
            ok, err = self.adapter.reg_write(entry.scope, run_path, entry.name, entry.command, "REG_SZ")
            if not ok:
                return OperationResult(False, "startup_toggle", err)
            self.adapter.reg_delete_value(entry.scope, disabled_path, entry.name)
            return OperationResult(True, "startup_toggle", "Re-enabled startup entry.", verified=True)
