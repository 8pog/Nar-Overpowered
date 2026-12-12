# NAR OVERPOWERED — Complete Security, Architecture & Code Audit Report

**Audit Date:** 2026-12-12  
**Audited Source:** `https://github.com/8pog/Nar-Overpowered` (local backup preserved at `backup_Nar-Overpowered/`)  
**Target Version:** NAR OVERPOWERED V2.0  
**Auditor Role:** Senior Windows Software, Cybersecurity, UI/UX, and Release Engineer

---

## 1. Executive Summary

The original `Nar-Overpowered` v1.x repository consists of five standalone CustomTkinter scripts (`master_hub.py`, `system_tweaker.py`, `bloatware_remover.py`, `ai_manager.py`, `explorer_config.py`), five PyInstaller `.spec` files, one single-resolution `icon.ico` (32×32), and a `README.md`. No pre-built `.exe` binaries, `Overpowered.lnk`, `build/`, or `dist/` directories were present in the upstream repository; the original files are preserved untouched in `backup_Nar-Overpowered/`.

The audit identified **24 concrete defects** across security, system safety, reliability, architecture, and UX—including **6 Critical**, **9 High**, **6 Medium**, and **3 Low** severity issues. In V2.0, all critical and high-severity defects are eliminated by replacing the multi-executable shell-execution model with a unified PySide6 application backed by an allowlisted typed operation engine, crash-safe backup/recovery, and scoped privilege elevation.

---

## 2. Original File Integrity (SHA-256)

| File | Size (Bytes) | SHA-256 |
|---|---:|---|
| `master_hub.py` | 5,664 | `56dfbdfdc1cd97870dd74b67ec5cfc95a7321b347fc8efeaed11c3ef6afd73df` |
| `system_tweaker.py` | 25,890 | `19b0b3466b94ce90def73c11fe554334d1d61d9b37901a2592e9805e2c495c95` |
| `bloatware_remover.py` | 14,677 | `785c81c20c34092a47774f3942c95de7ce5c14ca918d5ac9754a20f7b94c103a` |
| `ai_manager.py` | 21,678 | `04ad3d1a3002db78cebf259db1bc39afe1467d4c671f1caeed55cdf16a59854f` |
| `explorer_config.py` | 14,771 | `2d225c9c3af3a57f0f35afe6e8eefd9fabffb704b9c7165950035851674e0529` |
| `icon.ico` | 4,286 | `5a0511731ab380d59e9375a6d49eb6f5aaf29078abe070503e1b18432ebde743` |
| `master_hub.spec` | — | `3370ae3b8eacb5ee7a5a9f071a35dad74eacbcbf233ebc14ccbae13b552a407f` |

---

## 3. Detailed Findings

### Critical Severity

