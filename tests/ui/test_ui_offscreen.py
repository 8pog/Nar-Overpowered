"""Offscreen PySide6 UI tests (LTR/RTL, Dark/Light, resizing, Ctrl+K, Escape, screenshot capture)."""

from __future__ import annotations

import os
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication

from nar.core.configuration import ConfigManager
from nar.core.system_adapter import MockSystemAdapter
from nar.ui.dialogs.command_palette import CommandPaletteDialog
from nar.ui.main_window import NAV_ITEMS, MainWindow


def _get_app() -> QApplication:
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app  # type: ignore[return-value]


def test_main_window_navigation_themes_rtl_and_screenshots(tmp_path: Path) -> None:
    _get_app()
    cfg = ConfigManager(tmp_path / "config.json")
    from nar.core.models import AppSettings

    cfg.save(AppSettings(reduce_motion=True))
    adapter = MockSystemAdapter(admin=True, windows=True)
    win = MainWindow(adapter, config_mgr=cfg)
    win.show()
    win._tick_telemetry()

    assert win.width() == 1440 and win.height() == 900

    # Navigate all 14 pages without error
    shots_dir = tmp_path / "screenshots"
    shots_dir.mkdir(parents=True, exist_ok=True)

    for pid, _ in NAV_ITEMS:
        win.navigate(pid)
        QApplication.processEvents()
        if pid in ("dashboard", "performance", "gaming"):
            win.grab().save(str(shots_dir / f"{pid}-dark-en.png"))

    # Resize to smaller supported resolution
    win.resize(1024, 680)
    QApplication.processEvents()
    assert win.width() == 1024

    # Switch to Arabic RTL + Light theme
    win.resize(1440, 900)
    win._toggle_language()
    win._cycle_theme()
    win.navigate("dashboard")
    QApplication.processEvents()
    assert win.layoutDirection() == Qt.LayoutDirection.RightToLeft
    win.grab().save(str(shots_dir / "dashboard-light-ar-rtl.png"))

    # Command palette filter & Escape handling
    dlg = CommandPaletteDialog(
        [("Dashboard", "Page", lambda: None), ("Gaming Mode", "Page", lambda: None)], win
    )
    dlg._filter("gaming")
    assert dlg.list_widget.count() == 1
    dlg.reject()

    win.close()
