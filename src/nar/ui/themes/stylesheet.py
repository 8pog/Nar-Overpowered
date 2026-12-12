"""Qt Style Sheet (QSS) builder and bundled font loader."""

from __future__ import annotations

from PySide6.QtGui import QFontDatabase

from nar.core.paths import get_asset_path
from nar.ui.themes.tokens import ThemePalette

_FONTS_LOADED = False


def load_bundled_fonts() -> None:
    global _FONTS_LOADED
    if _FONTS_LOADED:
        return
    for fname in ("space-grotesk.ttf", "alexandria.ttf", "anton.ttf"):
        p = get_asset_path("fonts", fname)
        if p.exists():
            QFontDatabase.addApplicationFont(str(p))
    _FONTS_LOADED = True


def build_qss(p: ThemePalette, lang: str = "en", scale: float = 1.0) -> str:
    font_family = (
        '"Alexandria", "Space Grotesk", "Segoe UI"'
        if lang == "ar"
        else '"Space Grotesk", "Alexandria", "Segoe UI"'
    )
    base_px = max(12, int(round(14 * scale)))
    h1_px = max(20, int(round(24 * scale)))
    h2_px = max(15, int(round(17 * scale)))
    small_px = max(11, int(round(12 * scale)))

    return f"""
    * {{
        font-family: {font_family};
        font-size: {base_px}px;
        color: {p.text_primary};
    }}
    QMainWindow, QWidget#RootWindow {{
        background-color: {p.bg};
    }}
    QWidget#TitleBar {{
        background-color: {p.surface_secondary};
        border-bottom: 1px solid {p.border};
    }}
    QWidget#Sidebar {{
        background-color: {p.surface_secondary};
        border-right: 1px solid {p.border};
        border-left: 1px solid {p.border};
    }}
    QFrame#Card, QFrame[card="true"] {{
        background-color: {p.surface_primary};
        border: 1px solid {p.border};
        border-radius: 16px;
    }}
    QFrame#ElevatedCard {{
        background-color: {p.surface_elevated};
        border: 1px solid {p.border};
        border-radius: 16px;
    }}
    QLabel#PageTitle {{
        font-size: {h1_px}px;
        font-weight: 700;
        color: {p.text_primary};
    }}
    QLabel#SectionTitle {{
        font-size: {h2_px}px;
        font-weight: 700;
        color: {p.text_primary};
    }}
    QLabel#MutedText {{
        font-size: {small_px}px;
        color: {p.text_muted};
    }}
    QLabel#BrandTagline {{
        font-family: "Anton", "Space Grotesk", "Segoe UI";
        font-size: {max(18, int(round(22 * scale)))}px;
        letter-spacing: 1px;
        color: {p.nar_fire};
    }}
    QPushButton {{
        background-color: {p.surface_elevated};
        border: 1px solid {p.border};
        border-radius: 10px;
        padding: 8px 16px;
        font-weight: 600;
    }}
    QPushButton:hover {{
        background-color: {p.surface_hover};
        border-color: {p.accent};
    }}
    QPushButton:disabled {{
        color: {p.disabled};
        border-color: {p.border};
    }}
    QPushButton#PrimaryButton {{
        background-color: {p.nar_fire};
        color: #FFFFFF;
        border: 1px solid {p.nar_fire};
    }}
    QPushButton#PrimaryButton:hover {{
        background-color: {p.accent};
        border-color: {p.accent};
    }}
    QPushButton#DangerButton {{
        background-color: {p.danger};
        color: #FFFFFF;
        border: 1px solid {p.danger};
    }}
    QPushButton#NavButton {{
        background-color: transparent;
        border: 1px solid transparent;
        border-radius: 10px;
        padding: 10px 12px;
        text-align: left;
    }}
    QPushButton#NavButton:hover {{
        background-color: {p.surface_hover};
    }}
    QPushButton#NavButton[active="true"] {{
        background-color: {p.surface_elevated};
        border: 1px solid {p.nar_fire};
        color: {p.nar_fire};
    }}
    QLineEdit, QComboBox {{
        background-color: {p.surface_elevated};
        border: 1px solid {p.border};
        border-radius: 10px;
        padding: 8px 12px;
        selection-background-color: {p.nar_fire};
    }}
    QLineEdit:focus, QComboBox:focus {{
        border: 1px solid {p.accent};
    }}
    QScrollArea {{
        border: none;
        background-color: transparent;
    }}
    QScrollArea > QWidget > QWidget {{
        background-color: transparent;
    }}
    QScrollBar:vertical {{
        background: {p.bg};
        width: 8px;
        margin: 0px;
    }}
    QScrollBar::handle:vertical {{
        background: {p.border};
        border-radius: 4px;
        min-height: 24px;
    }}
    QScrollBar::handle:vertical:hover {{
        background: {p.accent};
    }}
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
        height: 0px;
    }}
    QTableWidget {{
        background-color: {p.surface_primary};
        border: 1px solid {p.border};
        border-radius: 12px;
        gridline-color: {p.border};
    }}
    QHeaderView::section {{
        background-color: {p.surface_secondary};
        color: {p.text_muted};
        padding: 8px;
        border: none;
        border-bottom: 1px solid {p.border};
        font-weight: 600;
    }}
    QProgressBar {{
        background-color: {p.surface_elevated};
        border: 1px solid {p.border};
        border-radius: 6px;
        text-align: center;
        height: 10px;
    }}
    QProgressBar::chunk {{
        background-color: {p.nar_fire};
        border-radius: 5px;
    }}
    QTabWidget::pane {{
        border: 1px solid {p.border};
        border-radius: 12px;
        background-color: {p.surface_primary};
    }}
    QTabBar::tab {{
        background-color: {p.surface_secondary};
        border: 1px solid {p.border};
        padding: 8px 16px;
        border-top-left-radius: 8px;
        border-top-right-radius: 8px;
        margin-right: 4px;
    }}
    QTabBar::tab:selected {{
        background-color: {p.surface_primary};
        border-bottom-color: {p.nar_fire};
        color: {p.nar_fire};
        font-weight: 700;
    }}
    """
