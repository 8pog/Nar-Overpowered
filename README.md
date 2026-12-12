![NAR OVERPOWERED](assets/banners/hero.jpg)

[العربية](README.ar.md) · [nar.best](https://nar.best/) · [Preview notes](https://github.com/8pog/Nar-Overpowered/releases/tag/v2.1.0-preview.1)

# NAR OVERPOWERED

Windows 10/11 x64 · **2.1.0 Preview 1** · Python 3.11 + PySide6 · MIT project metadata

Review Windows settings, see live hardware readings and prepare a gaming session. Inspect the tradeoffs of individual changes before applying them.

[**Download portable ZIP**](https://github.com/8pog/Nar-Overpowered/releases/download/v2.1.0-preview.1/NAR-Overpowered-Portable-x64.zip) · [Setup EXE](https://github.com/8pog/Nar-Overpowered/releases/download/v2.1.0-preview.1/NAR-Overpowered-Setup-x64.exe) · [Full preview source](https://github.com/8pog/Nar-Overpowered/releases/download/v2.1.0-preview.1/NAR-Source.zip) · [SHA-256](https://github.com/8pog/Nar-Overpowered/releases/download/v2.1.0-preview.1/SHA256SUMS.txt)

![Live dashboard](assets/screenshots/dashboard-en.jpg)

## Start here

1. Compare the SHA-256 of the downloaded file with the release list using Get-FileHash in PowerShell. These preview binaries are unsigned.
2. Extract the entire portable ZIP and start NAR-Overpowered.exe beside its _internal folder. Alternatively, launch Setup and select English or Arabic. Only portable launch has been tested.
3. Review the dashboard first. Ctrl+K opens search. Ctrl+B toggles the sidebar. Switch language without restarting.

## Explore

| Area | What to check |
|---|---|
| Dashboard | CPU, RAM, disk, available GPU telemetry and restart status |
| Gaming | CS2 and other profiles, temporary settings and session recovery |
| Windows | Startup entries, services, installed packages, Explorer and privacy options |
| Personalization | Theme, motion, scaling, sounds, sidebar and tray preferences |

[90-second 4K showcase](https://github.com/8pog/Nar-Overpowered/releases/download/v2.1.0-preview.1/NAR-4K60.mp4) · [Trailer](https://github.com/8pog/Nar-Overpowered/releases/download/v2.1.0-preview.1/NAR-Trailer.mp4) · [Recorded walkthrough and measurements](https://github.com/8pog/Nar-Overpowered/releases/download/v2.1.0-preview.1/NAR-Measurements.mp4)

![Navigation](assets/previews/navigation.gif)
[All screens](assets/screenshots/) · [Arabic](assets/previews/arabic.gif) · [Gaming](assets/previews/gaming.gif)

## Safety and recovery

Use a separate system backup. Review each confirmation. Snapshots cover recorded changes only. Deleted files are outside transaction rollback. Use Recovery to inspect snapshots and restore a session. Keep the local backup directory intact. Exports require the same local key, including after reinstall. Unsigned older exports cannot be imported by this preview.

## Test notes and FAQ

**Will this increase FPS?** No verified comparison is available. One Windows 11 source run measured 231 ms for UI construction, 110 MiB resident memory and 148 MiB peak. [Method and limits](BENCHMARK.md)

**What was checked?** 15 automated tests passed, one link test skipped for missing privileges. Windows EXE startup and language switching passed. Clean installation, full system recovery, Windows 10, all DPI settings and some dynamic translations still need testing.

**How do I build it?** Extract the preview source. In a Python 3.11 virtual environment with Inno Setup 6 and Git, run scripts/build_windows.ps1 from a checkout. For a source ZIP use python -m pip install -r requirements.lock, set PYTHONPATH to src and run python -m nar.main. The root Python scripts are legacy 1.1 tools.

[Release notes](RELEASE.md) · [Security](SECURITY.md) · [Guide](docs/en/USER_GUIDE.md) · [Changelog](CHANGELOG.md)

Next tests cover installation, live rollback and repeatable frame times.

ABU NAR · [GitHub](https://github.com/8pog) · [X](https://x.com/_8pog) · [Instagram](https://www.instagram.com/_8pog/)
