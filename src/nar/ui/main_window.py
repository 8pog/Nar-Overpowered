"""Unified Main Window shell for NAR OVERPOWERED V2.0 (1440x900, RTL/LTR, Dark/Light/System)."""

from __future__ import annotations

from collections.abc import Callable

from PySide6.QtCore import QEvent, QSize, Qt, QTimer, QUrl
from PySide6.QtGui import QDesktopServices, QIcon, QKeySequence, QPixmap, QShortcut
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from nar.ui.studio import Studio
from nar import __app_name__, __version__, __website__
from nar.core.compatibility import detect_windows_environment
from nar.core.configuration import ConfigManager
from nar.core.models import AppSettings, OperationResult
from nar.core.paths import get_asset_path
from nar.core.sound import SoundManager
from nar.core.system_adapter import SystemAdapter
from nar.localization.i18n import Translator
from nar.modules.ai_manager import AIManager, get_ai_controls
from nar.modules.cleaner import SystemCleaner
from nar.modules.debloater import BloatwareManager
from nar.modules.explorer import ExplorerManager, get_explorer_tweaks
from nar.modules.gaming import GamingModeManager
from nar.modules.performance import PerformanceManager, get_performance_tweaks
from nar.modules.privacy import PrivacySecurityManager, get_privacy_tweaks
from nar.modules.services import ServicesProcessManager
from nar.modules.startup import StartupManager
from nar.modules.tweak_engine import TweakEngine
from nar.monitoring.telemetry import SystemMonitor
from nar.recovery.engine import BackupRecoveryEngine
from nar.ui.animations import FAST_MS, animate_fade_in
from nar.ui.components.widgets import StatusBadge
from nar.ui.dialogs.command_palette import CommandPaletteDialog
from nar.ui.icons import get_lucide_icon
from nar.ui.pages.dashboard_page import DashboardPage
from nar.ui.pages.tweak_list_page import TweakListPage
from nar.ui.themes.stylesheet import build_qss, load_bundled_fonts
from nar.ui.themes.tokens import ThemePalette, resolve_palette

NAV_ITEMS: list[tuple[str, str]] = [
    ("dashboard", "dashboard"),
    ("performance", "performance"),
    ("profiles", "profiles"),
    ("gaming", "gaming"),
    ("debloater", "debloater"),
    ("ai_manager", "ai_manager"),
    ("explorer", "explorer"),
    ("cleaner", "cleaner"),
    ("startup", "startup"),
    ("services", "services"),
    ("privacy", "privacy"),
    ("recovery", "recovery"),
    ("settings", "settings"),
    ("about", "about"),
]


