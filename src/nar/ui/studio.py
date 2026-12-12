"""Interactive desktop shell. All system changes remain in the original managers."""

import json
import time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from PySide6.QtWidgets import (
    QWidget,
    QApplication,
    QMenu,
    QSystemTrayIcon,
    QLabel,
    QPushButton,
    QCheckBox,
    QComboBox,
    QLineEdit,
    QTableWidget,
    QHBoxLayout,
    QMessageBox,
)
from PySide6.QtCore import (
    Qt,
    QVariantAnimation,
    QTimer,
    QEvent,
    QObject,
    Slot,
    Signal,
    QSignalBlocker,
    QRectF,
)
from PySide6.QtGui import QPainter, QPixmap, QColor, QFont, QLinearGradient, QPen, QShortcut, QKeySequence
from nar import __version__
from nar.core.paths import get_asset_path
from nar.ui.animations import nar_easing


class Intro(QWidget):
    def __init__(self, ar):
        super().__init__(None, Qt.WindowType.SplashScreen | Qt.WindowType.FramelessWindowHint)
        self.resize(720, 396)
        self.ar = ar
        self.start = time.monotonic()
        self.logo = QPixmap(str(get_asset_path("logos", "nar-logo-transparent-256.png")))
        self.bg = QPixmap(str(get_asset_path("branding", "eclipse.webp")))
        self.stage = 0
        self.step(1)
        self.show()

    def step(self, n):
        self.stage = n
        self.repaint()
        QApplication.processEvents()

    def mousePressEvent(self, e):
        self.hide()

    def keyPressEvent(self, e):
        self.hide()

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        p.drawPixmap(self.rect(), self.bg)
        p.fillRect(self.rect(), QColor(8, 8, 8, 186))
        p.drawPixmap(305, 36, 110, 110, self.logo)
        p.setPen(QColor("#f5f5f5"))
        p.setFont(QFont("Anton", 36))
        p.drawText(0, 144, 720, 88, Qt.AlignmentFlag.AlignCenter, "NAR OVERPOWERED")
        p.setFont(QFont("Alexandria" if self.ar else "Space Grotesk", 11))
        p.drawText(0, 230, 720, 38, Qt.AlignmentFlag.AlignCenter, "v" + __version__)
        p.fillRect(160, 290, 400, 3, QColor("#323232"))
        p.fillRect(160, 290, 100 * self.stage, 3, QColor("#ff6500"))
        p.drawText(
            0, 306, 720, 50, Qt.AlignmentFlag.AlignCenter, ("اضغط للتخطي" if self.ar else "Click to skip")
        )


