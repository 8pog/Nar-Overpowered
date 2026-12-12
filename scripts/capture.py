"""Render the actual Qt pages using a clean local profile, without applying Windows tweaks."""

import time, sys, os, json
from pathlib import Path

start = time.perf_counter()
import psutil
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QPushButton, QLabel, QCheckBox, QLineEdit, QComboBox
from PySide6.QtTest import QTest
from nar.core.system_adapter import WindowsSystemAdapter
from nar.ui.main_window import MainWindow, NAV_ITEMS
from nar.ui.studio import Intro
from nar.ui.themes.stylesheet import load_bundled_fonts
from nar.core.configuration import ConfigManager
from nar.core.paths import get_asset_path
from PIL import Image, ImageDraw, ImageFont, ImageOps
import tempfile

tmp = tempfile.TemporaryDirectory()
os.environ["APPDATA"] = tmp.name
os.environ["XDG_CONFIG_HOME"] = tmp.name
out = Path("assets/screenshots")
out.mkdir(exist_ok=True, parents=True)
bench = Path("assets/benchmarks")
bench.mkdir(exist_ok=True)
app = QApplication([])


def banner(w, h, name, sub):
    im = ImageOps.fit(
        Image.open(get_asset_path("branding", "eclipse.webp")).convert("RGB"), (w, h), centering=(0.5, 0.32)
    )
    mask = Image.new("L", (w, 1))
    mask.putdata([int(249 * max(0, 1 - (x / w) ** 2 * 2.1)) for x in range(w)])
    im = Image.composite(Image.new("RGB", (w, h), "#080808"), im, mask.resize((w, h)))
    draw = ImageDraw.Draw(im)
    a = ImageFont.truetype(str(get_asset_path("fonts", "anton.ttf")), int(min(w * 0.081, h * 0.44)))
    b = ImageFont.truetype(str(get_asset_path("fonts", "space-grotesk.ttf")), int(min(h * 0.105, w * 0.025)))
    y = h * 0.43
    x = w * 0.042
    draw.text((x, y), "NAR ", font=a, anchor="lm", fill="#f5f5f5")
    draw.text((x + draw.textlength("NAR ", a), y), "OVERPOWERED", font=a, anchor="lm", fill="#ff6500")
    draw.text((x, h * 0.8), sub, font=b, anchor="lm", fill="#F5F5F5")
    im.save(name, quality=93)


for folder in ["banners", "previews"]:
    Path("assets/" + folder).mkdir(exist_ok=True)
banner(1920, 270, "assets/branding/panel.jpg", "ABU NAR    /    WINDOWS    +    CS2")
banner(1280, 640, "assets/previews/social.jpg", "ABU NAR    /    NAR.BEST")
banner(1600, 430, "assets/banners/hero.jpg", "WINDOWS     /     2.1.0   PREVIEW")
banner(1280, 640, "assets/banners/release.jpg", "2.1.0     /     PUBLIC PREVIEW")
banner(1280, 640, "assets/banners/modes.jpg", "GAMING    /    RESTORE SESSION")
start = time.perf_counter()
load_bundled_fonts()
intro = Intro(False)
intro.step(2)
w = MainWindow(WindowsSystemAdapter())
intro.step(4)
init = time.perf_counter() - start
intro.grab().save(str(out / "intro.png"))
intro.close()
w.resize(1536, 830)
w.show()
QTest.qWait(1800)
print("platform", app.platformName(), w.size(), flush=True)
proc = psutil.Process()
proc.cpu_percent(None)
QTest.qWait(3200)
stats = dict(
    init_ms=round(init * 1000),
    cpu_3s=proc.cpu_percent(None),
    rss_mib=round(proc.memory_info().rss / 1048576, 2),
    nav_ms={},
    platform=app.platformName(),
)
w.studio.request()
QTest.qWait(900)
words = set()
for lang in ["en", "ar"]:
    if lang == "ar":
        w._toggle_language()
    for pid, _ in NAV_ITEMS:
        t = time.perf_counter()
        w.navigate(pid)
        app.processEvents()
        stats["nav_ms"][pid + "-" + lang] = round(1000 * (time.perf_counter() - t))
        QTest.qWait(370)
        page = w._pages[pid]
        if lang == "en":
            for typ in [QLabel, QPushButton, QCheckBox, QComboBox, QLineEdit]:
                for item in page.findChildren(typ):
                    if typ == QComboBox:
                        words.update(item.itemText(i) for i in range(item.count()))
                    elif typ == QLineEdit:
                        words.add(item.placeholderText())
                    else:
                        words.add(item.text())
        print(lang, pid, page.horizontalScrollBar().maximum(), flush=True)
        if pid in ("services", "startup", "debloater"):
            from PySide6.QtWidgets import QTableWidget

            for table in page.findChildren(QTableWidget):
                table.clearContents()
                table.setRowCount(0)
        w.grab().save(str(out / (pid + "-" + lang + ".jpg")), "JPG", 91)
    if lang == "en":
        pass
w.navigate("dashboard")
w._cycle_theme()
QTest.qWait(450)
w.grab().save(str(out / "light-ar.jpg"), "JPG", 92)
stats["peak_mib"] = round(getattr(proc.memory_info(), "peak_wset", proc.memory_info().rss) / 1048576, 2)
(bench / "session.json").write_text(json.dumps(stats, indent=2))
w.close()
