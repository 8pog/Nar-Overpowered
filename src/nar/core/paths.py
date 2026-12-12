"""Application data and bundled resource path resolution (dev & frozen PyInstaller)."""

from __future__ import annotations

import os
import sys
from pathlib import Path


def get_bundle_root() -> Path:
    """Return the root directory containing bundled assets."""
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        return Path(meipass)
    # src/nar/core/paths.py -> repo root is 3 parents up from src/nar/core
    return Path(__file__).resolve().parents[3]


def get_asset_path(*parts: str) -> Path:
    return get_bundle_root() / "assets" / Path(*parts)


def get_app_data_dir() -> Path:
    """Return OS-appropriate persistent application data directory."""
    if os.name == "nt":
        base = Path(os.environ.get("APPDATA", Path.home() / "AppData" / "Roaming"))
        root = base / "ABUNAR" / "NarOverpowered"
    else:
        base = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))
        root = base / "nar-overpowered"
    root.mkdir(parents=True, exist_ok=True)
    return root


def get_backups_dir() -> Path:
    path = get_app_data_dir() / "backups"
    path.mkdir(parents=True, exist_ok=True)
    return path


def get_logs_dir() -> Path:
    path = get_app_data_dir() / "logs"
    path.mkdir(parents=True, exist_ok=True)
    return path


def get_profiles_dir() -> Path:
    path = get_app_data_dir() / "profiles"
    path.mkdir(parents=True, exist_ok=True)
    return path
