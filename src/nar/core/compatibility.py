"""Windows compatibility, build detection, and organization policy checks."""

from __future__ import annotations

import os
import platform
import sys
from dataclasses import dataclass


@dataclass(frozen=True)
class WindowsEnvironment:
    is_windows: bool
    os_name: str
    edition: str
    version: str
    build_number: int
    architecture: str
    is_windows_11: bool
    is_supported: bool
    support_note: str


def detect_windows_environment() -> WindowsEnvironment:
    arch = platform.machine() or "unknown"
    if os.name != "nt":
        return WindowsEnvironment(
            is_windows=False,
            os_name=platform.system(),
            edition="Non-Windows",
            version=platform.release(),
            build_number=0,
            architecture=arch,
            is_windows_11=False,
            is_supported=False,
            support_note="Running in non-Windows preview/test mode; live Windows registry & service mutations are disabled.",
        )

    win_ver = sys.getwindowsversion()
    build = int(getattr(win_ver, "build", 0))
    is_win11 = build >= 22000
    edition = "Windows"
    try:
        import winreg

        with winreg.OpenKey(
            winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows NT\CurrentVersion"
        ) as key:
            product_name, _ = winreg.QueryValueEx(key, "ProductName")
            edition_id, _ = winreg.QueryValueEx(key, "EditionID")
            edition = f"{product_name} ({edition_id})"
            if is_win11 and "Windows 10" in edition:
                edition = edition.replace("Windows 10", "Windows 11")
    except OSError:
        edition = f"Windows (Build {build})"

    supported = build >= 19041  # Windows 10 2004+ / Windows 11
    note = (
        "Supported Windows build"
        if supported
        else f"Build {build} is older than Windows 10 2004 (19041); some policies may be unsupported."
    )
    return WindowsEnvironment(
        is_windows=True,
        os_name="Windows",
        edition=edition,
        version="11" if is_win11 else "10",
        build_number=build,
        architecture=arch,
        is_windows_11=is_win11,
        is_supported=supported,
        support_note=note,
    )


def is_build_supported(env: WindowsEnvironment, min_build: int) -> bool:
    if not env.is_windows:
        return False
    return env.build_number >= min_build