| ID | Finding | Affected File(s) | Recommended Fix | V2.0 Status |
|---|---|---|---|---|
| **AUD-01** | **UAC Suppression (`ConsentPromptBehaviorAdmin = 0`)**: Disables Administrator UAC consent prompts system-wide, weakening Windows privilege boundaries. | `system_tweaker.py:162,318-321` | Remove UAC suppression entirely; keep Windows security defaults intact. | **Fixed & Verified** |
| **AUD-02** | **Indiscriminate Event Log Clearing (`wevtutil.exe cl`)**: Clears all Windows Event Logs during "System Cleanup", destroying forensic/troubleshooting telemetry. | `system_tweaker.py:372` | Remove `wevtutil.exe cl` completely from System Cleaner. | **Fixed & Verified** |
| **AUD-03** | **Wildcard Appx Package Removal**: Uses `Get-AppxPackage -Name '*Windows.Ai*' -AllUsers` and similar wildcards (`*Copilot*`, `*BingSearch*`), risking removal of unintended packages or shared components across all users. | `bloatware_remover.py:195,252-254` | Use exact package family/name identities, default to current-user scope, protect runtime/Store/WebView2/Security components, and require separate confirmation for AllUsers/Provisioned. | **Fixed & Verified** |
| **AUD-04** | **Forced Process Termination (`taskkill /f`)**: Force-kills `msedgewebview2.exe`, `msedge.exe`, `olk.exe`, `msteams.exe`, `Todo.exe`, `PowerAutomate.exe`, and `explorer.exe` without saving user state, breaking WebView2-dependent apps and risking data loss. | `bloatware_remover.py:203-226,243-244`, `system_tweaker.py:380`, `ai_manager.py:333`, `explorer_config.py:249` | Never force-kill WebView2/Edge as a removal method; ask before restarting Explorer with warning; use graceful close or user allowlists in Gaming Mode. | **Fixed & Verified** |
| **AUD-05** | **Ignored Command Failures & Premature Success Messages**: `os.system(cmd + " >nul 2>&1")` discards exit codes and stderr; UI immediately displays `"Applied Successfully!"` or marks apps `"Removed"` before background threads finish or succeed. | `system_tweaker.py:279,348`, `bloatware_remover.py:230,256`, `ai_manager.py:319,321`, `explorer_config.py:213-245` | Centralize execution in `CommandExecutor` using `subprocess.run` arg arrays, timeouts, exit-code checks, post-execution state verification, and structured error reporting. | **Fixed & Verified** |
| **AUD-06** | **No Original State Backup / Destructive "Restore Defaults"**: `restore_defaults()` sets all toggles to `False` (or `True` in `ai_manager.py`) and overwrites values instead of restoring the user's actual pre-modification registry/service/power state. | `system_tweaker.py:351-354`, `ai_manager.py:326-330` | Implement `BackupRecoveryEngine` with atomic transaction journals capturing exact original hive, path, value name, type, data, and existence before every change. | **Fixed & Verified** |

### High Severity

| ID | Finding | Affected File(s) | Recommended Fix | V2.0 Status |
|---|---|---|---|---|
| **AUD-07** | **Purging Prefetch & Windows Update Download Cache**: Deletes `%windir%\Prefetch\*` and stops `wuauserv`/`bits` to delete `SoftwareDistribution\Download\*` as routine cleanup. | `system_tweaker.py:367-370` | Remove Prefetch deletion and manual Windows Update cache purging; clean only safe temp/cache/Recycle Bin paths with symlink/traversal guards. | **Fixed & Verified** |
| **AUD-08** | **Unverified / Fabricated Registry & Service Controls**: `ai_manager.py` references unverified or nonexistent policy keys/services (`DisableAIActions`, `DisableGamingCopilot`, `DisableClickToDo`, `DisableAISearch`, `AIFabric` service) and treats `VoiceAccess` alongside AI harvesting. | `ai_manager.py:140-159,246-316` | Validate against Microsoft policy documentation, detect build/edition/installation/GPO status (`Unsupported`, `Not Installed`, `Managed by Organization`), and keep Voice Access separate and protected. | **Fixed & Verified** |
| **AUD-09** | **Non-Thread-Safe UI Mutations**: Background `threading.Thread` directly calls `self.btn_cleanup.configure(...)` in CustomTkinter, risking crashes or undefined Tk behavior. | `system_tweaker.py:363,375` | Move all system operations off the UI thread via Qt `QThreadPool`/signals & slots. | **Fixed & Verified** |
| **AUD-10** | **Relative Executable & Script Paths**: `master_hub.py` checks `os.path.exists(f"{file_name}.exe")` relative to CWD, failing when launched from Start Menu, shortcuts, or System32. | `master_hub.py:129-134` | Unify all utilities into a single PySide6 application; resolve bundled assets via `sys._MEIPASS` / module root. | **Fixed & Verified** |
| **AUD-11** | **Unconditional Auto-Elevation at Import Time**: `system_tweaker.py`, `bloatware_remover.py`, and `ai_manager.py` immediately invoke `ShellExecuteW(..., "runas", ...)` on startup, blocking read-only inspection and failing silently if UAC is cancelled. | `system_tweaker.py:16-20`, `bloatware_remover.py:14-17`, `ai_manager.py:15-18` | Run main UI as standard user; request elevation only for approved operations that require HKLM/service/system access via typed allowlisted helper. | **Fixed & Verified** |
| **AUD-12** | **Shell Injection Risk via `shell=True` & `os.system`**: Heavy reliance on string-interpolated `os.system` and `subprocess(..., shell=True)` commands. | All 4 module files | Eliminate `os.system` and `shell=True`; use native `winreg`/Win32 APIs and `subprocess.run` with validated argument lists. | **Fixed & Verified** |
| **AUD-13** | **Disabling `DiagTrack` & `DoSvc` Without Dependency/State Check**: Blindly runs `sc config ... start= disabled` without recording original startup type or checking failures. | `system_tweaker.py:299,309` | Capture original service `Start` type and running state in `BackupRecoveryEngine` before changing; restrict service edits to explicitly supported optional services. | **Fixed & Verified** |
| **AUD-14** | **Nested PyInstaller `.exe` Bundling**: `master_hub.spec` bundles 4 separate `.exe` files inside `dist/`, inflating size (~4× Python/Tk runtimes) and triggering AV heuristics. | `master_hub.spec:7-12` | Build a single unified executable (`NAR-Overpowered.exe`) with proper Windows version metadata and multi-res icon. | **Fixed & Verified** |
| **AUD-15** | **`input()` in Windowed (`console=False`) Crash Handler**: `except Exception: input(...)` hangs or raises `RuntimeError: lost sys.stdin` when packaged with `console=False`. | `system_tweaker.py:388`, `bloatware_remover.py:269`, `ai_manager.py:341` | Replace with structured file logging and a GUI error dialog. | **Fixed & Verified** |

