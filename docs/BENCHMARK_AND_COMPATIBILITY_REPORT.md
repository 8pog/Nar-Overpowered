# Performance Benchmark & Compatibility Report — NAR OVERPOWERED V2.0

## 1. Measured Performance Benchmarks (Sandbox Environment)

**Test Environment:**
- Host OS: Linux x86_64 (`6.12.117+`), Python `3.11.2`, PySide6 `6.12.1`, `QT_QPA_PLATFORM=offscreen`
- CPU: Intel(R) Xeon(R) 6985P-C (container environment), 7.8 GB RAM

| Metric | Measured Result | Notes |
|---|---:|---|
| Cold Init (`QApplication` + `MainWindow` + `DashboardPage`) | **84.9 ms** | Lazy page loading keeps initial startup well under the 3s target |
| Idle Memory Footprint (RSS) | **69.3 MB** | Dashboard active, telemetry timer registered |
| Telemetry Sample Overhead (`SystemMonitor.sample()`) | **1.95 ms / sample** | Pauses automatically when window is minimized |
| Peak Memory (All 14 Pages Instantiated) | **84.6 MB** | Zero memory leak across page switches |

*Note: Native Windows 11 cold-start (`NAR-Overpowered.exe` PyInstaller bundle) and live WMI/GPU sensor overhead have not been measured on a physical Windows host in this Linux environment.*

---

## 2. Windows Compatibility Matrix & Verification Status

| Target Platform | Support Policy | Verification Status |
|---|---|---|
| **Windows 11 Home / Pro (23H2 / 24H2+, Builds 22621–26100+)** | Primary supported target (full AI Manager, Explorer, Gaming, Cleaner, Services) | Automated unit/integration/UI tests passed via `MockSystemAdapter`; **live Windows VM execution untested (Linux host)** |
| **Windows 10 (2004+, Build 19041+)** | Supported for Performance, Gaming, Debloater, Cleaner, Startup, Services, Privacy, Recovery; Win11-only policies (`Recall`, `Home/Gallery` CLSID, `Compact View`, `Classic Context Menu`) automatically gated as `Unsupported` | Build-gating verified via `MockSystemAdapter`; **live Windows 10 VM untested** |
| **Linux / Non-Windows** | Preview & automated test mode only; live registry/service mutations safely disabled | **Verified (14/14 pytest tests passing)** |

---

## 3. Windows Build & Packaging Status

- **Completed in Repository**: `installer/nar_overpowered.spec`, `installer/version_info.txt`, `installer/nar_overpowered.iss` (Inno Setup), `scripts/build_windows.ps1`, `.github/workflows/release-windows.yml`, multi-resolution `assets/logos/nar.ico` (16–256 px).
- **Requires Windows Host / CI Runner**: Compiling `NAR-Overpowered.exe`, `NAR-Overpowered-Portable-x64.zip`, and `NAR-Overpowered-Setup-x64.exe` (and optional Authenticode code signing) must be executed on Windows (`windows-latest` GitHub Actions runner or local Windows 10/11 machine). Unsigned artifacts are never represented as signed.
