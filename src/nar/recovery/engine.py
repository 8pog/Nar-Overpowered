"""Crash-safe Backup & Recovery Engine with atomic transaction journals."""

from __future__ import annotations

import json
import os
import uuid
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from nar.core.models import (
    BackupTransaction,
    OperationResult,
    PowerPlanBackupEntry,
    RegistryBackupEntry,
    RegistrySpec,
    ServiceBackupEntry,
)
from nar.core.paths import get_backups_dir
from nar.core.system_adapter import SystemAdapter


class BackupRecoveryEngine:
    """Captures exact pre-modification state and restores transactions atomically."""

    def __init__(self, adapter: SystemAdapter, backups_dir: Path | None = None) -> None:
        self.adapter = adapter
        self.backups_dir = backups_dir or get_backups_dir()
        self.backups_dir.mkdir(parents=True, exist_ok=True)

    def _tx_path(self, tx_id: str) -> Path:
        safe_id = "".join(c for c in tx_id if c.isalnum() or c in ("-", "_"))
        return self.backups_dir / f"{safe_id}.json"

    def _atomic_write(self, tx: BackupTransaction) -> None:
        target = self._tx_path(tx.transaction_id)
        tmp = target.with_suffix(".tmp")
        tmp.write_text(json.dumps(asdict(tx), indent=2, ensure_ascii=False), encoding="utf-8")
        os.replace(tmp, target)

    def begin_transaction(
        self,
        module: str,
        description: str,
        registry_specs: list[RegistrySpec] | None = None,
        service_names: list[str] | None = None,
        capture_power_plan: bool = False,
    ) -> BackupTransaction:
        tx_id = f"tx_{datetime.now(UTC).strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:8]}"
        reg_entries: list[RegistryBackupEntry] = []
        for spec in registry_specs or []:
            existed, val, vtype = self.adapter.reg_read(spec.hive, spec.path, spec.name, spec.view)
            reg_entries.append(
                RegistryBackupEntry(
                    hive=spec.hive,
                    path=spec.path,
                    name=spec.name,
                    value_type=vtype or spec.value_type,
                    original_value=val,
                    existed=existed,
                    view=spec.view,
                )
            )

        svc_entries: list[ServiceBackupEntry] = []
        for svc in service_names or []:
            info = self.adapter.get_service_info(svc)
            if info:
                svc_entries.append(
                    ServiceBackupEntry(
                        service_name=svc,
                        original_start_type=info["start_type"],
                        original_state=info["state"],
                    )
                )

        pwr_entries: list[PowerPlanBackupEntry] = []
        if capture_power_plan:
            out = self.adapter.run_command(["powercfg", "/getactivescheme"], timeout=10)
            if out.returncode == 0 and out.stdout:
                guid = self._extract_guid(out.stdout)
                if guid:
                    pwr_entries.append(
                        PowerPlanBackupEntry(original_guid=guid, original_name=out.stdout.strip())
                    )

        tx = BackupTransaction(
            transaction_id=tx_id,
            timestamp=datetime.now(UTC).isoformat(),
            module=module,
            description=description,
            status="in_progress",
            registry_entries=reg_entries,
            service_entries=svc_entries,
            power_entries=pwr_entries,
        )
        self._atomic_write(tx)
        return tx

    def commit_transaction(self, tx: BackupTransaction) -> None:
        tx.status = "committed"
        self._atomic_write(tx)

    def mark_interrupted(self, tx: BackupTransaction) -> None:
        tx.status = "interrupted"
        self._atomic_write(tx)

    def try_create_restore_point(self, description: str) -> tuple[bool, str]:
        if not self.adapter.is_windows or not self.adapter.is_admin():
            return False, "Restore points require Windows administrator privileges."
        out = self.adapter.run_command(
            [
                "powershell",
                "-NoProfile",
                "-NonInteractive",
                "-Command",
                f"Checkpoint-Computer -Description '{description[:60]}' -RestorePointType 'MODIFY_SETTINGS'",
            ],
            timeout=45,
        )
        return out.returncode == 0, out.stderr.strip() or out.stdout.strip()

    def list_transactions(self) -> list[BackupTransaction]:
        items: list[BackupTransaction] = []
        for path in sorted(self.backups_dir.glob("tx_*.json"), reverse=True):
            tx = self._load_tx_file(path)
            if tx:
                items.append(tx)
        return items

    def list_interrupted(self) -> list[BackupTransaction]:
        return [tx for tx in self.list_transactions() if tx.status == "in_progress"]

    def _load_tx_file(self, path: Path) -> BackupTransaction | None:
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
            if not isinstance(raw, dict) or "transaction_id" not in raw:
                return None
            return BackupTransaction(
                transaction_id=str(raw["transaction_id"]),
                timestamp=str(raw.get("timestamp", "")),
                module=str(raw.get("module", "")),
                description=str(raw.get("description", "")),
                status=str(raw.get("status", "committed")),
                registry_entries=[RegistryBackupEntry(**e) for e in raw.get("registry_entries", [])],
                service_entries=[ServiceBackupEntry(**e) for e in raw.get("service_entries", [])],
                power_entries=[PowerPlanBackupEntry(**e) for e in raw.get("power_entries", [])],
                restore_point_attempted=bool(raw.get("restore_point_attempted", False)),
                restore_point_created=bool(raw.get("restore_point_created", False)),
            )
        except Exception:
            return None

    def restore_transaction(self, tx_id: str) -> OperationResult:
        path = self._tx_path(tx_id)
        tx = self._load_tx_file(path)
        if not tx:
            return OperationResult(
                False, "rollback_transaction", f"Backup snapshot not found or corrupted: {tx_id}"
            )

        errors: list[str] = []
        for entry in reversed(tx.registry_entries):
            if entry.existed:
                ok, err = self.adapter.reg_write(
                    entry.hive, entry.path, entry.name, entry.original_value, entry.value_type, entry.view
                )
            else:
                ok, err = self.adapter.reg_delete_value(entry.hive, entry.path, entry.name, entry.view)
            if not ok:
                errors.append(f"{entry.hive}\\{entry.path}\\{entry.name}: {err}")

        for svc in tx.service_entries:
            ok, err = self.adapter.set_service_start(svc.service_name, svc.original_start_type)
            if not ok:
                errors.append(f"Service {svc.service_name} start_type: {err}")
            action = "start" if svc.original_state == "RUNNING" else "stop"
            ok2, err2 = self.adapter.control_service(svc.service_name, action)
            if not ok2:
                errors.append(f"Service {svc.service_name} state: {err2}")

        for pwr in tx.power_entries:
            res = self.adapter.run_command(["powercfg", "/setactive", pwr.original_guid], timeout=10)
            if res.returncode != 0:
                errors.append(f"Power plan {pwr.original_guid}: {res.stderr or res.stdout}")

        if errors:
            return OperationResult(
                success=False,
                operation_id="rollback_transaction",
                message="; ".join(errors),
                partial=len(errors)
                < (len(tx.registry_entries) + len(tx.service_entries) + len(tx.power_entries)),
                transaction_id=tx_id,
            )

        tx.status = "rolled_back"
        self._atomic_write(tx)
        return OperationResult(
            success=True,
            operation_id="rollback_transaction",
            message=f"Restored snapshot {tx_id}",
            verified=True,
            transaction_id=tx_id,
        )

    def undo_last(self) -> OperationResult:
        for tx in self.list_transactions():
            if tx.status in ("committed", "in_progress", "interrupted"):
                return self.restore_transaction(tx.transaction_id)
        return OperationResult(False, "rollback_transaction", "No reversible snapshots available.")

    def restore_all_nar_changes(self) -> OperationResult:
        active = [
            tx for tx in self.list_transactions() if tx.status in ("committed", "in_progress", "interrupted")
        ]
        if not active:
            return OperationResult(False, "rollback_transaction", "No active NAR modifications to restore.")
        errors = []
        for tx in active:
            res = self.restore_transaction(tx.transaction_id)
            if not res.success:
                errors.append(f"{tx.transaction_id}: {res.message}")
        if errors:
            return OperationResult(
                False, "rollback_transaction", "; ".join(errors), partial=len(errors) < len(active)
            )
        return OperationResult(
            True, "rollback_transaction", f"Restored {len(active)} snapshot(s).", verified=True
        )

    def _signature(self, payload):
        import hmac

        key = self.backups_dir / ".local-key"
        if not key.exists():
            with key.open("xb") as f:
                f.write(os.urandom(32))
        secret = key.read_bytes()
        if len(secret) != 32:
            raise ValueError("Invalid local backup key")
        return hmac.digest(secret, json.dumps(payload, sort_keys=True).encode(), "sha256").hex()

    def export_backup(self, dest_path: Path) -> OperationResult:
        txs = [asdict(tx) for tx in self.list_transactions()]
        payload = {
            "schema": "nar-backup-v2",
            "exported_at": datetime.now(UTC).isoformat(),
            "transactions": txs,
        }
        payload["signature"] = self._signature(payload)
        tmp = dest_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
        os.replace(tmp, dest_path)
        return OperationResult(True, "export_backup", f"Exported {len(txs)} snapshots to {dest_path}")

    def import_backup(self, src_path: Path) -> OperationResult:
        try:
            raw: dict[str, Any] = json.loads(src_path.read_text(encoding="utf-8"))
            if raw.get("schema") != "nar-backup-v2" or not isinstance(raw.get("transactions"), list):
                return OperationResult(False, "import_backup", "Invalid backup schema.")
            import hmac

            signature = raw.pop("signature", "")
            if not hmac.compare_digest(signature, self._signature(raw)):
                return OperationResult(
                    False, "import_backup", "Only unchanged backups exported by this profile are supported."
                )
            count = 0
            for item in raw["transactions"]:
                if not isinstance(item, dict) or "transaction_id" not in item:
                    return OperationResult(
                        False, "import_backup", "Malformed transaction entry in backup file."
                    )
                tx = BackupTransaction(
                    transaction_id=str(item["transaction_id"]),
                    timestamp=str(item.get("timestamp", "")),
                    module=str(item.get("module", "")),
                    description=str(item.get("description", "")),
                    status=str(item.get("status", "committed")),
                    registry_entries=[RegistryBackupEntry(**e) for e in item.get("registry_entries", [])],
                    service_entries=[ServiceBackupEntry(**e) for e in item.get("service_entries", [])],
                    power_entries=[PowerPlanBackupEntry(**e) for e in item.get("power_entries", [])],
                )
                if not self._tx_path(tx.transaction_id).exists():
                    self._atomic_write(tx)
                count += 1
            return OperationResult(
                True, "import_backup", f"Imported {count} backup snapshots.", verified=True
            )
        except Exception as exc:
            return OperationResult(False, "import_backup", f"Failed to import backup: {exc}")

    @staticmethod
    def _extract_guid(text: str) -> str | None:
        import re

        m = re.search(r"([0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12})", text)
        return m.group(1).lower() if m else None
