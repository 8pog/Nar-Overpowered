"""Core typed domain models for NAR OVERPOWERED V2.0."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class RiskLevel(str, Enum):
    SAFE = "safe"
    LOW = "low"
    MODERATE = "moderate"
    HIGH = "high"
    PROTECTED = "protected"


class FeatureStatus(str, Enum):
    ENABLED = "enabled"
    DISABLED = "disabled"
    UNSUPPORTED = "unsupported"
    NOT_INSTALLED = "not_installed"
    MANAGED_BY_ORG = "managed_by_org"
    RESTART_REQUIRED = "restart_required"
    UNKNOWN = "unknown"


class PrivilegeLevel(str, Enum):
    STANDARD = "standard"
    ADMIN = "admin"


@dataclass(frozen=True)
class RegistrySpec:
    hive: str  # "HKCU" | "HKLM"
    path: str
    name: str
    value_type: str  # "REG_DWORD" | "REG_SZ"
    optimized_value: Any
    default_value: Any
    delete_on_default: bool = False
    view: str = "64"


@dataclass
class TweakDefinition:
    id: str
    module: str
    category: str
    title_key: str
    desc_key: str
    benefit_key: str
    disadvantage_key: str
    justification: str
    supported_builds: str
    privilege: PrivilegeLevel
    restart_required: bool
    risk: RiskLevel
    reversible: bool
    registry_ops: list[RegistrySpec] = field(default_factory=list)
    service_name: str | None = None
    service_optimized_start: int | None = None
    service_default_start: int | None = None
    power_plan_guid: str | None = None
    min_build: int = 19041
    is_accessibility: bool = False
    policy_hive_path: tuple[str, str, str] | None = None  # For GPO detection


@dataclass
class TweakRuntimeState:
    tweak_id: str
    status: FeatureStatus
    current_value_label: str
    proposed_value_label: str
    can_modify: bool
    reason: str = ""


@dataclass
class OperationResult:
    success: bool
    operation_id: str
    message: str
    partial: bool = False
    verified: bool = False
    requires_restart: bool = False
    requires_elevation: bool = False
    cancelled: bool = False
    exit_code: int = 0
    stdout: str = ""
    stderr: str = ""
    transaction_id: str | None = None
    details: dict[str, Any] = field(default_factory=dict)


@dataclass
class RegistryBackupEntry:
    hive: str
    path: str
    name: str
    value_type: str
    original_value: Any
    existed: bool
    view: str = "64"


@dataclass
class ServiceBackupEntry:
    service_name: str
    original_start_type: str  # "auto" | "demand" | "disabled" | "delayed-auto"
    original_state: str  # "RUNNING" | "STOPPED"


@dataclass
class PowerPlanBackupEntry:
    original_guid: str
    original_name: str


@dataclass
class BackupTransaction:
    transaction_id: str
    timestamp: str
    module: str
    description: str
    status: str  # "in_progress" | "committed" | "rolled_back" | "interrupted"
    registry_entries: list[RegistryBackupEntry] = field(default_factory=list)
    service_entries: list[ServiceBackupEntry] = field(default_factory=list)
    power_entries: list[PowerPlanBackupEntry] = field(default_factory=list)
    restore_point_attempted: bool = False
    restore_point_created: bool = False


@dataclass
class AppSettings:
    version: int = 2
    theme: str = "dark"  # "dark" | "light" | "system"
    language: str = "en"  # "en" | "ar"
    ui_scale: float = 1.0
    motion_intensity: str = "normal"  # "normal" | "reduced" | "off"
    reduce_motion: bool = False
    sidebar_width: int = 238
    compact: bool = False
    animation_speed: float = 1.0
    tray_enabled: bool = False
    skip_intro: bool = False
    sidebar_collapsed: bool = False
    sounds_enabled: bool = False
    sound_volume: float = 0.45
    monitor_interval_ms: int = 2000
    background_monitoring: bool = True
    pause_when_minimized: bool = True
    low_resource_mode: bool = False
    auto_backup: bool = True
    confirm_low_risk: bool = True
    log_retention_days: int = 30
    check_updates_on_start: bool = False
    gaming_auto_restore: bool = True
    gaming_mute_sounds: bool = True
    telemetry_opt_in: bool = False
    custom_game_paths: dict[str, str] = field(default_factory=dict)
    gaming_allowlist: list[str] = field(
        default_factory=lambda: [
            "steam.exe",
            "steamwebhelper.exe",
            "discord.exe",
            "nvcontainer.exe",
            "amdow.exe",
            "audiodg.exe",
            "vgc.exe",
            "faceitclient.exe",
            "easyanticheat.exe",
        ]
    )