class MainWindow(QMainWindow):
    def __init__(self, adapter: SystemAdapter, config_mgr: ConfigManager | None = None) -> None:
        super().__init__()
        load_bundled_fonts()

        self.adapter = adapter
        self.config_mgr = config_mgr or ConfigManager()
        self.settings: AppSettings = self.config_mgr.load()
        self.i18n = Translator(self.settings.language)
        self.env = detect_windows_environment()
        self.sound = SoundManager()
        self.sound.configure(self.settings.sounds_enabled, self.settings.sound_volume)

        self.recovery = BackupRecoveryEngine(self.adapter)
        self.tweak_engine = TweakEngine(self.adapter, self.recovery, self.env)
        self.monitor = SystemMonitor(self.adapter)

        self.perf_mgr = PerformanceManager(self.adapter, self.recovery, self.tweak_engine)
        self.ai_mgr = AIManager(self.tweak_engine)
        self.explorer_mgr = ExplorerManager(self.adapter, self.tweak_engine)
        self.bloat_mgr = BloatwareManager(self.adapter)
        self.gaming_mgr = GamingModeManager(self.adapter, self.recovery)
        self.cleaner = SystemCleaner(self.adapter)
        self.startup_mgr = StartupManager(self.adapter)
        self.services_mgr = ServicesProcessManager(self.adapter, self.recovery)
        self.privacy_mgr = PrivacySecurityManager(self.adapter)

        self._notifications: list[str] = []
        self._page_factories: dict[str, Callable[[], QWidget]] = {}
        self._pages: dict[str, QWidget] = {}
        self._nav_buttons: dict[str, QPushButton] = {}
        self._current_page_id = "dashboard"
        self._sidebar_collapsed = self.settings.sidebar_collapsed

        self.setWindowTitle(f"{__app_name__} v{__version__}")
        self.resize(1440, 900)
        self.setMinimumSize(960, 620)
        ico = get_asset_path("logos", "nar.ico")
        if ico.exists():
            self.setWindowIcon(QIcon(str(ico)))

        self._build_ui()
        self.studio = Studio(self)
        self._register_lazy_pages()
        self._apply_theme_and_language()
        self.navigate("dashboard")

        # Ctrl+K Global Search / Command Palette
        self._shortcut_search = QShortcut(QKeySequence("Ctrl+K"), self)
        self._shortcut_search.activated.connect(self.open_command_palette)

        # Telemetry timer
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick_telemetry)
        self._update_monitoring_timer()
        QTimer.singleShot(100, self._tick_telemetry)
        QTimer.singleShot(350, self._check_interrupted_transactions)

    def _build_ui(self) -> None:
        root = QWidget()
        root.setObjectName("RootWindow")
        self.setCentralWidget(root)
        root_layout = QVBoxLayout(root)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        # Top Title Bar
        title_bar = QWidget()
        title_bar.setObjectName("TitleBar")
        title_bar.setFixedHeight(60)
        tb = QHBoxLayout(title_bar)
        tb.setContentsMargins(16, 8, 16, 8)
        tb.setSpacing(10)

        self.btn_collapse = QPushButton("☰")
        self.btn_collapse.setFixedWidth(40)
        self.btn_collapse.clicked.connect(self._toggle_sidebar)
        tb.addWidget(self.btn_collapse)

        logo_lbl = QLabel()
        logo_p = get_asset_path("logos", "nar-logo.png")
        if logo_p.exists():
            logo_lbl.setPixmap(
                QPixmap(str(logo_p)).scaledToHeight(28, Qt.TransformationMode.SmoothTransformation)
            )
        tb.addWidget(logo_lbl)

        brand_lbl = QLabel(f"{__app_name__}")
        brand_lbl.setObjectName("SectionTitle")
        brand_lbl.setObjectName("BrandTagline")
        tb.addWidget(brand_lbl)

        tb.addWidget(StatusBadge(f"v{__version__}", "#FF6500"))

        self.btn_search = QPushButton("Search (Ctrl+K)")
        self.btn_search.setMinimumWidth(95)
        self.btn_search.clicked.connect(self.open_command_palette)
        tb.addWidget(self.btn_search, 1)

        self.admin_badge = StatusBadge(
            "Admin" if self.adapter.is_admin() else "Standard User",
            "#22C55E" if self.adapter.is_admin() else "#60A5FA",
        )
        tb.addWidget(self.admin_badge)

        self.health_badge = StatusBadge("Healthy", "#22C55E")
        self.health_badge.hide()

        self.pending_badge = StatusBadge("0 Pending", "#B6B6B6")
        self.pending_badge.hide()

        self.btn_lang = QPushButton("AR / EN")
        self.btn_lang.clicked.connect(self._toggle_language)
        tb.addWidget(self.btn_lang)

        self.btn_theme = QPushButton("Theme")
        self.btn_theme.clicked.connect(self._cycle_theme)
        tb.addWidget(self.btn_theme)

        self.btn_notif = QPushButton("Alerts (0)")
        self.btn_notif.clicked.connect(self._show_notifications)
        tb.addWidget(self.btn_notif)

        btn_web = QPushButton("nar.best")
        btn_web.clicked.connect(lambda: QDesktopServices.openUrl(QUrl(__website__)))
        btn_web.setToolTip("nar.best")
        btn_web.setMinimumWidth(0)

        root_layout.addWidget(title_bar)

        # Body: Sidebar + Content Stack
        body = QHBoxLayout()
        body.setContentsMargins(0, 0, 0, 0)
        body.setSpacing(0)

        self.sidebar = QWidget()
        self.sidebar.setObjectName("Sidebar")
        self.sidebar.setFixedWidth(72 if self._sidebar_collapsed else 236)
        sb_layout = QVBoxLayout(self.sidebar)
        sb_layout.setContentsMargins(10, 12, 10, 12)
        sb_layout.setSpacing(4)

        nav_scroll = QScrollArea()
        nav_scroll.setWidgetResizable(True)
        nav_inner = QWidget()
        self.nav_layout = QVBoxLayout(nav_inner)
        self.nav_layout.setContentsMargins(0, 0, 0, 0)
        self.nav_layout.setSpacing(4)

        for pid, icon_name in NAV_ITEMS:
            btn = QPushButton(self.i18n.t(f"nav.{pid}"))
            btn.setObjectName("NavButton")
            btn.setIconSize(QSize(18, 18))
            btn.clicked.connect(lambda _=False, target=pid: self.navigate(target))
            self._nav_buttons[pid] = btn
            self.nav_layout.addWidget(btn)
        self.nav_layout.addStretch(1)
        nav_scroll.setWidget(nav_inner)
        sb_layout.addWidget(nav_scroll, 1)

        sb_layout.addWidget(btn_web)
        self.site_button = btn_web
        body.addWidget(self.sidebar)

        self.stack = QStackedWidget()
        body.addWidget(self.stack, 1)
        root_layout.addLayout(body, 1)

    def _register_lazy_pages(self) -> None:
        from nar.ui.pages.cleaner_page import CleanerPage
        from nar.ui.pages.debloater_page import DebloaterPage
        from nar.ui.pages.gaming_page import GamingPage
        from nar.ui.pages.profiles_page import ProfilesPage
        from nar.ui.pages.recovery_page import RecoveryPage
        from nar.ui.pages.settings_about_page import AboutPage, SettingsPage
        from nar.ui.pages.startup_services_page import ServicesPage, StartupPage

        self._page_factories = {
            "dashboard": lambda: DashboardPage(self.cleaner, self.recovery, self.navigate),
            "performance": lambda: TweakListPage(
                self.i18n.t("performance.title"),
                self.i18n.t("performance.subtitle"),
                get_performance_tweaks(),
                self.tweak_engine,
                self._handle_op_result,
                perf_manager=self.perf_mgr,
            ),
            "profiles": lambda: ProfilesPage(self.perf_mgr, self._handle_op_result),
            "gaming": lambda: GamingPage(
                self.gaming_mgr, self.settings, self._handle_op_result, self._on_gaming_state
            ),
            "debloater": lambda: DebloaterPage(self.bloat_mgr, self._handle_op_result),
            "ai_manager": lambda: TweakListPage(
                self.i18n.t("ai_manager.title"),
                self.i18n.t("ai_manager.subtitle"),
                get_ai_controls(),
                self.tweak_engine,
                self._handle_op_result,
                notice_banner=self.i18n.t("ai_manager.accessibility_notice"),
            ),
            "explorer": lambda: TweakListPage(
                self.i18n.t("explorer.title"),
                self.i18n.t("explorer.subtitle"),
                get_explorer_tweaks(),
                self.tweak_engine,
                self._handle_op_result,
                explorer_manager=self.explorer_mgr,
            ),
            "cleaner": lambda: CleanerPage(self.cleaner, self._handle_op_result),
            "startup": lambda: StartupPage(self.startup_mgr, self._handle_op_result),
            "services": lambda: ServicesPage(self.services_mgr, self._handle_op_result),
            "privacy": lambda: TweakListPage(
                self.i18n.t("privacy.title"),
                self.i18n.t("privacy.subtitle"),
                get_privacy_tweaks(),
                self.tweak_engine,
                self._handle_op_result,
                privacy_manager=self.privacy_mgr,
            ),
            "recovery": lambda: RecoveryPage(self.recovery, self._handle_op_result),
            "settings": lambda: SettingsPage(self.settings, self._on_settings_saved),
            "about": lambda: AboutPage(),
        }

    def navigate(self, page_id: str) -> None:
        if page_id not in self._page_factories:
            return
        if page_id not in self._pages:
            widget = self._page_factories[page_id]()
            self._pages[page_id] = widget
            self.stack.addWidget(widget)

        target = self._pages[page_id]
        self.stack.setCurrentWidget(target)
        self._current_page_id = page_id
        pal = resolve_palette(self.settings.theme)
        for key, icon in NAV_ITEMS:
            self._nav_buttons[key].setIcon(
                get_lucide_icon(icon, pal.nar_fire if key == page_id else pal.text_muted, 18)
            )

        for pid, btn in self._nav_buttons.items():
            btn.setProperty("active", pid == page_id)
            btn.style().unpolish(btn)
            btn.style().polish(btn)

        self.studio.localize(target)
        self.btn_search.setText(self.i18n.t("nav." + page_id) + "   /   Ctrl+K")
        if (
            not self.settings.reduce_motion
            and not self.settings.low_resource_mode
            and self.settings.motion_intensity != "off"
            and not self.isMinimized()
        ):
            animate_fade_in(
                target,
                int(
                    (130 if self.settings.motion_intensity == "reduced" else 290)
                    / self.settings.animation_speed
                ),
            )
        if self.isVisible():
            self.sound.play("click")
        if page_id == "dashboard" and self.isVisible():
            self.studio.request()

    def _apply_theme_and_language(self) -> None:
        pal: ThemePalette = resolve_palette(self.settings.theme)
        self.i18n.set_language(self.settings.language)
        self.setLayoutDirection(
            Qt.LayoutDirection.RightToLeft if self.i18n.is_rtl else Qt.LayoutDirection.LeftToRight
        )
        self.setStyleSheet(build_qss(pal, self.settings.language, self.settings.ui_scale))

        for pid, icon_name in NAV_ITEMS:
            btn = self._nav_buttons[pid]
            btn.setIcon(
                get_lucide_icon(
                    icon_name, pal.nar_fire if pid == self._current_page_id else pal.text_muted, 18
                )
            )
            btn.setText("" if self._sidebar_collapsed else self.i18n.t(f"nav.{pid}").replace("&", "&&"))

        self.btn_search.setText(self.i18n.t("topbar.search_placeholder"))
        self.admin_badge.set_badge(
            self.i18n.t("topbar.admin_on" if self.adapter.is_admin() else "topbar.admin_off"),
            pal.success if self.adapter.is_admin() else pal.info,
        )

        self.site_button.setText("↗" if self._sidebar_collapsed else "nar.best")
        self.studio.sync()

    def _toggle_sidebar(self) -> None:
        old_width = self.sidebar.width()
        self._sidebar_collapsed = not self._sidebar_collapsed
        self.settings.sidebar_collapsed = self._sidebar_collapsed
        self.config_mgr.save(self.settings)
        self._apply_theme_and_language()
        self.studio.slide("side", old_width, self.sidebar.width(), 220, self.sidebar.setFixedWidth)

    def _toggle_language(self) -> None:
        self.settings.language = "ar" if self.settings.language == "en" else "en"
        self.config_mgr.save(self.settings)
        self._apply_theme_and_language()
        self.studio.request()
        self.sound.play("click")

    def _cycle_theme(self) -> None:
        order = ["dark", "light", "system"]
        idx = (order.index(self.settings.theme) + 1) % len(order) if self.settings.theme in order else 0
        self.settings.theme = order[idx]
        self.config_mgr.save(self.settings)
        self._apply_theme_and_language()
        self.sound.play("click")

    def _on_settings_saved(self, new_settings: AppSettings) -> None:
        self.settings = new_settings
        self.config_mgr.save(self.settings)
        self.sound.configure(
            self.settings.sounds_enabled,
            self.settings.sound_volume,
            self.gaming_mgr.active_session is not None,
        )
        self._apply_theme_and_language()
        self._update_monitoring_timer()
        self._handle_op_result(OperationResult(True, "settings", "Settings saved.", verified=True))

    def _on_gaming_state(self, active: bool) -> None:
        if self.settings.gaming_mute_sounds:
            self.sound.configure(
                self.settings.sounds_enabled, self.settings.sound_volume, muted_by_gaming=active
            )

    def _handle_op_result(self, res: OperationResult) -> None:
        prefix = "OK" if res.success else "Notice"
        msg = f"[{prefix}] {res.operation_id}: {res.message}"
        self._notifications.insert(0, msg)
        self._notifications = self._notifications[:30]
        self.btn_notif.setText(self.studio.label("Alerts", "التنبيهات") + f" ({len(self._notifications)})")
        self.studio.notify(self.studio.label(res.message, self.studio.words.get(res.message, res.message)))
        self.sound.play("success" if res.success else "warning")
        snaps = len([t for t in self.recovery.list_transactions() if t.status == "committed"])
        self.pending_badge.set_badge(f"{snaps} Snapshots", "#FF6500" if snaps else "#B6B6B6")
        if not res.success:
            QMessageBox.information(self, "NAR OVERPOWERED", res.message)

    def _show_notifications(self) -> None:
        text = (
            "\n".join(self._notifications[:15])
            if self._notifications
            else self.studio.label("No notifications yet.", "لا توجد تنبيهات بعد")
        )
        QMessageBox.information(self, self.studio.label("Notification Center", "التنبيهات"), text)

    def open_command_palette(self) -> None:
        entries: list[tuple[str, str, Callable[[], None]]] = []
        for pid, _ in NAV_ITEMS:
            entries.append((self.i18n.t(f"nav.{pid}"), "Page", lambda target=pid: self.navigate(target)))
        for tw in get_performance_tweaks():
            entries.append((tw.title_key, "Performance", lambda: self.navigate("performance")))
        for tw in get_ai_controls():
            entries.append((tw.title_key, "AI Manager", lambda: self.navigate("ai_manager")))
        for tw in get_explorer_tweaks():
            entries.append((tw.title_key, "Explorer", lambda: self.navigate("explorer")))
        if self.i18n.is_rtl:
            entries = [
                (self.studio.words.get(label, label), self.studio.words.get(group, group), fn)
                for label, group, fn in entries
            ]
        dlg = CommandPaletteDialog(entries, self)
        self.studio.localize(dlg)
        dlg.exec()

    def _update_monitoring_timer(self) -> None:
        if not self.settings.background_monitoring:
            self._timer.stop()
            return
        if self.settings.pause_when_minimized and self.isMinimized():
            self._timer.stop()
            return
        interval = 5000 if self.settings.low_resource_mode else self.settings.monitor_interval_ms
        self._timer.start(interval)

    def _tick_telemetry(self) -> None:
        self.studio.request()

    def _check_interrupted_transactions(self) -> None:
        interrupted = self.recovery.list_interrupted()
        if interrupted:
            reply = QMessageBox.warning(
                self,
                "Interrupted Operation Detected",
                f"NAR OVERPOWERED detected {len(interrupted)} interrupted operation(s) from a previous session. "
                "Would you like to open Backup & Recovery to restore?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            )
            if reply == QMessageBox.StandardButton.Yes:
                self.navigate("recovery")

    def changeEvent(self, event) -> None:
        if event.type() == QEvent.Type.WindowStateChange:
            self._update_monitoring_timer()
        super().changeEvent(event)

    def closeEvent(self, event) -> None:
        if self.gaming_mgr.active_session is not None and self.settings.gaming_auto_restore:
            result = self.gaming_mgr.end_session_and_restore()
            if not result.success:
                self._handle_op_result(result)
                event.ignore()
                return
        self._timer.stop()
        self.studio.stop()
        super().closeEvent(event)
