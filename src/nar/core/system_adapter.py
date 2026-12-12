"""System adapter interface isolating Windows APIs/subprocesses for safety and testability."""

from __future__ import annotations

import os
import subprocess
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any


@dataclass
class SubprocessOutcome:
    returncode: int
    stdout: str
    stderr: str
    timed_out: bool = False


class SystemAdapter(ABC):
    """Abstract interface for OS-level operations (Registry, Services, Processes, Power)."""

    @property
    @abstractmethod
    def is_windows(self) -> bool: ...

    @abstractmethod
    def is_admin(self) -> bool: ...

    @abstractmethod
    def reg_read(self, hive: str, path: str, name: str, view: str = "64") -> tuple[bool, Any, str]:
        """Return (exists, value, value_type)."""

    @abstractmethod
    def reg_write(
        self, hive: str, path: str, name: str, value: Any, value_type: str, view: str = "64"
    ) -> tuple[bool, str]:
        """Write registry value. Return (ok, error_msg)."""

    @abstractmethod
    def reg_delete_value(self, hive: str, path: str, name: str, view: str = "64") -> tuple[bool, str]:
        """Delete registry value if present. Return (ok, error_msg)."""

    @abstractmethod
    def reg_delete_tree(self, hive: str, path: str, view: str = "64") -> tuple[bool, str]:
        """Delete registry key tree if present. Return (ok, error_msg)."""

    @abstractmethod
    def reg_key_exists(self, hive: str, path: str, view: str = "64") -> bool: ...

    @abstractmethod
    def run_command(self, args: list[str], timeout: int = 30) -> SubprocessOutcome:
        """Execute a validated argument array without shell=True."""

    @abstractmethod
    def get_service_info(self, service_name: str) -> dict[str, str] | None: ...

    @abstractmethod
    def set_service_start(self, service_name: str, start_mode: str) -> tuple[bool, str]: ...

    @abstractmethod
    def control_service(self, service_name: str, action: str) -> tuple[bool, str]: ...