class Studio(QObject):
    sampled = Signal(object)

    def __init__(self, w):
        super().__init__(w)
        self.w = w
        self.words = json.loads(
            (Path(__file__).parents[1] / "localization/phrases.json").read_text(encoding="utf-8")
        )
        self.pool = ThreadPoolExecutor(max_workers=1, thread_name_prefix="nar-sensors")
        self.busy = False
        self.stopped = False
        self.sampled.connect(self.receive)
        self.tray = QSystemTrayIcon(w.windowIcon(), w)
        self.tray.activated.connect(
            lambda reason: self.open() if reason == QSystemTrayIcon.ActivationReason.Trigger else None
        )
        self.keys = []
        for seq, fn in [
            ("Alt+Home", lambda: w.navigate("dashboard")),
            ("Alt+Left", lambda: self.advance(-1)),
            ("Alt+Right", lambda: self.advance(1)),
            ("Ctrl+B", w._toggle_sidebar),
        ]:
            sh = QShortcut(QKeySequence(seq), w)
            sh.activated.connect(fn)
            self.keys.append(sh)
        self.jobs = {}
        self.toast = QLabel(w)
        self.toast.setStyleSheet(
            "background:#151515;color:#f5f5f5;padding:10px 18px;border:1px solid #ff6500;border-radius:12px"
        )
        self.toast.hide()
        self.dismiss = QTimer(self, singleShot=True)
        self.dismiss.timeout.connect(self.toast.hide)
        for key, b in w._nav_buttons.items():
            b.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
            b.customContextMenuRequested.connect(
                lambda pos, key=key, b=b: self.popup(key, b.mapToGlobal(pos))
            )
        w.btn_collapse.setToolTip("Ctrl+B")

    def label(self, en, ar):
        return ar if self.w.i18n.is_rtl else en

    def advance(self, d):
        ids = list(self.w._nav_buttons)
        self.w.navigate(ids[(ids.index(self.w._current_page_id) + d) % len(ids)])

    def slide(self, name, start, end, duration, fn):
        s = self.w.settings
        if name in self.jobs:
            old = self.jobs.pop(name)
            old.stop()
            old.deleteLater()
        if s.reduce_motion or s.low_resource_mode or s.motion_intensity != "normal" or self.w.isMinimized():
            fn(end)
            return
        a = QVariantAnimation(self)
        self.jobs[name] = a
        a.setDuration(int(duration / s.animation_speed))
        a.setEasingCurve(nar_easing())
        a.setStartValue(start)
        a.setEndValue(end)
        a.valueChanged.connect(fn)
        a.start()

    def popup(self, key, point):
        m = QMenu(self.w)
        m.addAction(self.w.i18n.t("nav." + key), lambda: self.w.navigate(key))
        m.addAction(self.label("Search", "بحث"), self.w.open_command_palette)
        m.addAction(self.label("Toggle sidebar", "تبديل الشريط الجانبي"), self.w._toggle_sidebar)
        m.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        m.popup(point)

    def notify(self, text):
        self.toast.setText(text[:90])
        self.toast.adjustSize()
        self.toast.move(
            max(8, (self.w.width() - self.toast.width()) // 2), self.w.height() - self.toast.height() - 28
        )
        self.toast.show()
        self.toast.raise_()
        self.dismiss.start(2900)

    def open(self, key=None):
        self.w.showNormal()
        self.w.raise_()
        self.w.activateWindow()
        if key:
            self.w.navigate(key)

    def scan(self):
        self.open("dashboard")
        d = self.w._pages["dashboard"]
        if d._last_telemetry is not None:
            d.run_scan()
        else:
            self.request(True)

    def menu(self):
        w = self.w
        if not w.settings.tray_enabled or not QSystemTrayIcon.isSystemTrayAvailable():
            self.tray.hide()
            return
        old = self.tray.contextMenu()
        m = QMenu(w)
        m.addAction(self.label("Open NAR OVERPOWERED", "فتح NAR OVERPOWERED"), lambda: self.open())
        for key in ["dashboard", "gaming", "recovery", "settings"]:
            m.addAction(w.i18n.t("nav." + key), lambda checked=False, key=key: self.open(key))
        m.addAction(self.label("Quick scan", "فحص سريع"), self.scan)
        m.addSeparator()
        m.addAction(self.label("Exit", "خروج"), w.close)
        self.tray.setContextMenu(m)
        self.tray.show()
        if old:
            old.deleteLater()

    def localize(self, page):
        ar = self.w.i18n.is_rtl

        def translate(t):
            if not ar:
                return t
            if t.startswith("Current: "):
                return t.replace("Current: ", "الحالي  ").replace("Proposed: ", "المقترح  ")
            return self.words.get(t, t)

        for obj in (
            page.findChildren((QLabel)) + page.findChildren(QPushButton) + page.findChildren(QCheckBox)
        ):
            t = obj.text()
            if not t:
                continue
            if not hasattr(obj, "_english") or t != getattr(obj, "_shown", None):
                obj._english = t
            obj._shown = translate(obj._english)
            if obj._shown != t:
                obj.setText(obj._shown)
            if isinstance(obj, (QPushButton, QCheckBox)):
                obj.setAccessibleName(obj.text().replace("&", ""))
                obj.setToolTip(obj.text().replace("&", ""))
        for inp in page.findChildren(QLineEdit):
            if not hasattr(inp, "_ph"):
                inp._ph = inp.placeholderText()
            inp.setPlaceholderText(translate(inp._ph))
        for box in page.findChildren(QComboBox):
            with QSignalBlocker(box):
                for i in range(box.count()):
                    if box.itemData(i, 310) is None:
                        box.setItemData(i, box.itemText(i), 310)
                    box.setItemText(i, translate(box.itemData(i, 310)))
        for table in page.findChildren(QTableWidget):
            for c in range(table.columnCount()):
                item = table.horizontalHeaderItem(c)
                if item:
                    if item.data(310) is None:
                        item.setData(310, item.text())
                    item.setText(translate(item.data(310)))

    def sync(self):
        w = self.w
        s = w.settings
        w.btn_theme.setText(self.label("Theme", "المظهر"))
        w.btn_notif.setText(self.label("Alerts", "التنبيهات") + f" ({len(w._notifications)})")
        w.btn_lang.setText(self.label("العربية", "English"))
        w.btn_search.setMinimumWidth(95)
        for key, b in w._nav_buttons.items():
            b.setToolTip(w.i18n.t("nav." + key))
            b.setAccessibleName(b.toolTip())
        for page in w._pages.values():
            self.localize(page)
        if "settings" in w._pages:
            p = w._pages["settings"]
            for box, v in [(p.lang_combo, s.language), (p.theme_combo, s.theme)]:
                with QSignalBlocker(box):
                    box.setCurrentIndex(box.findData(v))
        w.sidebar.setFixedWidth(76 if w._sidebar_collapsed else s.sidebar_width)
        w.btn_search.setText(w.i18n.t("nav." + w._current_page_id) + "   /   Ctrl+K")
        w.setStyleSheet(
            w.styleSheet()
            + """
        QScrollArea,QScrollArea>QWidget>QWidget{background:transparent;border:none}
        QToolTip,QMenu{background:#151515;color:#f5f5f5;border:1px solid #484848;padding:7px}
        QMenu::item{padding:8px 19px} QMenu::item:selected{background:#ff6500;color:#080808}
        QPushButton:focus,QLineEdit:focus,QComboBox:focus{border:1px solid #ff6500}
        QPushButton:pressed{background:#ff7a18;color:black}
        QPushButton#NavButton{padding:%dpx 9px;text-align:%s}
        QPushButton#NavButton[active="true"]{border-%s:3px solid #ff6500}
        QPushButton#NavButton:hover{border:1px solid #ff6500}
        QCheckBox::indicator{width:17px;height:17px;border:1px solid #999;border-radius:6px}
        QCheckBox::indicator:checked{background:#ff6500;border:1px solid #ff7a18}
        """
            % (
                5 if s.compact else 9,
                "center" if w._sidebar_collapsed else ("right" if w.i18n.is_rtl else "left"),
                "right" if w.i18n.is_rtl else "left",
            )
        )
        self.menu()

    def request(self, scan=False):
        w = self.w
        if (
            self.stopped
            or self.busy
            or (
                not scan
                and (
                    not w.settings.background_monitoring
                    or w.isMinimized()
                    or w._current_page_id != "dashboard"
                )
            )
        ):
            return
        self.busy = True

        def read():
            try:
                result = w.monitor.sample()
            except Exception:
                result = None
            if not self.stopped:
                self.sampled.emit((result, scan))

        self.pool.submit(read)

    @Slot(object)
    def receive(self, pair):
        self.busy = False
        if self.stopped:
            return
        t, scan = pair
        if not t:
            self.notify(self.label("Sensors unavailable", "تعذرت قراءة المستشعرات"))
            return
        w = self.w
        d = w._pages["dashboard"]
        d.update_telemetry(t)
        d.btn_quick_scan.setEnabled(True)
        if scan:
            d.run_scan()
        if w.i18n.is_rtl:
            d.ram_sub.setText(f"{t.ram_used_gb:.1f} / {t.ram_total_gb:.1f} GB")
            d.disk_sub.setText(f"{t.storage_used_gb:.0f} / {t.storage_total_gb:.0f} GB")
            d.os_detail.setText(
                f"{t.env.edition} · {t.env.build_number} · {t.env.architecture}\nالعمليات {t.process_count}   ·   وقت التشغيل {t.uptime_seconds // 3600} س"
            )
            d.power_detail.setText(
                f"{t.active_power_plan}   ·   نقاط الاستعادة {len(w.recovery.list_transactions())}"
            )
        if t.process_count < 8:
            d.os_detail.setText(
                d.os_detail.text().split("\n")[0]
                + "\n"
                + self.label("Process visibility limited", "رؤية العمليات محدودة")
            )
        self.localize(d)
        warn = t.pending_restart or t.storage_percent >= 90 or t.ram_percent >= 90
        w.health_badge.set_badge(
            w.i18n.t("topbar.health_attention" if warn else "topbar.health_good"),
            "#F59E0B" if warn else "#22C55E",
        )

    def stop(self):
        self.stopped = True
        self.tray.hide()
        self.pool.shutdown(wait=False, cancel_futures=True)
