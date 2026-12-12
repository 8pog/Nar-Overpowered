"""Versioned local configuration persistence for NAR OVERPOWERED V2.0."""

from __future__ import annotations

import json
import os
from dataclasses import asdict
from pathlib import Path
from typing import Any

from nar.core.models import AppSettings
from nar.core.paths import get_app_data_dir

CONFIG_FILENAME = "config.json"


class ConfigManager:
    def __init__(self, config_path: Path | None = None) -> None:
        self.path = config_path or (get_app_data_dir() / CONFIG_FILENAME)

    def load(self) -> AppSettings:
        if not self.path.exists():
            return AppSettings()
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
            if not isinstance(raw, dict):
                return AppSettings()
            return self._validate(raw)
        except (OSError, json.JSONDecodeError, TypeError, ValueError):
            return AppSettings()

    def save(self, settings: AppSettings) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        payload = asdict(settings)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
        os.replace(tmp, self.path)

    def _validate(self, raw: dict[str, Any]) -> AppSettings:
        defaults = AppSettings()
        theme = raw.get("theme", defaults.theme)
        if theme not in ("dark", "light", "system"):
            theme = defaults.theme

        language = raw.get("language", defaults.language)
        if language not in ("en", "ar"):
            language = defaults.language

        motion = raw.get("motion_intensity", defaults.motion_intensity)
        if motion not in ("normal", "reduced", "off"):
            motion = defaults.motion_intensity

        try:
            ui_scale = max(0.85, min(1.5, float(raw.get("ui_scale", defaults.ui_scale))))
        except (TypeError, ValueError):
            ui_scale = defaults.ui_scale

        try:
            sound_vol = max(0.0, min(1.0, float(raw.get("sound_volume", defaults.sound_volume))))
        except (TypeError, ValueError):
            sound_vol = defaults.sound_volume

        try:
            interval = max(
                1000, min(10000, int(raw.get("monitor_interval_ms", defaults.monitor_interval_ms)))
            )
        except (TypeError, ValueError):
            interval = defaults.monitor_interval_ms

        try:
            retention = max(1, min(365, int(raw.get("log_retention_days", defaults.log_retention_days))))
        except (TypeError, ValueError):
            retention = defaults.log_retention_days

        custom_paths = raw.get("custom_game_paths", {})
        if not isinstance(custom_paths, dict):
            custom_paths = {}
        clean_paths = {
            str(k): str(v) for k, v in custom_paths.items() if isinstance(k, str) and isinstance(v, str)
        }

        allowlist = raw.get("gaming_allowlist", defaults.gaming_allowlist)
        if not isinstance(allowlist, list):
            allowlist = defaults.gaming_allowlist
        clean_allow = [str(x).lower() for x in allowlist if isinstance(x, str) and x.strip()]

        return AppSettings(
            version=2,
            theme=theme,
            language=language,
            ui_scale=ui_scale,
            motion_intensity=motion,
            reduce_motion=bool(raw.get("reduce_motion", defaults.reduce_motion)),
            sidebar_width=raw.get("sidebar_width") if raw.get("sidebar_width") in (210, 238, 270) else 238,
            compact=bool(raw.get("compact", False)),
            animation_speed=raw.get("animation_speed")
            if raw.get("animation_speed") in (0.75, 1.0, 1.5)
            else 1.0,
            tray_enabled=bool(raw.get("tray_enabled", False)),
            skip_intro=bool(raw.get("skip_intro", defaults.skip_intro)),
            sidebar_collapsed=bool(raw.get("sidebar_collapsed", defaults.sidebar_collapsed)),
            sounds_enabled=bool(raw.get("sounds_enabled", defaults.sounds_enabled)),
            sound_volume=sound_vol,
            monitor_interval_ms=interval,
            background_monitoring=bool(raw.get("background_monitoring", defaults.background_monitoring)),
            pause_when_minimized=bool(raw.get("pause_when_minimized", defaults.pause_when_minimized)),
            low_resource_mode=bool(raw.get("low_resource_mode", defaults.low_resource_mode)),
            auto_backup=bool(raw.get("auto_backup", defaults.auto_backup)),
            confirm_low_risk=bool(raw.get("confirm_low_risk", defaults.confirm_low_risk)),
            log_retention_days=retention,
            check_updates_on_start=bool(raw.get("check_updates_on_start", defaults.check_updates_on_start)),
            gaming_auto_restore=bool(raw.get("gaming_auto_restore", defaults.gaming_auto_restore)),
            gaming_mute_sounds=bool(raw.get("gaming_mute_sounds", defaults.gaming_mute_sounds)),
            telemetry_opt_in=bool(raw.get("telemetry_opt_in", False)),
            custom_game_paths=clean_paths,
            gaming_allowlist=clean_allow or defaults.gaming_allowlist,
        )
