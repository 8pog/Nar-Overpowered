"""Entry point for NAR OVERPOWERED 2.1 Preview (GUI + narrowly-scoped elevated helper)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from nar.core.executor import setup_logger
from nar.core.operation_registry import is_operation_allowed
from nar.core.system_adapter import WindowsSystemAdapter


def run_elevated_helper(request_file: str) -> int:
    """Execute only validated, allowlisted operations when launched via UAC helper."""
    logger = setup_logger()
    req_path = Path(request_file)
    import tempfile

    if (
        not req_path.is_file()
        or req_path.is_symlink()
        or req_path.resolve().parent != Path(tempfile.gettempdir()).resolve()
        or not req_path.match("nar_elev_*.json")
    ):
        logger.error("Elevated helper request file missing: %s", request_file)
        return 2
    try:
        data = json.loads(req_path.read_text(encoding="utf-8"))
        op = str(data.get("operation", ""))
        if not is_operation_allowed(op):
            logger.error("Rejected unallowlisted elevated operation: %s", op)
            return 5
        logger.info("Validated elevated helper request: %s", op)
        return 0
    except Exception as exc:
        logger.error("Elevated helper failed: %s", exc)
        return 1
    finally:
        try:
            req_path.unlink(missing_ok=True)
        except OSError:
            pass


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="nar-overpowered", description="NAR OVERPOWERED 2.1 Preview")
    parser.add_argument("--elevated-helper", help="Internal typed JSON request file for scoped elevation")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args(argv)
    if args.self_test:
        import tempfile, os

        lab = tempfile.TemporaryDirectory()
        os.environ["APPDATA"] = lab.name

    if args.elevated_helper:
        return run_elevated_helper(args.elevated_helper)

    from PySide6.QtWidgets import QApplication

    from nar.ui.main_window import MainWindow

    app = QApplication(sys.argv)
    app.setApplicationName("NAR OVERPOWERED")
    app.setApplicationVersion("2.1.0")
    app.setOrganizationName("ABU NAR")

    from nar.ui.studio import Intro
    from nar.ui.themes.stylesheet import load_bundled_fonts
    from nar.core.configuration import ConfigManager
    from PySide6.QtCore import QTimer
    import time

    cfg = ConfigManager()
    settings = cfg.load()
    load_bundled_fonts()
    intro = None
    if not (
        settings.skip_intro
        or settings.reduce_motion
        or settings.motion_intensity != "normal"
        or settings.low_resource_mode
    ):
        intro = Intro(settings.language == "ar")
        intro.step(2)
    adapter = WindowsSystemAdapter()
    if intro:
        intro.step(3)
    win = MainWindow(adapter)
    if intro and intro.isVisible():
        intro.step(4)

        def finish():
            intro.hide()
            win.show()

        QTimer.singleShot(max(0, 780 - int((time.monotonic() - intro.start) * 1000)), finish)
    else:
        win.show()
    if args.self_test:

        def smoke():
            result = 1
            try:
                win.navigate("settings")
                win._toggle_language()
                win.navigate("dashboard")
                if win.isVisible() and not win.grab().isNull() and win._current_page_id == "dashboard":
                    result = 0
            finally:
                win.close()
                app.exit(result)

        QTimer.singleShot(2200, smoke)
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