class WindowsSystemAdapter(SystemAdapter):
    """Production Windows implementation using winreg, ctypes, and subprocess.run (no shell=True)."""

    @property
    def is_windows(self) -> bool:
        return os.name == "nt"

    def is_admin(self) -> bool:
        if not self.is_windows:
            return False
        try:
            import ctypes

            return bool(ctypes.windll.shell32.IsUserAnAdmin())
        except Exception:
            return False

    def _hive_const(self, hive: str) -> int:
        import winreg

        mapping = {
            "HKCU": winreg.HKEY_CURRENT_USER,
            "HKLM": winreg.HKEY_LOCAL_MACHINE,
            "HKCR": winreg.HKEY_CLASSES_ROOT,
        }
        if hive not in mapping:
            raise ValueError(f"Unsupported registry hive: {hive}")
        return mapping[hive]

    def _view_flag(self, view: str) -> int:
        import winreg

        return winreg.KEY_WOW64_32KEY if view == "32" else winreg.KEY_WOW64_64KEY

    def reg_read(self, hive: str, path: str, name: str, view: str = "64") -> tuple[bool, Any, str]:
        if not self.is_windows:
            return False, None, ""
        import winreg

        try:
            flags = winreg.KEY_READ | self._view_flag(view)
            with winreg.OpenKey(self._hive_const(hive), path, 0, flags) as key:
                val, reg_type = winreg.QueryValueEx(key, name)
                t_name = "REG_DWORD" if reg_type == winreg.REG_DWORD else "REG_SZ"
                return True, val, t_name
        except FileNotFoundError:
            return False, None, ""
        except OSError:
            return False, None, ""

    def reg_write(
        self, hive: str, path: str, name: str, value: Any, value_type: str, view: str = "64"
    ) -> tuple[bool, str]:
        if not self.is_windows:
            return False, "Not running on Windows"
        import winreg

        try:
            flags = winreg.KEY_WRITE | self._view_flag(view)
            with winreg.CreateKeyEx(self._hive_const(hive), path, 0, flags) as key:
                if value_type == "REG_DWORD":
                    winreg.SetValueEx(key, name, 0, winreg.REG_DWORD, int(value))
                else:
                    winreg.SetValueEx(key, name, 0, winreg.REG_SZ, str(value))
            return True, ""
        except PermissionError as exc:
            return False, f"Access denied: {exc}"
        except OSError as exc:
            return False, str(exc)

    def reg_delete_value(self, hive: str, path: str, name: str, view: str = "64") -> tuple[bool, str]:
        if not self.is_windows:
            return False, "Not running on Windows"
        import winreg

        try:
            flags = winreg.KEY_SET_VALUE | self._view_flag(view)
            with winreg.OpenKey(self._hive_const(hive), path, 0, flags) as key:
                winreg.DeleteValue(key, name)
            return True, ""
        except FileNotFoundError:
            return True, ""
        except PermissionError as exc:
            return False, f"Access denied: {exc}"
        except OSError as exc:
            return False, str(exc)

    def reg_delete_tree(self, hive: str, path: str, view: str = "64") -> tuple[bool, str]:
        if not self.is_windows:
            return False, "Not running on Windows"
        res = self.run_command(["reg", "delete", f"{hive}\\{path}", "/f"], timeout=15)
        if res.returncode == 0 or "unable to find" in res.stderr.lower():
            return True, ""
        return False, res.stderr.strip() or res.stdout.strip() or f"reg delete exited {res.returncode}"

    def reg_key_exists(self, hive: str, path: str, view: str = "64") -> bool:
        if not self.is_windows:
            return False
        import winreg

        try:
            flags = winreg.KEY_READ | self._view_flag(view)
            with winreg.OpenKey(self._hive_const(hive), path, 0, flags):
                return True
        except OSError:
            return False

    def run_command(self, args: list[str], timeout: int = 30) -> SubprocessOutcome:
        creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0) if self.is_windows else 0
        try:
            proc = subprocess.run(
                args,
                shell=False,
                capture_output=True,
                text=True,
                timeout=timeout,
                creationflags=creationflags,
            )
            return SubprocessOutcome(proc.returncode, proc.stdout or "", proc.stderr or "", False)
        except subprocess.TimeoutExpired as exc:
            return SubprocessOutcome(
                -1,
                exc.stdout.decode() if isinstance(exc.stdout, bytes) else (exc.stdout or ""),
                f"Command timed out after {timeout}s",
                True,
            )
        except OSError as exc:
            return SubprocessOutcome(-1, "", str(exc), False)

    def get_service_info(self, service_name: str) -> dict[str, str] | None:
        if not self.is_windows:
            return None
        q = self.run_command(["sc.exe", "query", service_name], timeout=10)
        qc = self.run_command(["sc.exe", "qc", service_name], timeout=10)
        if q.returncode != 0:
            return None
        state = "UNKNOWN"
        for line in q.stdout.splitlines():
            if "STATE" in line:
                if "RUNNING" in line:
                    state = "RUNNING"
                elif "STOPPED" in line:
                    state = "STOPPED"
        start_type = "demand"
        for line in qc.stdout.splitlines():
            if "START_TYPE" in line:
                low = line.lower()
                if "disabled" in low:
                    start_type = "disabled"
                elif "auto_start" in low:
                    start_type = "delayed-auto" if "delayed" in low else "auto"
                elif "demand_start" in low:
                    start_type = "demand"
        return {"name": service_name, "state": state, "start_type": start_mode_normalize(start_type)}

    def set_service_start(self, service_name: str, start_mode: str) -> tuple[bool, str]:
        if start_mode not in ("auto", "demand", "disabled", "delayed-auto"):
            return False, f"Invalid start mode: {start_mode}"
        res = self.run_command(["sc.exe", "config", service_name, f"start= {start_mode}"], timeout=15)
        if res.returncode == 0:
            return True, ""
        return False, res.stderr.strip() or res.stdout.strip() or f"sc config failed ({res.returncode})"

    def control_service(self, service_name: str, action: str) -> tuple[bool, str]:
        if action not in ("start", "stop"):
            return False, f"Invalid service action: {action}"
        res = self.run_command(["sc.exe", action, service_name], timeout=20)
        if res.returncode == 0:
            return True, ""
        # 1062 = service not started when stopping; 1056 = already running when starting
        out = (res.stdout + res.stderr).lower()
        if action == "stop" and ("1062" in out or "not been started" in out):
            return True, ""
        if action == "start" and ("1056" in out or "already running" in out):
            return True, ""
        return False, res.stderr.strip() or res.stdout.strip() or f"sc {action} failed ({res.returncode})"


def start_mode_normalize(mode: str) -> str:
    return mode if mode in ("auto", "demand", "disabled", "delayed-auto") else "demand"


