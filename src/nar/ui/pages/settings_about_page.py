"""Application Settings & About NAR OVERPOWERED pages."""

from __future__ import annotations

from collections.abc import Callable

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices, QPixmap
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSlider,
    QWidget,
)

from nar import (
    __app_name__,
    __developer__,
    __repo_url__,
    __secondary_tagline__,
    __tagline__,
    __version__,
    __website__,
)
from nar.core.models import AppSettings
from nar.core.paths import get_asset_path, get_backups_dir, get_logs_dir
from nar.modules.updater import UpdateCheckResult, check_for_updates
from nar.ui.components.widgets import NarCard
from nar.ui.pages.base_page import BasePage


class SettingsPage(BasePage):
    def __init__(
        self,
        settings: AppSettings,
        on_settings_changed: Callable[[AppSettings], None],
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(
            "Application Settings",
            "Appearance, language, motion, audio, monitoring cadence, safety, and updates.",
            parent,
        )
        self.settings = settings
        self.on_settings_changed = on_settings_changed

        # Appearance
        app_card = NarCard()
        t1 = QLabel("Appearance & Localization")
        t1.setObjectName("SectionTitle")
        app_card.layout_box.addWidget(t1)

        row_theme = QHBoxLayout()
        row_theme.addWidget(QLabel("Theme:"), 1)
        self.theme_combo = QComboBox()
        for val, lbl in [("dark", "Dark (#080808)"), ("light", "Light (#FAF9F7)"), ("system", "System")]:
            self.theme_combo.addItem(lbl, val)
        self.theme_combo.setCurrentIndex(max(0, self.theme_combo.findData(settings.theme)))
        row_theme.addWidget(self.theme_combo)
        app_card.layout_box.addLayout(row_theme)

        row_lang = QHBoxLayout()
        row_lang.addWidget(QLabel("Language:"), 1)
        self.lang_combo = QComboBox()
        self.lang_combo.addItem("English (LTR)", "en")
        self.lang_combo.addItem("العربية (RTL)", "ar")
        self.lang_combo.setCurrentIndex(max(0, self.lang_combo.findData(settings.language)))
        row_lang.addWidget(self.lang_combo)
        app_card.layout_box.addLayout(row_lang)

        self.chk_reduce_motion = QCheckBox("Reduce Motion (Disables page fade transitions)")
        self.chk_reduce_motion.setChecked(settings.reduce_motion)
        app_card.layout_box.addWidget(self.chk_reduce_motion)

        self.chk_skip_intro = QCheckBox("Skip Startup Intro")
        self.chk_skip_intro.setChecked(settings.skip_intro)
        app_card.layout_box.addWidget(self.chk_skip_intro)

        self.chk_sounds = QCheckBox("Enable Subtle Interface Sounds (Disabled by default)")
        self.chk_sounds.setChecked(settings.sounds_enabled)
        app_card.layout_box.addWidget(self.chk_sounds)

        vol_row = QHBoxLayout()
        vol_row.addWidget(QLabel("Sound Volume:"))
        self.vol_slider = QSlider(Qt.Orientation.Horizontal)
        self.vol_slider.setRange(0, 100)
        self.vol_slider.setValue(int(settings.sound_volume * 100))
        vol_row.addWidget(self.vol_slider, 1)
        app_card.layout_box.addLayout(vol_row)
        self.main_layout.addWidget(app_card)

        # Performance & Monitoring
        perf_card = NarCard()
        t2 = QLabel("Performance & Hardware Monitoring")
        t2.setObjectName("SectionTitle")
        perf_card.layout_box.addWidget(t2)

        self.chk_bg_mon = QCheckBox("Enable Live Hardware Monitoring")
        self.chk_bg_mon.setChecked(settings.background_monitoring)
        perf_card.layout_box.addWidget(self.chk_bg_mon)

        self.chk_pause_min = QCheckBox("Pause Monitoring When Minimized")
        self.chk_pause_min.setChecked(settings.pause_when_minimized)
        perf_card.layout_box.addWidget(self.chk_pause_min)

        self.chk_low_res = QCheckBox("Low Resource Mode (5s interval, minimal animations)")
        self.chk_low_res.setChecked(settings.low_resource_mode)
        perf_card.layout_box.addWidget(self.chk_low_res)
        self.main_layout.addWidget(perf_card)

        self.options = {}
        for name, label, values in [
            ("sidebar_width", "Sidebar width", [210, 238, 270]),
            ("ui_scale", "Interface scale", [0.85, 1.0, 1.15, 1.25, 1.5]),
            ("animation_speed", "Animation speed", [0.75, 1.0, 1.5]),
            ("motion_intensity", "Motion", ["normal", "reduced", "off"]),
            ("monitor_interval_ms", "Sensor interval (ms)", [1000, 2000, 3000, 5000, 10000]),
        ]:
            box = QComboBox()
            for value in values:
                box.addItem(str(value), value)
            box.setCurrentIndex(max(0, box.findData(getattr(settings, name))))
            self.options[name] = box
            row = QHBoxLayout()
            row.addWidget(QLabel(label), 1)
            row.addWidget(box)
            perf_card.layout_box.addLayout(row)
        self.tray = QCheckBox("System tray menu")
        self.tray.setChecked(settings.tray_enabled)
        self.dense = QCheckBox("Compact navigation")
        self.dense.setChecked(settings.compact)
        perf_card.layout_box.addWidget(self.tray)
        perf_card.layout_box.addWidget(self.dense)
        # Safety & Data
        safe_card = NarCard()
        t3 = QLabel("Safety, Backups & Privacy")
        t3.setObjectName("SectionTitle")
        safe_card.layout_box.addWidget(t3)

        self.chk_auto_backup = QCheckBox("Automatically Capture Backup Snapshot Before Every Modification")
        self.chk_auto_backup.setChecked(settings.auto_backup)
        safe_card.layout_box.addWidget(self.chk_auto_backup)

        self.chk_updates = QCheckBox("Check GitHub for Updates on Startup (HTTPS)")
        self.chk_updates.setChecked(settings.check_updates_on_start)
        safe_card.layout_box.addWidget(self.chk_updates)

        paths_lbl = QLabel("Backups and logs stay on this device.")
        paths_lbl.setObjectName("MutedText")
        paths_lbl.setWordWrap(True)
        safe_card.layout_box.addWidget(paths_lbl)
        self.main_layout.addWidget(safe_card)

        btn_save = QPushButton("Save & Apply Settings")
        btn_save.setObjectName("PrimaryButton")
        btn_save.clicked.connect(self._save)
        self.main_layout.addWidget(btn_save)
        self.main_layout.addStretch(1)

    def _save(self) -> None:
        self.settings.theme = str(self.theme_combo.currentData())
        self.settings.language = str(self.lang_combo.currentData())
        self.settings.reduce_motion = self.chk_reduce_motion.isChecked()
        self.settings.skip_intro = self.chk_skip_intro.isChecked()
        self.settings.sounds_enabled = self.chk_sounds.isChecked()
        self.settings.sound_volume = self.vol_slider.value() / 100.0
        self.settings.background_monitoring = self.chk_bg_mon.isChecked()
        self.settings.pause_when_minimized = self.chk_pause_min.isChecked()
        self.settings.low_resource_mode = self.chk_low_res.isChecked()
        for key, box in self.options.items():
            setattr(self.settings, key, box.currentData())
        self.settings.compact = self.dense.isChecked()
        self.settings.tray_enabled = self.tray.isChecked()
        self.settings.auto_backup = self.chk_auto_backup.isChecked()
        self.settings.check_updates_on_start = self.chk_updates.isChecked()
        self.on_settings_changed(self.settings)


class AboutPage(BasePage):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(
            f"About {__app_name__}",
            "Part of the ABU NAR Digital Experience — Offline-first Windows Optimization Suite.",
            parent,
        )

        hero = NarCard(elevated=True)
        h_row = QHBoxLayout()
        logo_lbl = QLabel()
        logo_path = get_asset_path("logos", "nar-logo.png")
        if logo_path.exists():
            pm = QPixmap(str(logo_path)).scaledToWidth(150, Qt.TransformationMode.SmoothTransformation)
            logo_lbl.setPixmap(pm)
        h_row.addWidget(logo_lbl)

        info_col = QWidget()
        from PySide6.QtWidgets import QVBoxLayout

        il = QVBoxLayout(info_col)
        tag = QLabel(__tagline__)
        tag.setObjectName("BrandTagline")
        il.addWidget(tag)
        sub = QLabel(f"{__app_name__} v{__version__}  |  Developer: {__developer__}\n{__secondary_tagline__}")
        il.addWidget(sub)
        h_row.addWidget(info_col, 1)
        hero.layout_box.addLayout(h_row)
        self.main_layout.addWidget(hero)

        # Links card (verified from nar-portfolio/src/profile.json)
        links_card = NarCard()
        lt = QLabel("Official Ecosystem & Socials")
        lt.setObjectName("SectionTitle")
        links_card.layout_box.addWidget(lt)

        l_row = QHBoxLayout()
        for label, url in [
            ("Official Website (nar.best)", __website__),
            ("GitHub Repository", __repo_url__),
            ("GitHub (@8pog)", "https://github.com/8pog"),
            ("Instagram (@_8pog)", "https://www.instagram.com/_8pog/"),
            ("X (@_8pog)", "https://x.com/_8pog"),
        ]:
            b = QPushButton(label)
            b.clicked.connect(lambda _=False, u=url: QDesktopServices.openUrl(QUrl(u)))
            l_row.addWidget(b)
        links_card.layout_box.addLayout(l_row)
        self.main_layout.addWidget(links_card)

        # Updates card
        upd_card = NarCard()
        ut = QLabel("Updates & Release Verification")
        ut.setObjectName("SectionTitle")
        upd_card.layout_box.addWidget(ut)

        u_row = QHBoxLayout()
        btn_check = QPushButton("Check for Updates (HTTPS)")
        btn_check.setObjectName("PrimaryButton")
        btn_check.clicked.connect(self._check_updates)
        u_row.addWidget(btn_check)

        self.upd_lbl = QLabel(f"Installed: v{__version__} (Preview)")
        self.upd_lbl.setObjectName("MutedText")
        self.upd_lbl.setWordWrap(True)
        u_row.addWidget(self.upd_lbl, 1)
        upd_card.layout_box.addLayout(u_row)
        self.main_layout.addWidget(upd_card)
        self.main_layout.addStretch(1)

    def _check_updates(self) -> None:
        res: UpdateCheckResult = check_for_updates()
        if not res.checked:
            self.upd_lbl.setText(f"Offline / Unable to reach GitHub: {res.error}")
        elif res.update_available:
            self.upd_lbl.setText(
                f"Update available: {res.latest_version} ({res.release_date}) — Visit Releases page to verify & download."
            )
        else:
            self.upd_lbl.setText(f"Up to date: v{res.current_version} (Latest: {res.latest_version})")
