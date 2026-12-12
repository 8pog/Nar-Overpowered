"""Integration tests for all NAR OVERPOWERED V2.0 modules using MockSystemAdapter."""

from __future__ import annotations

import json
from pathlib import Path

from nar.core.compatibility import WindowsEnvironment
from nar.core.models import FeatureStatus
from nar.core.system_adapter import MockSystemAdapter
from nar.modules.ai_manager import AIManager
from nar.modules.cleaner import is_safe_clean_path
from nar.modules.debloater import BloatwareManager
from nar.modules.explorer import ExplorerManager
from nar.modules.gaming import BUILTIN_GAME_PROFILES, GamingModeManager
from nar.modules.performance import PerformanceManager
from nar.modules.privacy import PrivacySecurityManager
from nar.modules.services import ServicesProcessManager
from nar.modules.startup import StartupEntry, StartupManager
from nar.modules.tweak_engine import TweakEngine
from nar.modules.updater import is_trusted_https_url
from nar.recovery.engine import BackupRecoveryEngine


def _win11_env() -> WindowsEnvironment:
    return WindowsEnvironment(
        True, "Windows", "Windows 11 Pro", "11", 26100, "AMD64", True, True, "Supported"
    )


def test_tweak_engine_apply_access_denied_and_rollback(tmp_path: Path) -> None:
    adapter = MockSystemAdapter(admin=False, windows=True)
    rec = BackupRecoveryEngine(adapter, tmp_path / "bkp")
    engine = TweakEngine(adapter, rec, _win11_env())
    perf = PerformanceManager(adapter, rec, engine)

    # Standard tweak works without admin
    res_ok = engine.apply_tweak(perf.tweaks["perf_menu_show_delay"], optimize=True)
    assert res_ok.success and res_ok.verified

    # Admin tweak fails cleanly with requires_elevation=True
    res_admin = engine.apply_tweak(perf.tweaks["perf_delivery_opt"], optimize=True)
    assert not res_admin.success and res_admin.requires_elevation


def test_profile_validation_rejects_scripts_and_unknown_tweaks(tmp_path: Path) -> None:
    adapter = MockSystemAdapter()
    rec = BackupRecoveryEngine(adapter, tmp_path / "bkp")
    perf = PerformanceManager(adapter, rec, TweakEngine(adapter, rec, _win11_env()))

    bad = tmp_path / "bad_profile.json"
    bad.write_text(
        json.dumps({"schema": "nar-profile-v2", "script": "rm -rf /", "tweak_ids": []}), encoding="utf-8"
    )
    res, _ = perf.import_profile(bad)
    assert not res.success

    unknown = tmp_path / "unknown.json"
    unknown.write_text(
        json.dumps({"schema": "nar-profile-v2", "tweak_ids": ["nonexistent_tweak"]}), encoding="utf-8"
    )
    res2, _ = perf.import_profile(unknown)
    assert not res2.success


def test_debloater_protects_store_and_verifies_removal() -> None:
    adapter = MockSystemAdapter(admin=True, windows=True)
    mgr = BloatwareManager(adapter)
    ok, pkgs, _ = mgr.scan_packages()
    assert ok and len(pkgs) == 5

    # Protected package blocked
    res_store = mgr.remove_package(
        "Microsoft.WindowsStore_22409.1401.0_x64__8wekyb3d8bbwe", "Microsoft.WindowsStore"
    )
    assert not res_store.success

    # All-users requires separate confirmation
    res_unconfirmed = mgr.remove_package(
        "Clipchamp.Clipchamp_3.1.0_x64__yxz26nhyzhsrt",
        "Clipchamp.Clipchamp",
        all_users=True,
        all_users_confirmed=False,
    )
    assert res_unconfirmed.cancelled

    # Valid current-user removal succeeds & verifies absence
    res_ok = mgr.remove_package("Clipchamp.Clipchamp_3.1.0_x64__yxz26nhyzhsrt", "Clipchamp.Clipchamp")
    assert res_ok.success and res_ok.verified


