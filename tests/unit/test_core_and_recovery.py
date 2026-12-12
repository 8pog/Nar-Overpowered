"""Unit tests for configuration, permissions, executor, and Backup & Recovery Engine."""

from __future__ import annotations

import json
from pathlib import Path

from nar.core.configuration import ConfigManager
from nar.core.executor import CommandExecutor
from nar.core.models import AppSettings, RegistrySpec
from nar.core.operation_registry import OperationType, is_operation_allowed
from nar.core.permissions import PermissionManager
from nar.core.system_adapter import MockSystemAdapter
from nar.recovery.engine import BackupRecoveryEngine


def test_config_roundtrip_and_validation(tmp_path: Path) -> None:
    cfg_path = tmp_path / "config.json"
    mgr = ConfigManager(cfg_path)
    s = AppSettings(theme="light", language="ar", ui_scale=1.25, sounds_enabled=True)
    mgr.save(s)
    loaded = mgr.load()
    assert loaded.theme == "light"
    assert loaded.language == "ar"
    assert loaded.ui_scale == 1.25
    assert loaded.sounds_enabled is True

    # Corrupted / invalid values clamp safely
    cfg_path.write_text('{"theme": "neon", "language": "fr", "ui_scale": 99}', encoding="utf-8")
    clamped = mgr.load()
    assert clamped.theme == "dark"
    assert clamped.language == "en"
    assert clamped.ui_scale == 1.5


def test_operation_allowlist_and_permissions() -> None:
    assert is_operation_allowed("apply_tweak")
    assert not is_operation_allowed("arbitrary_powershell")
    adapter = MockSystemAdapter(admin=False, windows=False)
    pm = PermissionManager(adapter)
    res = pm.ensure_or_request_elevation(OperationType.SET_SERVICE_CONFIG, {})
    assert not res.success
    assert res.requires_elevation


def test_executor_success_failure_and_cancel(tmp_path: Path) -> None:
    adapter = MockSystemAdapter()
    exe = CommandExecutor(adapter)
    ok_res = exe.run_command_res if False else exe.run_checked("test_ok", ["echo", "hi"])
    assert ok_res.success and ok_res.verified

    adapter.fail_next_command = 5
    fail_res = exe.run_checked("test_fail", ["bad", "cmd"])
    assert not fail_res.success
    assert fail_res.exit_code == 5

    exe.request_cancel()
    cancel_res = exe.run_checked("test_cancel", ["echo", "nope"])
    assert cancel_res.cancelled


def test_backup_recovery_registry_service_power_and_export(tmp_path: Path) -> None:
    adapter = MockSystemAdapter(admin=True, windows=True)
    # Seed an existing value
    adapter.reg_write("HKCU", r"Control Panel\Desktop", "MenuShowDelay", "400", "REG_SZ")
    rec = BackupRecoveryEngine(adapter, backups_dir=tmp_path / "backups")

    specs = [
        RegistrySpec("HKCU", r"Control Panel\Desktop", "MenuShowDelay", "REG_SZ", "20", "400"),
        RegistrySpec("HKCU", r"Control Panel\Desktop", "JPEGImportQuality", "REG_DWORD", 100, 85),
    ]
    tx = rec.begin_transaction(
        "performance", "Test Tweak", registry_specs=specs, service_names=["DoSvc"], capture_power_plan=True
    )
    assert len(rec.list_interrupted()) == 1

    # Mutate system
    adapter.reg_write("HKCU", r"Control Panel\Desktop", "MenuShowDelay", "20", "REG_SZ")
    adapter.reg_write("HKCU", r"Control Panel\Desktop", "JPEGImportQuality", 100, "REG_DWORD")
    adapter.set_service_start("DoSvc", "disabled")
    adapter.run_command(["powercfg", "/setactive", "8c5e7fda-e8bf-4a96-9a85-a6e23a8c635c"])
    rec.commit_transaction(tx)
    assert len(rec.list_interrupted()) == 0

    # Undo last
    undo_res = rec.undo_last()
    assert undo_res.success
    existed1, val1, _ = adapter.reg_read("HKCU", r"Control Panel\Desktop", "MenuShowDelay")
    assert existed1 and val1 == "400"
    existed2, _, _ = adapter.reg_read("HKCU", r"Control Panel\Desktop", "JPEGImportQuality")
    assert not existed2  # Did not exist originally -> deleted on restore!
    assert adapter.get_service_info("DoSvc")["start_type"] == "delayed-auto"
    assert adapter.active_power_guid == "381b4222-f694-41f0-9685-ff5bb260df2e"

    # Export & Import + corruption handling
    export_file = tmp_path / "export.json"
    assert rec.export_backup(export_file).success
    assert rec.import_backup(export_file).success

    bad_file = tmp_path / "bad.json"
    bad_file.write_text("{corrupt", encoding="utf-8")
    assert not rec.import_backup(bad_file).success

    bad_schema = tmp_path / "bad_schema.json"
    bad_schema.write_text(json.dumps({"schema": "unknown"}), encoding="utf-8")
    assert not rec.import_backup(bad_schema).success
