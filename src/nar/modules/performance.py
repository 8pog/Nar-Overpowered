"""System Performance Center & Validated Optimization Profiles (replaces unsafe system_tweaker.py)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from nar.core.models import (
    OperationResult,
    PrivilegeLevel,
    RegistrySpec,
    RiskLevel,
    TweakDefinition,
)
from nar.core.operation_registry import OperationType
from nar.core.system_adapter import SystemAdapter
from nar.modules.tweak_engine import TweakEngine
from nar.recovery.engine import BackupRecoveryEngine

POWER_PLANS: dict[str, tuple[str, str]] = {
    "balanced": ("381b4222-f694-41f0-9685-ff5bb260df2e", "Balanced"),
    "high": ("8c5e7fda-e8bf-4a96-9a85-a6e23a8c635c", "High Performance"),
    "ultimate": ("e9a42b02-d5df-448d-aa00-03f14749eb61", "Ultimate Performance"),
    "saver": ("a1841308-3541-4fab-bc81-f71556f20b4a", "Power Saver"),
}


def get_performance_tweaks() -> list[TweakDefinition]:
    return [
        TweakDefinition(
            id="perf_bg_uwp_apps",
            module="performance",
            category="background",
            title_key="Background UWP Apps",
            desc_key="Prevents Store/UWP apps from waking and running silently in the background.",
            benefit_key="Reduces idle background CPU wakeups and RAM footprint.",
            disadvantage_key="UWP apps like Mail, Calendar, or Store won't sync until opened.",
            justification="Microsoft Policy: HKCU\\...\\BackgroundAccessApplications\\GlobalUserDisabled",
            supported_builds="Windows 10 2004+ / Windows 11",
            privilege=PrivilegeLevel.STANDARD,
            restart_required=False,
            risk=RiskLevel.SAFE,
            reversible=True,
            registry_ops=[
                RegistrySpec(
                    "HKCU",
                    r"Software\Microsoft\Windows\CurrentVersion\BackgroundAccessApplications",
                    "GlobalUserDisabled",
                    "REG_DWORD",
                    1,
                    0,
                ),
            ],
        ),
        TweakDefinition(
            id="perf_delivery_opt",
            module="performance",
            category="network_updates",
            title_key="Delivery Optimization P2P",
            desc_key="Sets Windows Update Delivery Optimization to HTTP-only (disables P2P upload to other PCs).",
            benefit_key="Prevents background upload bandwidth usage during gaming or calls.",
            disadvantage_key="Updates download only from Microsoft servers instead of local peers.",
            justification="Microsoft Delivery Optimization Policy: DODownloadMode = 0",
            supported_builds="Windows 10 / Windows 11",
            privilege=PrivilegeLevel.ADMIN,
            restart_required=False,
            risk=RiskLevel.LOW,
            reversible=True,
            registry_ops=[
                RegistrySpec(
                    "HKLM",
                    r"SOFTWARE\Policies\Microsoft\Windows\DeliveryOptimization",
                    "DODownloadMode",
                    "REG_DWORD",
                    0,
                    1,
                    delete_on_default=True,
                ),
            ],
        ),
        TweakDefinition(
            id="perf_edge_startup_boost",
            module="performance",
            category="browser",
            title_key="Edge Startup Boost & Background Mode",
            desc_key="Prevents Microsoft Edge from pre-loading at Windows sign-in and staying resident after closing.",
            benefit_key="Frees RAM and background processes when Edge is not actively in use.",
            disadvantage_key="First cold launch of Edge takes slightly longer.",
            justification="Microsoft Edge Enterprise Policy: StartupBoostEnabled / BackgroundModeEnabled",
            supported_builds="Windows 10 / Windows 11",
            privilege=PrivilegeLevel.ADMIN,
            restart_required=False,
            risk=RiskLevel.SAFE,
            reversible=True,
            registry_ops=[
                RegistrySpec(
                    "HKLM",
                    r"SOFTWARE\Policies\Microsoft\Edge",
                    "StartupBoostEnabled",
                    "REG_DWORD",
                    0,
                    1,
                    delete_on_default=True,
                ),
                RegistrySpec(
                    "HKLM",
                    r"SOFTWARE\Policies\Microsoft\Edge",
                    "BackgroundModeEnabled",
                    "REG_DWORD",
                    0,
                    1,
                    delete_on_default=True,
                ),
            ],
        ),
        TweakDefinition(
            id="perf_menu_show_delay",
            module="performance",
            category="responsiveness",
            title_key="Menu Show Delay (20ms)",
            desc_key="Reduces classic Win32 submenu hover delay from 400ms to 20ms.",
            benefit_key="Makes classic menus feel noticeably snappier.",
            disadvantage_key="Submenus open almost immediately when brushing past items.",
            justification="Windows Desktop Registry: HKCU\\Control Panel\\Desktop\\MenuShowDelay",
            supported_builds="Windows 10 / Windows 11",
            privilege=PrivilegeLevel.STANDARD,
            restart_required=True,
            risk=RiskLevel.SAFE,
            reversible=True,
            registry_ops=[
                RegistrySpec("HKCU", r"Control Panel\Desktop", "MenuShowDelay", "REG_SZ", "20", "400"),
            ],
        ),
        TweakDefinition(
            id="perf_window_animations",
            module="performance",
            category="visual_effects",
            title_key="Minimize/Maximize Window Animations",
            desc_key="Disables desktop window minimize/maximize zoom animations.",
            benefit_key="Instant window state transitions with lower DWM overhead.",
            disadvantage_key="Removes visual window zoom animation.",
            justification="Windows Desktop Registry: HKCU\\Control Panel\\Desktop\\WindowMetrics\\MinAnimate",
            supported_builds="Windows 10 / Windows 11",
            privilege=PrivilegeLevel.STANDARD,
            restart_required=True,
            risk=RiskLevel.SAFE,
            reversible=True,
            registry_ops=[
                RegistrySpec(
                    "HKCU", r"Control Panel\Desktop\WindowMetrics", "MinAnimate", "REG_SZ", "0", "1"
                ),
            ],
        ),
        TweakDefinition(
            id="perf_wallpaper_quality",
            module="performance",
            category="visual_effects",
            title_key="Disable Wallpaper JPEG Compression",
            desc_key="Sets desktop wallpaper import quality to 100% instead of Windows default 85%.",
            benefit_key="Prevents compression artifacts on high-resolution wallpapers.",
            disadvantage_key="Slightly larger cached TranscodedWallpaper file.",
            justification="Windows Desktop Registry: JPEGImportQuality = 100",
            supported_builds="Windows 10 / Windows 11",
            privilege=PrivilegeLevel.STANDARD,
            restart_required=False,
            risk=RiskLevel.SAFE,
            reversible=True,
            registry_ops=[
                RegistrySpec(
                    "HKCU",
                    r"Control Panel\Desktop",
                    "JPEGImportQuality",
                    "REG_DWORD",
                    100,
                    85,
                    delete_on_default=True,
                ),
            ],
        ),
        TweakDefinition(
            id="perf_mouse_acceleration",
            module="performance",
            category="input",
            title_key="Disable Mouse Acceleration (1:1 Raw Input)",
            desc_key="Disables 'Enhance pointer precision' for consistent 1:1 mouse movement.",
            benefit_key="Predictable aim and cursor muscle memory for gaming and precision work.",
            disadvantage_key="Pointer speed no longer scales dynamically with movement velocity.",
            justification="Windows Control Panel Mouse: MouseSpeed=0, MouseThreshold1=0, MouseThreshold2=0",
            supported_builds="Windows 10 / Windows 11",
            privilege=PrivilegeLevel.STANDARD,
            restart_required=True,
            risk=RiskLevel.SAFE,
            reversible=True,
            registry_ops=[
                RegistrySpec("HKCU", r"Control Panel\Mouse", "MouseSpeed", "REG_SZ", "0", "1"),
                RegistrySpec("HKCU", r"Control Panel\Mouse", "MouseThreshold1", "REG_SZ", "0", "6"),
                RegistrySpec("HKCU", r"Control Panel\Mouse", "MouseThreshold2", "REG_SZ", "0", "10"),
            ],
        ),
        TweakDefinition(
            id="perf_fast_startup",
            module="performance",
            category="power",
            title_key="Disable Fast Startup (Hiberboot)",
            desc_key="Ensures full clean kernel shutdowns on modern NVMe/SSD systems.",
            benefit_key="Prevents stale driver/kernel state accumulation across shutdowns.",
            disadvantage_key="Cold boot may take 1-3 seconds longer.",
            justification="Windows Power Policy: HiberbootEnabled = 0",
            supported_builds="Windows 10 / Windows 11",
            privilege=PrivilegeLevel.ADMIN,
            restart_required=False,
            risk=RiskLevel.LOW,
            reversible=True,
            registry_ops=[
                RegistrySpec(
                    "HKLM",
                    r"SYSTEM\CurrentControlSet\Control\Session Manager\Power",
                    "HiberbootEnabled",
                    "REG_DWORD",
                    0,
                    1,
                ),
            ],
        ),
        TweakDefinition(
            id="perf_hibernation",
            module="performance",
            category="power",
            title_key="Disable Hibernation (hiberfil.sys)",
            desc_key="Disables Windows hibernation and reclaims hiberfil.sys disk space.",
            benefit_key="Frees several gigabytes of SSD space.",
            disadvantage_key="Laptops/PCs cannot hibernate to disk; disables Fast Startup.",
            justification="Windows Power Control: HibernateEnabled = 0",
            supported_builds="Windows 10 / Windows 11",
            privilege=PrivilegeLevel.ADMIN,
            restart_required=False,
            risk=RiskLevel.MODERATE,
            reversible=True,
            registry_ops=[
                RegistrySpec(
                    "HKLM", r"SYSTEM\CurrentControlSet\Control\Power", "HibernateEnabled", "REG_DWORD", 0, 1
                ),
            ],
        ),
        TweakDefinition(
            id="perf_storage_sense",
            module="performance",
            category="storage",
            title_key="Enable Storage Sense",
            desc_key="Allows Windows to automatically clean temporary files when disk space is low.",
            benefit_key="Prevents temporary file buildup safely via built-in Windows maintenance.",
            disadvantage_key="Periodically removes old Recycle Bin/Temp items per Windows policy.",
            justification="Windows StoragePolicy: 01 = 1",
            supported_builds="Windows 10 / Windows 11",
            privilege=PrivilegeLevel.STANDARD,
            restart_required=False,
            risk=RiskLevel.SAFE,
            reversible=True,
            registry_ops=[
                RegistrySpec(
                    "HKCU",
                    r"Software\Microsoft\Windows\CurrentVersion\StorageSense\Parameters\StoragePolicy",
                    "01",
                    "REG_DWORD",
                    1,
                    0,
                ),
            ],
        ),
        TweakDefinition(
            id="perf_sticky_keys_prompt",
            module="performance",
            category="accessibility",
            title_key="Disable Sticky Keys 5x-Shift Prompt",
            desc_key="Stops the Sticky Keys popup when pressing Shift five times during gaming (leaves Sticky Keys toggle available in Settings).",
            benefit_key="Prevents accidental alt-tab/popup interruptions in games.",
            disadvantage_key="Keyboard shortcut to trigger Sticky Keys is disabled.",
            justification="Windows Accessibility Registry: StickyKeys\\Flags = 506",
            supported_builds="Windows 10 / Windows 11",
            privilege=PrivilegeLevel.STANDARD,
            restart_required=False,
            risk=RiskLevel.SAFE,
            reversible=True,
            is_accessibility=True,
            registry_ops=[
                RegistrySpec(
                    "HKCU", r"Control Panel\Accessibility\StickyKeys", "Flags", "REG_SZ", "506", "510"
                ),
            ],
        ),
    ]


BUILTIN_PROFILES: dict[str, dict[str, Any]] = {
    "safe_optimization": {
        "name": "Safe Optimization",
        "description": "Zero-admin, zero-tradeoff responsiveness and cleanup defaults.",
        "power_plan": "balanced",
        "tweak_ids": [
            "perf_bg_uwp_apps",
            "perf_menu_show_delay",
            "perf_wallpaper_quality",
            "perf_storage_sense",
        ],
    },
    "balanced_performance": {
        "name": "Balanced Performance",
        "description": "Recommended daily-driver tuning with low-risk background and Edge optimizations.",
        "power_plan": "balanced",
        "tweak_ids": [
            "perf_bg_uwp_apps",
            "perf_delivery_opt",
            "perf_edge_startup_boost",
            "perf_menu_show_delay",
            "perf_wallpaper_quality",
            "perf_storage_sense",
        ],
    },
    "competitive_gaming": {
        "name": "Competitive Gaming",
        "description": "High-performance power, 1:1 raw mouse input, no Sticky Keys interruption, minimal background wakeups.",
        "power_plan": "high",
        "tweak_ids": [
            "perf_bg_uwp_apps",
            "perf_delivery_opt",
            "perf_edge_startup_boost",
            "perf_menu_show_delay",
            "perf_window_animations",
            "perf_mouse_acceleration",
            "perf_sticky_keys_prompt",
        ],
    },
    "low_resource": {
        "name": "Low Resource Mode",
        "description": "Reduces background app wakeups, animations, and browser pre-loading on low-RAM PCs.",
        "power_plan": "balanced",
        "tweak_ids": [
            "perf_bg_uwp_apps",
            "perf_edge_startup_boost",
            "perf_window_animations",
            "perf_delivery_opt",
        ],
    },
    "laptop_battery": {
        "name": "Laptop Battery Mode",
        "description": "Power Saver plan with reduced background wakeups; preserves hibernation for lid-close battery safety.",
        "power_plan": "saver",
        "tweak_ids": ["perf_bg_uwp_apps", "perf_edge_startup_boost", "perf_storage_sense"],
    },
    "privacy_focus": {
        "name": "Privacy Focus",
        "description": "Minimizes background P2P delivery, Edge background mode, and background UWP wakeups.",
        "power_plan": "balanced",
        "tweak_ids": ["perf_bg_uwp_apps", "perf_delivery_opt", "perf_edge_startup_boost"],
    },
    "custom": {
        "name": "Custom Profile",
        "description": "User-customized selection or imported validated JSON profile.",
        "power_plan": "balanced",
        "tweak_ids": [],
    },
}


class PerformanceManager:
    def __init__(self, adapter: SystemAdapter, recovery: BackupRecoveryEngine, engine: TweakEngine) -> None:
        self.adapter = adapter
        self.recovery = recovery
        self.engine = engine
        self.tweaks = {t.id: t for t in get_performance_tweaks()}

    def set_power_plan(self, plan_key: str) -> OperationResult:
        if plan_key not in POWER_PLANS:
            return OperationResult(
                False, OperationType.SET_POWER_PLAN.value, f"Unknown power plan: {plan_key}"
            )
        guid, label = POWER_PLANS[plan_key]
        if not self.adapter.is_windows:
            return OperationResult(
                False, OperationType.SET_POWER_PLAN.value, "Power plans require Windows.", exit_code=-1
            )
        tx = self.recovery.begin_transaction(
            "performance", f"Switch power plan to {label}", capture_power_plan=True
        )
        res = self.adapter.run_command(["powercfg", "/setactive", guid], timeout=10)
        if res.returncode != 0:
            # Try duplicating scheme if hidden on OEM laptop
            self.adapter.run_command(["powercfg", "-duplicatescheme", guid], timeout=10)
            res = self.adapter.run_command(["powercfg", "/setactive", guid], timeout=10)
        if res.returncode != 0:
            self.recovery.mark_interrupted(tx)
            return OperationResult(
                False,
                OperationType.SET_POWER_PLAN.value,
                res.stderr.strip() or res.stdout.strip() or "Failed to activate power plan.",
                transaction_id=tx.transaction_id,
                exit_code=res.returncode,
            )
        self.recovery.commit_transaction(tx)
        return OperationResult(
            True,
            OperationType.SET_POWER_PLAN.value,
            f"Activated {label}",
            verified=True,
            transaction_id=tx.transaction_id,
        )

    def validate_profile_payload(self, raw: dict[str, Any]) -> tuple[bool, str, dict[str, Any]]:
        if not isinstance(raw, dict):
            return False, "Profile must be a JSON object.", {}
        if raw.get("schema") != "nar-profile-v2":
            return False, "Unsupported schema; expected 'nar-profile-v2'.", {}
        forbidden_keys = {"script", "command", "powershell", "cmd", "exec", "shell"}
        if forbidden_keys.intersection({str(k).lower() for k in raw}):
            return False, "Executable scripts or shell commands are rejected in profiles.", {}
        tweak_ids = raw.get("tweak_ids", [])
        if not isinstance(tweak_ids, list):
            return False, "tweak_ids must be a list.", {}
        unknown = [tid for tid in tweak_ids if tid not in self.tweaks]
        if unknown:
            return False, f"Unsupported or unrecognized tweak IDs: {', '.join(map(str, unknown))}", {}
        plan = raw.get("power_plan", "balanced")
        if plan not in POWER_PLANS:
            return False, f"Unsupported power_plan: {plan}", {}
        return (
            True,
            "Valid profile",
            {
                "schema": "nar-profile-v2",
                "name": str(raw.get("name", "Imported Profile"))[:80],
                "description": str(raw.get("description", ""))[:240],
                "power_plan": plan,
                "tweak_ids": list(dict.fromkeys(tweak_ids)),
            },
        )

    def export_profile(
        self, dest: Path, name: str, description: str, power_plan: str, tweak_ids: list[str]
    ) -> OperationResult:
        payload = {
            "schema": "nar-profile-v2",
            "name": name,
            "description": description,
            "power_plan": power_plan if power_plan in POWER_PLANS else "balanced",
            "tweak_ids": [tid for tid in tweak_ids if tid in self.tweaks],
        }
        dest.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
        return OperationResult(True, "export_profile", f"Exported profile to {dest}")

    def import_profile(self, src: Path) -> tuple[OperationResult, dict[str, Any]]:
        try:
            raw = json.loads(src.read_text(encoding="utf-8"))
        except Exception as exc:
            return OperationResult(False, "import_profile", f"Invalid JSON: {exc}"), {}
        ok, msg, cleaned = self.validate_profile_payload(raw)
        return OperationResult(ok, "import_profile", msg, verified=ok), cleaned

    def apply_profile(self, tweak_ids: list[str], power_plan: str | None = None) -> list[OperationResult]:
        results: list[OperationResult] = []
        if power_plan:
            results.append(self.set_power_plan(power_plan))
        for tid in tweak_ids:
            tweak = self.tweaks.get(tid)
            if tweak:
                results.append(self.engine.apply_tweak(tweak, optimize=True))
        return results
