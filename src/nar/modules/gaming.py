"""NAR Gaming Mode: Frame-time stability, allowlisted background control, and auto-restoration."""

from __future__ import annotations

import csv
import json
import time
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path

import psutil

from nar.core.models import OperationResult, RegistrySpec
from nar.core.operation_registry import OperationType
from nar.core.system_adapter import SystemAdapter
from nar.recovery.engine import BackupRecoveryEngine


@dataclass
class GameProfile:
    id: str
    name: str
    executables: list[str]
    custom_path: str = ""
    power_plan_guid: str = "8c5e7fda-e8bf-4a96-9a85-a6e23a8c635c"  # High Performance
    raw_mouse_input: bool = True
    mute_ui_sounds: bool = True
    notes: str = ""


BUILTIN_GAME_PROFILES: dict[str, GameProfile] = {
    "cs2": GameProfile(
        id="cs2",
        name="Counter-Strike 2 (Competitive)",
        executables=["cs2.exe"],
        notes="Preserves Steam, Discord, audio, GPU drivers, networking, and VAC/FACEIT anti-cheat.",
    ),
    "fivem": GameProfile(
        id="fivem",
        name="FiveM",
        executables=["FiveM.exe", "FiveM_GTAProcess.exe"],
        notes="Preserves Steam, Discord, Rockstar Launcher, audio, and network stack.",
    ),
    "valorant": GameProfile(
        id="valorant",
        name="Valorant",
        executables=["VALORANT-Win64-Shipping.exe", "VALORANT.exe"],
        notes="Preserves Riot Vanguard (vgc/vgk), Riot Client, Discord, and audio.",
    ),
    "gtav": GameProfile(
        id="gtav",
        name="Grand Theft Auto V",
        executables=["GTA5.exe", "GTA5_Enhanced.exe"],
        notes="Preserves Rockstar Launcher, Steam/Epic, Discord, and BattlEye.",
    ),
    "custom": GameProfile(
        id="custom",
        name="Custom Game",
        executables=[],
        notes="User-configured game executable path.",
    ),
}

PROTECTED_GAMING_PROCESSES = {
    "steam.exe",
    "steamwebhelper.exe",
    "steamservice.exe",
    "discord.exe",
    "audiodg.exe",
    "svchost.exe",
    "explorer.exe",
    "dwm.exe",
    "csrss.exe",
    "services.exe",
    "lsass.exe",
    "nvcontainer.exe",
    "nvdisplay.container.exe",
    "amdfendrsr.exe",
    "amdow.exe",
    "vgc.exe",
    "vgtray.exe",
    "faceitclient.exe",
    "easyanticheat.exe",
    "beservice.exe",
    "msmpeng.exe",
    "securityhealthservice.exe",
}


@dataclass
class BenchmarkSummary:
    source_file: str
    sample_count: int
    avg_fps: float
    one_percent_low_fps: float
    avg_frametime_ms: float


@dataclass
class GamingSession:
    profile_id: str
    started_at: str
    start_monotonic: float
    transaction_id: str | None = None
    ended_at: str | None = None
    duration_seconds: int = 0
    thermal_warning: str = ""
    suspended_apps: list[str] = field(default_factory=list)


