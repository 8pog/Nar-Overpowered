"""Real-time lightweight hardware & system telemetry monitor."""

from __future__ import annotations

import os
import platform
import subprocess
import time
from collections import deque
from dataclasses import dataclass, field

import psutil

from nar.core.compatibility import WindowsEnvironment, detect_windows_environment
from nar.core.system_adapter import SystemAdapter


@dataclass
class SystemTelemetry:
    cpu_model: str
    cpu_percent: float
    cpu_temp_c: float | None
    gpu_model: str | None
    gpu_percent: float | None
    gpu_temp_c: float | None
    ram_total_gb: float
    ram_used_gb: float
    ram_available_gb: float
    ram_percent: float
    storage_total_gb: float
    storage_used_gb: float
    storage_percent: float
    process_count: int
    uptime_seconds: int
    battery_percent: float | None
    battery_plugged: bool | None
    active_power_plan: str
    pending_restart: bool
    env: WindowsEnvironment
    cpu_history: list[float] = field(default_factory=list)
    ram_history: list[float] = field(default_factory=list)


class SystemMonitor:
    def __init__(self, adapter: SystemAdapter, history_len: int = 45) -> None:
        self.adapter = adapter
        self.env = detect_windows_environment()
        self._cpu_hist: deque[float] = deque(maxlen=history_len)
        self._ram_hist: deque[float] = deque(maxlen=history_len)
        self._cpu_model = self._detect_cpu_model()
        self._gpu_cache: tuple[float, str | None, float | None, float | None] = (0.0, None, None, None)

    def _detect_cpu_model(self) -> str:
        proc = platform.processor().strip()
        if proc and proc != "x86_64":
            return proc
        if os.path.exists("/proc/cpuinfo"):
            try:
                for line in open("/proc/cpuinfo", encoding="utf-8"):
                    if line.startswith("model name"):
                        return line.split(":", 1)[1].strip()
            except OSError:
                pass
        return platform.machine() or "Unavailable"

    def _read_cpu_temp(self) -> float | None:
        try:
            temps = psutil.sensors_temperatures()  # type: ignore[attr-defined]
            if temps:
                for key in ("coretemp", "k10temp", "cpu_thermal", "acpitz"):
                    if temps.get(key):
                        return round(float(temps[key][0].current), 1)
                first = next(iter(temps.values()))
                if first:
                    return round(float(first[0].current), 1)
        except Exception:
            pass
        return None

    def _read_gpu(self) -> tuple[str | None, float | None, float | None]:
        now = time.monotonic()
        if now - self._gpu_cache[0] < 3.0 and self._gpu_cache[1] is not None:
            return self._gpu_cache[1], self._gpu_cache[2], self._gpu_cache[3]
        try:
            flags = getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0
            out = subprocess.run(
                [
                    "nvidia-smi",
                    "--query-gpu=name,utilization.gpu,temperature.gpu",
                    "--format=csv,noheader,nounits",
                ],
                capture_output=True,
                text=True,
                timeout=2,
                creationflags=flags,
            )
            if out.returncode == 0 and out.stdout.strip():
                parts = [p.strip() for p in out.stdout.strip().splitlines()[0].split(",")]
                if len(parts) >= 3:
                    model = parts[0] or None
                    util = float(parts[1]) if parts[1].replace(".", "", 1).isdigit() else None
                    temp = float(parts[2]) if parts[2].replace(".", "", 1).isdigit() else None
                    self._gpu_cache = (now, model, util, temp)
                    return model, util, temp
        except Exception:
            pass
        return None, None, None

    def _read_power_plan(self) -> str:
        if not self.adapter.is_windows:
            return "Unavailable"
        res = self.adapter.run_command(["powercfg", "/getactivescheme"], timeout=5)
        if res.returncode != 0 or not res.stdout:
            return "Unavailable"
        low = res.stdout.lower()
        if "e9a42b02-d5df-448d-aa00-03f14749eb61" in low or "ultimate" in low:
            return "Ultimate Performance"
        if "8c5e7fda-e8bf-4a96-9a85-a6e23a8c635c" in low or "high" in low:
            return "High Performance"
        if "a1841308-3541-4fab-bc81-f71556f20b4a" in low or "power saver" in low:
            return "Power Saver"
        if "381b4222-f694-41f0-9685-ff5bb260df2e" in low or "balanced" in low:
            return "Balanced"
        return res.stdout.strip().split("(")[-1].rstrip(")") if "(" in res.stdout else "Custom"

    def _check_pending_restart(self) -> bool:
        if not self.adapter.is_windows:
            return False
        return self.adapter.reg_key_exists(
            "HKLM", r"SOFTWARE\Microsoft\Windows\CurrentVersion\WindowsUpdate\Auto Update\RebootRequired"
        ) or self.adapter.reg_key_exists(
            "HKLM", r"SOFTWARE\Microsoft\Windows\CurrentVersion\Component Based Servicing\RebootPending"
        )

    def sample(self) -> SystemTelemetry:
        cpu_pct = round(float(psutil.cpu_percent(interval=None)), 1)
        vm = psutil.virtual_memory()
        ram_total = round(vm.total / (1024**3), 2)
        ram_used = round(vm.used / (1024**3), 2)
        ram_avail = round(vm.available / (1024**3), 2)
        ram_pct = round(float(vm.percent), 1)

        root_drive = os.environ.get("SystemDrive", "C:") + "\\" if os.name == "nt" else "/"
        disk = psutil.disk_usage(root_drive)
        d_total = round(disk.total / (1024**3), 1)
        d_used = round(disk.used / (1024**3), 1)
        d_pct = round(float(disk.percent), 1)

        try:
            batt = psutil.sensors_battery()
        except OSError:
            batt = None
        b_pct = round(float(batt.percent), 1) if batt else None
        b_plug = bool(batt.power_plugged) if batt else None

        gpu_model, gpu_pct, gpu_temp = self._read_gpu()
        self._cpu_hist.append(cpu_pct)
        self._ram_hist.append(ram_pct)

        uptime = max(0, int(time.time() - psutil.boot_time()))
        return SystemTelemetry(
            cpu_model=self._cpu_model,
            cpu_percent=cpu_pct,
            cpu_temp_c=self._read_cpu_temp(),
            gpu_model=gpu_model,
            gpu_percent=gpu_pct,
            gpu_temp_c=gpu_temp,
            ram_total_gb=ram_total,
            ram_used_gb=ram_used,
            ram_available_gb=ram_avail,
            ram_percent=ram_pct,
            storage_total_gb=d_total,
            storage_used_gb=d_used,
            storage_percent=d_pct,
            process_count=len(psutil.pids()),
            uptime_seconds=uptime,
            battery_percent=b_pct,
            battery_plugged=b_plug,
            active_power_plan=self._read_power_plan(),
            pending_restart=self._check_pending_restart(),
            env=self.env,
            cpu_history=list(self._cpu_hist),
            ram_history=list(self._ram_hist),
        )
