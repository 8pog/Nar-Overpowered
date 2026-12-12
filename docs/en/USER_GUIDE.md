# NAR OVERPOWERED V2.0 — User Guide (English)

## 1. Overview & Installation
NAR OVERPOWERED V2.0 is a unified Windows 10/11 optimization suite by **ABU NAR** ([nar.best](https://nar.best/)).
- **Installer (`NAR-Overpowered-Setup-x64.exe`)**: Installs cleanly to Program Files with Start Menu & optional Desktop shortcuts and a standard uninstaller.
- **Portable (`NAR-Overpowered-Portable-x64.zip`)**: Extract and run `NAR-Overpowered.exe` directly.
- **Privileges**: Launches as a standard user. Administrator elevation (UAC) is requested only for `HKLM` or Windows service changes.

## 2. Backup & Recovery (Read This First)
Every modification made by NAR OVERPOWERED automatically records an atomic snapshot of the **exact original value** (registry hive, path, value name, type, existence, service startup/state, or active power plan) before applying changes.
- **Undo Last Operation**: Reverts the most recent snapshot.
- **Restore All NAR Changes**: Reverts every reversible snapshot created by NAR.
- **Export / Import**: Save your backup snapshots as JSON for safekeeping.

## 3. Modules & Risk Levels
- **Safe**: Zero-tradeoff user preferences (e.g., Menu Show Delay, Wallpaper Quality, Advertising ID).
- **Low Risk**: Documented policies with minor convenience trade-offs (e.g., Delivery Optimization HTTP-only, Edge Startup Boost).
- **Moderate Risk**: System-level changes with noticeable behavior differences (e.g., Disabling Hibernation or SysMain).
- **Protected**: Windows Security (Defender, Firewall, UAC), Microsoft Store, WebView2, Accessibility (Voice Access), and anti-cheat services are locked from disabling.

## 4. Keyboard Shortcuts
- `Ctrl + K`: Open Global Search / Command Palette.
- `Esc`: Close active dialogs safely.

## 5. Known Limitations
- GPU temperature/utilization requires supported vendor telemetry (e.g., `nvidia-smi`). Unsupported sensors display `Unavailable`.
- Windows 11-specific shell policies (Recall, Gallery, Compact View, Classic Context Menu) are automatically marked `Unsupported` on Windows 10.