class GamingModeManager:
    def __init__(self, adapter: SystemAdapter, recovery: BackupRecoveryEngine) -> None:
        self.adapter = adapter
        self.recovery = recovery
        self.active_session: GamingSession | None = None
        self.session_history: list[GamingSession] = []

    def detect_running_game(self, profiles: dict[str, GameProfile] | None = None) -> GameProfile | None:
        profs = profiles or BUILTIN_GAME_PROFILES
        running = {p.info["name"].lower() for p in psutil.process_iter(["name"]) if p.info.get("name")}
        for prof in profs.values():
            for exe in prof.executables:
                if exe.lower() in running:
                    return prof
            if prof.custom_path:
                if Path(prof.custom_path).name.lower() in running:
                    return prof
        return None

    def check_laptop_constraints(self) -> str:
        try:
            batt = psutil.sensors_battery()
        except OSError:
            batt = None
        if batt and not batt.power_plugged and batt.percent < 25:
            return f"Battery at {batt.percent:.0f}% on DC power; High Performance plan skipped to avoid throttling/drain."
        return ""

    def activate_session(self, profile: GameProfile, allowlist: list[str]) -> OperationResult:
        if self.active_session is not None:
            return OperationResult(
                False, OperationType.GAMING_SESSION_START.value, "A Gaming Mode session is already active."
            )

        thermal_note = self.check_laptop_constraints()
        reg_specs: list[RegistrySpec] = []
        if profile.raw_mouse_input:
            reg_specs.extend(
                [
                    RegistrySpec("HKCU", r"Control Panel\Mouse", "MouseSpeed", "REG_SZ", "0", "1"),
                    RegistrySpec("HKCU", r"Control Panel\Mouse", "MouseThreshold1", "REG_SZ", "0", "6"),
                    RegistrySpec("HKCU", r"Control Panel\Mouse", "MouseThreshold2", "REG_SZ", "0", "10"),
                ]
            )

        tx = self.recovery.begin_transaction(
            module="gaming",
            description=f"Gaming Mode: {profile.name}",
            registry_specs=reg_specs,
            capture_power_plan=self.adapter.is_windows and not thermal_note,
        )

        if self.adapter.is_windows:
            if not thermal_note:
                current = self.adapter.run_command(["powercfg", "/getactivescheme"], timeout=10)
                if profile.power_plan_guid.lower() not in current.stdout.lower():
                    outcome = self.adapter.run_command(
                        ["powercfg", "/setactive", profile.power_plan_guid], timeout=10
                    )
                    verify = self.adapter.run_command(["powercfg", "/getactivescheme"], timeout=10)
                    if outcome.returncode or profile.power_plan_guid.lower() not in verify.stdout.lower():
                        self.recovery.restore_transaction(tx.transaction_id)
                        return OperationResult(False, "gaming", "Power plan change could not be verified.")
            for spec in reg_specs:
                ok, _ = self.adapter.reg_write(
                    spec.hive, spec.path, spec.name, spec.optimized_value, spec.value_type
                )
                exists, actual, _ = self.adapter.reg_read(spec.hive, spec.path, spec.name)
                if not ok or not exists or actual != spec.optimized_value:
                    self.recovery.restore_transaction(tx.transaction_id)
                    return OperationResult(False, "gaming", "Mouse setting could not be verified.")

        self.recovery.commit_transaction(tx)
        self.active_session = GamingSession(
            profile_id=profile.id,
            started_at=datetime.now(UTC).isoformat(),
            start_monotonic=time.monotonic(),
            transaction_id=tx.transaction_id,
            thermal_warning=thermal_note,
        )
        return OperationResult(
            True,
            OperationType.GAMING_SESSION_START.value,
            f"Gaming Mode active for {profile.name}." + (f" ({thermal_note})" if thermal_note else ""),
            verified=True,
            transaction_id=tx.transaction_id,
        )

    def end_session_and_restore(self) -> OperationResult:
        if self.active_session is None:
            return OperationResult(
                False, OperationType.GAMING_SESSION_END.value, "No active Gaming Mode session."
            )

        sess = self.active_session
        sess.ended_at = datetime.now(UTC).isoformat()
        sess.duration_seconds = max(0, int(time.monotonic() - sess.start_monotonic))

        res = OperationResult(True, OperationType.GAMING_SESSION_END.value, "Session ended.", verified=True)
        if sess.transaction_id:
            res = self.recovery.restore_transaction(sess.transaction_id)

        if not res.success:
            return res
        self.session_history.insert(0, sess)
        self.active_session = None
        return res

    def import_benchmark_log(self, path: Path) -> tuple[OperationResult, BenchmarkSummary | None]:
        """Parse real external PresentMon / CapFrameX CSV or JSON logs without fabricating FPS."""
        try:
            if path.suffix.lower() == ".json":
                data = json.loads(path.read_text(encoding="utf-8"))
                frametimes = [float(x) for x in data.get("frametimes_ms", []) if float(x) > 0]
            else:
                frametimes = []
                with path.open("r", encoding="utf-8", errors="replace") as fh:
                    reader = csv.DictReader(fh)
                    for row in reader:
                        for col in ("MsBetweenPresents", "FrameTime", "frametime_ms"):
                            if row.get(col):
                                val = float(row[col])
                                if val > 0:
                                    frametimes.append(val)
                                break
            if not frametimes:
                return OperationResult(
                    False, "import_benchmark", "No valid frame-time samples found in file."
                ), None

            fps_vals = sorted([1000.0 / ft for ft in frametimes])
            avg_ft = sum(frametimes) / len(frametimes)
            avg_fps = 1000.0 / avg_ft
            idx_1pct = max(0, int(len(fps_vals) * 0.01) - 1)
            one_pct_low = fps_vals[idx_1pct]
            summary = BenchmarkSummary(
                source_file=path.name,
                sample_count=len(frametimes),
                avg_fps=round(avg_fps, 1),
                one_percent_low_fps=round(one_pct_low, 1),
                avg_frametime_ms=round(avg_ft, 2),
            )
            return OperationResult(
                True, "import_benchmark", f"Parsed {len(frametimes)} frame-time samples.", verified=True
            ), summary
        except Exception as exc:
            return OperationResult(False, "import_benchmark", f"Failed to parse benchmark log: {exc}"), None
