"""Capture a read-only walkthrough of the running Qt window on Windows."""

import os, tempfile, time
from pathlib import Path
from PIL import Image
from PySide6.QtWidgets import QApplication
from PySide6.QtTest import QTest
from nar.core.system_adapter import WindowsSystemAdapter
from nar.ui.main_window import MainWindow
from nar.ui.themes.stylesheet import load_bundled_fonts

tmp = tempfile.TemporaryDirectory()
os.environ["APPDATA"] = tmp.name
app = QApplication([])
load_bundled_fonts()
w = MainWindow(WindowsSystemAdapter())
w.resize(1536, 864)
w.show()
QTest.qWait(1500)
out = Path("build/frames")
out.mkdir(parents=True, exist_ok=True)
for n, page in enumerate(
    [
        "dashboard",
        "performance",
        "gaming",
        "profiles",
        "gaming",
        "settings",
        "ar",
        "dashboard",
        "recovery",
        "settings",
        "light",
        "dashboard",
    ]
):
    start = time.perf_counter()
    if page == "ar":
        w._toggle_language()
    elif page == "light":
        w._cycle_theme()
    else:
        w.navigate(page)
    frames = []
    for i in range(48):
        QTest.qWait(max(1, int(1000 * (start + i / 24 - time.perf_counter()))))
        f = out / f"{n * 48 + i:04}.jpg"
        w.grab().save(str(f), "JPG", 90)
        if n in (1, 2, 6) and i % 3 == 0:
            frames.append(Image.open(f).resize((600, 338)))
    if frames:
        name = {1: "navigation", 2: "gaming", 6: "arabic"}[n]
        frames[0].save(
            f"assets/previews/{name}.gif", save_all=True, append_images=frames[1:], loop=0, duration=125
        )
w.close()
