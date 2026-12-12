# -*- mode: python ; coding: utf-8 -*-
from pathlib import Path

ROOT = Path(SPECPATH).parent

a = Analysis(
    [str(ROOT / "src" / "nar" / "main.py")],
    pathex=[str(ROOT / "src")],
    binaries=[],
    datas=[
        *((str(ROOT / "assets" / d), "assets/"+d) for d in ("logos","branding","fonts","audio","icons")),
        (str(ROOT / "src" / "nar" / "localization" / "*.json"), "nar/localization"),
    ],
    hiddenimports=["PySide6.QtSvg"],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["tkinter", "customtkinter"],
    noarchive=False,
    optimize=1,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="NAR-Overpowered",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    icon=str(ROOT / "assets" / "logos" / "nar.ico"),
    version=str(ROOT / "installer" / "version_info.txt"),
    uac_admin=False,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    name="NAR-Overpowered",
)
