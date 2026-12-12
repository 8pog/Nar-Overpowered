# Changelog

## 2.1.0 Preview 1

Bilingual navigation, branded startup, tray controls, sensor refresh, local backup authentication and Windows packaging. See RELEASE.md for verification limits.

## [2.0.0] — 2026-12-12

### Added
- Unified **PySide6** desktop application (`1440×900` responsive, high-DPI, Dark/Light/System themes).
- Full **Arabic RTL** (`Alexandria` font + layout mirroring) and **English LTR** (`Space Grotesk` font) localization.
- **Backup & Recovery Engine** with atomic transaction journals, Undo Last, Restore Selected, Restore All, and Backup Export/Import.
- **Dashboard** with live `psutil` telemetry, sparkline graphs, and read-only Quick Scan.
- **NAR Gaming Mode** (CS2 Competitive, FiveM, Valorant, GTA V, Custom) with allowlist, auto-restoration, and PresentMon/CapFrameX CSV/JSON benchmark parser.
- **7 Optimization Profiles** with pre-execution change preview and validated JSON schema import/export.
- **Safe System Cleaner**, **Startup Manager**, **Services & Process Inspector**, **Privacy & Security Center**, and **Ctrl+K Command Palette**.
- Multi-resolution `nar.ico` (16–256 px) and official `nar.best` brand assets.
- Automated `pytest` unit, integration, and offscreen UI test suite, plus PyInstaller + Inno Setup + GitHub Actions release pipeline.

### Security & Safety Fixes (from V1.x Audit)
- Removed UAC suppression (`ConsentPromptBehaviorAdmin = 0`).
- Removed Windows Event Log clearing (`wevtutil.exe cl`), Prefetch deletion, and manual `SoftwareDistribution` purging.
- Replaced wildcard Appx removal and `taskkill /f` of WebView2/Edge with exact package-identity removal and post-removal verification.
- Replaced `os.system` / `shell=True` strings with allowlisted typed operations and `subprocess.run` argument arrays.
- Removed unconditional auto-elevation on startup; main UI runs as standard user.