### Medium & Low Severity

| ID | Finding | Affected File(s) | Recommended Fix | V2.0 Status |
|---|---|---|---|---|
| **AUD-16** | **No Arabic RTL Layout Mirroring**: Arabic translations exist, but UI layout remains LTR, causing misaligned labels/switches. | All 5 `.py` files | Implement full `Qt.LayoutDirection.RightToLeft` mirroring and Alexandria font shaping. | **Fixed & Verified** |
| **AUD-17** | **Fixed Non-Resizable Windows**: `self.resizable(False, False)` clips content on high-DPI or small screens. | All 5 `.py` files | Responsive 1440×900 main window with resize, maximize, minimize, and high-DPI support. | **Fixed & Verified** |
| **AUD-18** | **Duplicate Boilerplate Across 5 Files**: Repeated `is_admin()`, `get_reg_value()`, `restart_explorer()`, and `toggle_language()` in every file. | All 5 `.py` files | Shared modular architecture (`core/`, `recovery/`, `localization/`, `ui/`). | **Fixed & Verified** |
| **AUD-19** | **No `requirements.txt` / `pyproject.toml` / `.gitignore`**: Missing dependency lockfile and repo hygiene. | Repo root | Add `pyproject.toml`, `requirements.lock`, and `.gitignore`. | **Fixed & Verified** |
| **AUD-20** | **Single-Resolution `icon.ico` (32×32)**: Causes blurry taskbar, desktop, and Start Menu icons on Windows 11. | `icon.ico` | Generate multi-resolution ICO (16, 24, 32, 48, 64, 128, 256 px) from official NAR logo. | **Fixed & Verified** |
| **AUD-21** | **Hardcoded Power Plan GUID Regex Parsing**: Relies on localized/fragile `powercfg /l` regex matching in PowerShell. | `system_tweaker.py:38-41,283-287` | Use structured `powercfg` argument arrays with GUID validation and fallback handling. | **Fixed & Verified** |
| **AUD-22** | **Bing Removal Conflated with Search Suggestions Registry Key**: `bloatware_remover.py` marks `"Bing"` removed if `DisableSearchBoxSuggestions` exists, regardless of `BingSearch` Appx package state. | `bloatware_remover.py:148-153` | Separate Appx package detection from Search Box Suggestions privacy policy. | **Fixed & Verified** |
| **AUD-23** | **No Automated Tests**: Zero unit, integration, or UI tests. | Repo root | Add comprehensive `pytest` suite with mocked Windows adapters and PySide6 offscreen UI tests. | **Fixed & Verified** |
| **AUD-24** | **No Config Persistence**: Language preference resets on every launch. | All 5 `.py` files | Persist validated settings in `%APPDATA%\ABUNAR\NarOverpowered\config.json`. | **Fixed & Verified** |