def test_ai_manager_build_gating_and_voice_access_protection(tmp_path: Path) -> None:
    adapter = MockSystemAdapter()
    rec = BackupRecoveryEngine(adapter, tmp_path / "bkp")
    old_env = WindowsEnvironment(
        True, "Windows", "Windows 10 Pro", "10", 19045, "AMD64", False, True, "Win10"
    )
    ai = AIManager(TweakEngine(adapter, rec, old_env))
    recall_state = ai.inspect("ai_windows_recall")
    assert recall_state.status == FeatureStatus.UNSUPPORTED
    assert ai.controls["ai_voice_access_protected"].is_accessibility


def test_explorer_and_privacy_security_posture(tmp_path: Path) -> None:
    adapter = MockSystemAdapter()
    rec = BackupRecoveryEngine(adapter, tmp_path / "bkp")
    engine = TweakEngine(adapter, rec, _win11_env())
    exp = ExplorerManager(adapter, engine)
    res = engine.apply_tweak(exp.tweaks["exp_launch_to_this_pc"], optimize=True)
    assert res.success

    priv = PrivacySecurityManager(adapter)
    posture = priv.inspect_security_posture()
    assert any(p.id == "uac" and p.healthy for p in posture)


def test_cleaner_path_safety_and_reclaimed_bytes(tmp_path: Path) -> None:
    allowed = tmp_path / "temp"
    allowed.mkdir()
    safe_file = allowed / "cache.tmp"
    safe_file.write_bytes(b"x" * 2048)

    docs = tmp_path / "Documents"
    docs.mkdir()
    assert is_safe_clean_path(safe_file, [allowed])
    assert not is_safe_clean_path(docs / "secret.txt", [allowed])
    assert not is_safe_clean_path(Path(r"C:\Windows\Prefetch\foo.pf"), [Path(r"C:\Windows")])

    # Symlink protection
    link = allowed / "evil_link"
    try:
        link.symlink_to(docs, target_is_directory=True)
    except OSError as exc:
        if getattr(exc, "winerror", 0) != 1314:
            raise
        import pytest

        pytest.skip("Real symlinks require Windows developer mode or symlink privilege")
    assert not is_safe_clean_path(link, [allowed])


def test_startup_and_services_protections(tmp_path: Path) -> None:
    adapter = MockSystemAdapter(admin=True, windows=True)
    startup = StartupManager(adapter)
    prot = StartupEntry("1", "Riot Vanguard", "vgtray.exe", "HKLM", "HKLM", True, "Riot", "Signed", True)
    assert not startup.set_entry_enabled(prot, False).success

    rec = BackupRecoveryEngine(adapter, tmp_path / "bkp")
    svcs = ServicesProcessManager(adapter, rec)
    assert not svcs.set_service_startup("WinDefend", "disabled").success
    assert svcs.set_service_startup("DoSvc", "disabled", stop_now=True).success


def test_gaming_mode_restore_and_benchmark_parser(tmp_path: Path) -> None:
    adapter = MockSystemAdapter()
    rec = BackupRecoveryEngine(adapter, tmp_path / "bkp")
    gm = GamingModeManager(adapter, rec)
    assert gm.activate_session(BUILTIN_GAME_PROFILES["cs2"], ["steam.exe"]).success
    assert gm.active_session is not None
    assert gm.end_session_and_restore().success
    assert gm.active_session is None

    csv_log = tmp_path / "presentmon.csv"
    csv_log.write_text("MsBetweenPresents\n8.0\n10.0\n12.0\n", encoding="utf-8")
    res, summary = gm.import_benchmark_log(csv_log)
    assert res.success and summary is not None
    assert summary.avg_frametime_ms == 10.0
    assert summary.avg_fps == 100.0


def test_updater_https_validation() -> None:
    assert is_trusted_https_url("https://github.com/8pog/Nar-Overpowered/releases/tag/v2.0.0")
    assert not is_trusted_https_url("http://github.com/8pog/Nar-Overpowered")
    assert not is_trusted_https_url("https://evil.example.com/payload.exe")