class MockSystemAdapter(SystemAdapter):
    """In-memory deterministic Windows adapter for automated testing and non-Windows preview."""

    def __init__(self, admin: bool = True, windows: bool = True) -> None:
        self._admin = admin
        self._windows = windows
        self.registry: dict[tuple[str, str, str, str], tuple[Any, str]] = {}
        self.services: dict[str, dict[str, str]] = {
            "DoSvc": {"name": "DoSvc", "state": "RUNNING", "start_type": "delayed-auto"},
            "DiagTrack": {"name": "DiagTrack", "state": "RUNNING", "start_type": "auto"},
            "SysMain": {"name": "SysMain", "state": "RUNNING", "start_type": "auto"},
            "WSearch": {"name": "WSearch", "state": "RUNNING", "start_type": "delayed-auto"},
        }
        self.active_power_guid = "381b4222-f694-41f0-9685-ff5bb260df2e"
        self.installed_packages: list[dict[str, str]] = [
            {
                "Name": "Microsoft.WindowsCamera",
                "PackageFullName": "Microsoft.WindowsCamera_2024.1_x64__8wekyb3d8bbwe",
                "Publisher": "CN=Microsoft Corporation",
                "Version": "2024.2408.1.0",
            },
            {
                "Name": "Clipchamp.Clipchamp",
                "PackageFullName": "Clipchamp.Clipchamp_3.1.0_x64__yxz26nhyzhsrt",
                "Publisher": "CN=Clipchamp Pty Ltd",
                "Version": "3.1.10920.0",
            },
            {
                "Name": "Microsoft.BingNews",
                "PackageFullName": "Microsoft.BingNews_4.55.0_x64__8wekyb3d8bbwe",
                "Publisher": "CN=Microsoft Corporation",
                "Version": "4.55.62231.0",
            },
            {
                "Name": "Microsoft.WindowsStore",
                "PackageFullName": "Microsoft.WindowsStore_22409.1401.0_x64__8wekyb3d8bbwe",
                "Publisher": "CN=Microsoft Corporation",
                "Version": "22409.1401.0",
            },
            {
                "Name": "Microsoft.WebView2Runtime",
                "PackageFullName": "Microsoft.WebView2Runtime_1.0_x64__8wekyb3d8bbwe",
                "Publisher": "CN=Microsoft Corporation",
                "Version": "129.0.0.0",
            },
        ]
        self.command_log: list[list[str]] = []
        self.fail_next_write: str | None = None
        self.fail_next_command: int | None = None

    @property
    def is_windows(self) -> bool:
        return self._windows

    def is_admin(self) -> bool:
        return self._admin

    def reg_read(self, hive: str, path: str, name: str, view: str = "64") -> tuple[bool, Any, str]:
        key = (hive, path.lower(), name.lower(), view)
        if key in self.registry:
            val, vtype = self.registry[key]
            return True, val, vtype
        return False, None, ""

    def reg_write(
        self, hive: str, path: str, name: str, value: Any, value_type: str, view: str = "64"
    ) -> tuple[bool, str]:
        if self.fail_next_write:
            msg = self.fail_next_write
            self.fail_next_write = None
            return False, msg
        if hive == "HKLM" and not self._admin:
            return False, "Access denied: Administrator privileges required for HKLM"
        key = (hive, path.lower(), name.lower(), view)
        val = int(value) if value_type == "REG_DWORD" else str(value)
        self.registry[key] = (val, value_type)
        return True, ""

    def reg_delete_value(self, hive: str, path: str, name: str, view: str = "64") -> tuple[bool, str]:
        if hive == "HKLM" and not self._admin:
            return False, "Access denied: Administrator privileges required for HKLM"
        key = (hive, path.lower(), name.lower(), view)
        self.registry.pop(key, None)
        return True, ""

    def reg_delete_tree(self, hive: str, path: str, view: str = "64") -> tuple[bool, str]:
        if hive == "HKLM" and not self._admin:
            return False, "Access denied"
        prefix = path.lower()
        to_del = [k for k in self.registry if k[0] == hive and k[1].startswith(prefix) and k[3] == view]
        for k in to_del:
            del self.registry[k]
        return True, ""

    def reg_key_exists(self, hive: str, path: str, view: str = "64") -> bool:
        prefix = path.lower()
        return any(k[0] == hive and k[1] == prefix and k[3] == view for k in self.registry)

    def run_command(self, args: list[str], timeout: int = 30) -> SubprocessOutcome:
        self.command_log.append(list(args))
        if self.fail_next_command is not None:
            rc = self.fail_next_command
            self.fail_next_command = None
            return SubprocessOutcome(rc, "", f"Mocked command failure ({rc})", False)
        joined = " ".join(args).lower()
        if "powercfg" in joined and "/getactivescheme" in joined:
            return SubprocessOutcome(0, f"Power Scheme GUID: {self.active_power_guid}  (Balanced)", "", False)
        if "powercfg" in joined and "/setactive" in joined:
            self.active_power_guid = args[-1]
            return SubprocessOutcome(0, "", "", False)
        if "get-appxpackage" in joined and "remove-appxpackage" not in joined:
            import json

            return SubprocessOutcome(0, json.dumps(self.installed_packages), "", False)
        if "remove-appxpackage" in joined:
            for pkg in list(self.installed_packages):
                if pkg["PackageFullName"].lower() in joined or pkg["Name"].lower() in joined:
                    self.installed_packages.remove(pkg)
                    return SubprocessOutcome(0, "", "", False)
            return SubprocessOutcome(1, "", "Package not found", False)
        return SubprocessOutcome(0, "OK", "", False)

    def get_service_info(self, service_name: str) -> dict[str, str] | None:
        return dict(self.services[service_name]) if service_name in self.services else None

    def set_service_start(self, service_name: str, start_mode: str) -> tuple[bool, str]:
        if not self._admin:
            return False, "Access denied: Administrator privileges required"
        if service_name not in self.services:
            return False, f"Service not found: {service_name}"
        self.services[service_name]["start_type"] = start_mode
        return True, ""

    def control_service(self, service_name: str, action: str) -> tuple[bool, str]:
        if not self._admin:
            return False, "Access denied: Administrator privileges required"
        if service_name not in self.services:
            return False, f"Service not found: {service_name}"
        self.services[service_name]["state"] = "RUNNING" if action == "start" else "STOPPED"
        return True, ""
