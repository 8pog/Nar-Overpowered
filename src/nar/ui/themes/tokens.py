"""Exact NAR OVERPOWERED design tokens aligned with nar.best."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ThemePalette:
    name: str
    bg: str
    surface_secondary: str
    surface_primary: str
    surface_elevated: str
    surface_hover: str
    border: str
    text_primary: str
    text_muted: str
    disabled: str
    nar_fire: str
    accent: str
    success: str
    warning: str
    danger: str
    info: str


DARK_PALETTE = ThemePalette(
    name="dark",
    bg="#080808",
    surface_secondary="#101010",
    surface_primary="#151515",
    surface_elevated="#1C1C1C",
    surface_hover="#242424",
    border="#323232",
    text_primary="#F5F5F5",
    text_muted="#B6B6B6",
    disabled="#666666",
    nar_fire="#FF6500",
    accent="#FF7A18",
    success="#22C55E",
    warning="#F59E0B",
    danger="#EF4444",
    info="#60A5FA",
)

LIGHT_PALETTE = ThemePalette(
    name="light",
    bg="#FAF9F7",
    surface_secondary="#F3F1EE",
    surface_primary="#FFFFFF",
    surface_elevated="#FFFFFF",
    surface_hover="#EFECE8",
    border="#CCCCCC",
    text_primary="#141414",
    text_muted="#555555",
    disabled="#999999",
    nar_fire="#FF6500",
    accent="#A43D00",
    success="#16A34A",
    warning="#D97706",
    danger="#DC2626",
    info="#2563EB",
)


def resolve_palette(theme_mode: str) -> ThemePalette:
    if theme_mode == "light":
        return LIGHT_PALETTE
    if theme_mode == "system":
        try:
            from PySide6.QtCore import Qt
            from PySide6.QtGui import QGuiApplication

            scheme = QGuiApplication.styleHints().colorScheme()
            if scheme == Qt.ColorScheme.Light:
                return LIGHT_PALETTE
        except Exception:
            pass
    return DARK_PALETTE
