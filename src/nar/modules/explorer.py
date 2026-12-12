"""File Explorer Configuration Module (replaces unsafe explorer_config.py)."""

from __future__ import annotations

from nar.core.models import (
    OperationResult,
    PrivilegeLevel,
    RegistrySpec,
    RiskLevel,
    TweakDefinition,
)
from nar.core.operation_registry import OperationType
from nar.core.system_adapter import SystemAdapter
from nar.modules.tweak_engine import TweakEngine


def get_explorer_tweaks() -> list[TweakDefinition]:
    adv = r"Software\Microsoft\Windows\CurrentVersion\Explorer\Advanced"
    exp = r"Software\Microsoft\Windows\CurrentVersion\Explorer"
    desk = r"Software\Microsoft\Windows\CurrentVersion\Explorer\HideDesktopIcons\NewStartPanel"
    return [
        TweakDefinition(
            id="exp_launch_to_this_pc",
            module="explorer",
            category="navigation",
            title_key="Open File Explorer to 'This PC'",
            desc_key="Sets default File Explorer landing view to This PC instead of Home.",
            benefit_key="Direct access to drives without loading Recent/Quick Access.",
            disadvantage_key="Home/Quick Access is one click away in the sidebar.",
            justification="Windows Explorer Advanced: LaunchTo = 1 (This PC) vs 2 (Home)",
            supported_builds="Windows 10 / Windows 11",
            privilege=PrivilegeLevel.STANDARD,
            restart_required=False,
            risk=RiskLevel.SAFE,
            reversible=True,
            registry_ops=[RegistrySpec("HKCU", adv, "LaunchTo", "REG_DWORD", 1, 2)],
        ),
        TweakDefinition(
            id="exp_hide_home",
            module="explorer",
            category="navigation",
            title_key="Hide 'Home' from Navigation Pane",
            desc_key="Hides the Home entry in the left navigation tree.",
            benefit_key="Cleaner navigation sidebar.",
            disadvantage_key="Home shortcut is hidden from the tree.",
            justification="CLSID {f874310e-b6b7-47dc-bc84-b9e6b38f5903} System.IsPinnedToNameSpaceTree",
            supported_builds="Windows 11",
            privilege=PrivilegeLevel.STANDARD,
            restart_required=True,
            risk=RiskLevel.SAFE,
            reversible=True,
            min_build=22000,
            registry_ops=[
                RegistrySpec(
                    "HKCU",
                    r"Software\Classes\CLSID\{f874310e-b6b7-47dc-bc84-b9e6b38f5903}",
                    "System.IsPinnedToNameSpaceTree",
                    "REG_DWORD",
                    0,
                    1,
                )
            ],
        ),
        TweakDefinition(
            id="exp_hide_gallery",
            module="explorer",
            category="navigation",
            title_key="Hide 'Gallery' from Navigation Pane",
            desc_key="Hides the Gallery photo view from the Explorer sidebar.",
            benefit_key="Prevents accidental photo indexing lag in Explorer.",
            disadvantage_key="Gallery view is hidden from sidebar.",
            justification="CLSID {e88865ea-0e1c-4e20-9aa6-edcd0212c87c} System.IsPinnedToNameSpaceTree",
            supported_builds="Windows 11 23H2+",
            privilege=PrivilegeLevel.STANDARD,
            restart_required=True,
            risk=RiskLevel.SAFE,
            reversible=True,
            min_build=22621,
            registry_ops=[
                RegistrySpec(
                    "HKCU",
                    r"Software\Classes\CLSID\{e88865ea-0e1c-4e20-9aa6-edcd0212c87c}",
                    "System.IsPinnedToNameSpaceTree",
                    "REG_DWORD",
                    0,
                    1,
                )
            ],
        ),
        TweakDefinition(
            id="exp_hide_network",
            module="explorer",
            category="navigation",
            title_key="Hide 'Network' from Navigation Pane",
            desc_key="Hides the Network discovery entry from the Explorer sidebar.",
            benefit_key="Reduces accidental SMB/LAN network discovery stalls.",
            disadvantage_key="Network shares must be opened via \\\\server path.",
            justification="CLSID {F02C1A0D-BE21-4350-88B0-7367FC96EF3C} System.IsPinnedToNameSpaceTree",
            supported_builds="Windows 10 / Windows 11",
            privilege=PrivilegeLevel.STANDARD,
            restart_required=True,
            risk=RiskLevel.SAFE,
            reversible=True,
            registry_ops=[
                RegistrySpec(
                    "HKCU",
                    r"Software\Classes\CLSID\{F02C1A0D-BE21-4350-88B0-7367FC96EF3C}",
                    "System.IsPinnedToNameSpaceTree",
                    "REG_DWORD",
                    0,
                    1,
                )
            ],
        ),
        TweakDefinition(
            id="exp_show_recycle_nav",
            module="explorer",
            category="navigation",
            title_key="Show Recycle Bin in Navigation Pane",
            desc_key="Pins Recycle Bin in the Explorer left sidebar.",
            benefit_key="Quick Recycle Bin access even when desktop icons are hidden.",
            disadvantage_key="Adds one extra entry to the sidebar.",
            justification="CLSID {645FF040-5081-101B-9F08-00AA002F954E} System.IsPinnedToNameSpaceTree",
            supported_builds="Windows 10 / Windows 11",
            privilege=PrivilegeLevel.STANDARD,
            restart_required=True,
            risk=RiskLevel.SAFE,
            reversible=True,
            registry_ops=[
                RegistrySpec(
                    "HKCU",
                    r"Software\Classes\CLSID\{645FF040-5081-101B-9F08-00AA002F954E}",
                    "System.IsPinnedToNameSpaceTree",
                    "REG_DWORD",
                    1,
                    0,
                )
            ],
        ),
        TweakDefinition(
            id="exp_hide_desktop_recycle",
            module="explorer",
            category="desktop",
            title_key="Hide Recycle Bin on Desktop",
            desc_key="Hides the Recycle Bin icon from the Desktop.",
            benefit_key="Clean minimalist desktop.",
            disadvantage_key="Recycle Bin accessed via Explorer or Start instead.",
            justification="HideDesktopIcons\\NewStartPanel\\{645FF040-5081-101B-9F08-00AA002F954E}",
            supported_builds="Windows 10 / Windows 11",
            privilege=PrivilegeLevel.STANDARD,
            restart_required=True,
            risk=RiskLevel.SAFE,
            reversible=True,
            registry_ops=[
                RegistrySpec(
                    "HKCU",
                    desk,
                    "{645FF040-5081-101B-9F08-00AA002F954E}",
                    "REG_DWORD",
                    1,
                    0,
                    delete_on_default=True,
                )
            ],
        ),
        TweakDefinition(
            id="exp_compact_view",
            module="explorer",
            category="interface",
            title_key="Compact View",
            desc_key="Reduces vertical padding between files and folders in File Explorer.",
            benefit_key="Shows more files on screen at once.",
            disadvantage_key="Smaller touch/click targets.",
            justification="Windows Explorer Advanced: UseCompactMode = 1",
            supported_builds="Windows 11",
            privilege=PrivilegeLevel.STANDARD,
            restart_required=False,
            risk=RiskLevel.SAFE,
            reversible=True,
            min_build=22000,
            registry_ops=[RegistrySpec("HKCU", adv, "UseCompactMode", "REG_DWORD", 1, 0)],
        ),
        TweakDefinition(
            id="exp_show_hidden_files",
            module="explorer",
            category="interface",
            title_key="Show Hidden Files & Folders",
            desc_key="Displays hidden files and folders in File Explorer.",
            benefit_key="Essential for developers and power users inspecting AppData.",
            disadvantage_key="Shows desktop.ini and hidden dotfiles.",
            justification="Windows Explorer Advanced: Hidden = 1 (Show) vs 2 (Hide)",
            supported_builds="Windows 10 / Windows 11",
            privilege=PrivilegeLevel.STANDARD,
            restart_required=False,
            risk=RiskLevel.SAFE,
            reversible=True,
            registry_ops=[RegistrySpec("HKCU", adv, "Hidden", "REG_DWORD", 1, 2)],
        ),
        TweakDefinition(
            id="exp_show_file_extensions",
            module="explorer",
            category="interface",
            title_key="Show File Name Extensions",
            desc_key="Always displays file extensions (.exe, .pdf, .txt) in Explorer.",
            benefit_key="Prevents disguised-executable phishing and improves clarity.",
            disadvantage_key="Slightly longer filenames.",
            justification="Windows Explorer Advanced: HideFileExt = 0",
            supported_builds="Windows 10 / Windows 11",
            privilege=PrivilegeLevel.STANDARD,
            restart_required=False,
            risk=RiskLevel.SAFE,
            reversible=True,
            registry_ops=[RegistrySpec("HKCU", adv, "HideFileExt", "REG_DWORD", 0, 1)],
        ),
        TweakDefinition(
            id="exp_disable_recent_frequent",
            module="explorer",
            category="privacy",
            title_key="Disable Recent Files & Frequent Folders",
            desc_key="Stops Explorer from tracking and showing recently opened files and frequent folders.",
            benefit_key="Improves local privacy on shared or streamed screens.",
            disadvantage_key="Quick Access no longer lists recent items.",
            justification="Windows Explorer: ShowRecent=0, ShowFrequent=0",
            supported_builds="Windows 10 / Windows 11",
            privilege=PrivilegeLevel.STANDARD,
            restart_required=False,
            risk=RiskLevel.SAFE,
            reversible=True,
            registry_ops=[
                RegistrySpec("HKCU", exp, "ShowRecent", "REG_DWORD", 0, 1),
                RegistrySpec("HKCU", exp, "ShowFrequent", "REG_DWORD", 0, 1),
            ],
        ),
        TweakDefinition(
            id="exp_classic_context_menu",
            module="explorer",
            category="interface",
            title_key="Classic Windows 10 Context Menu",
            desc_key="Restores the full right-click menu without needing 'Show more options'.",
            benefit_key="One-click access to 7-Zip, Git, and shell extensions.",
            disadvantage_key="Uses classic Win32 menu styling instead of WinUI menu.",
            justification="Per-user CLSID {86ca1aa0-34aa-4e8b-a509-50c905bae2a2}\\InprocServer32",
            supported_builds="Windows 11",
            privilege=PrivilegeLevel.STANDARD,
            restart_required=True,
            risk=RiskLevel.LOW,
            reversible=True,
            min_build=22000,
            registry_ops=[
                RegistrySpec(
                    "HKCU",
                    r"Software\Classes\CLSID\{86ca1aa0-34aa-4e8b-a509-50c905bae2a2}\InprocServer32",
                    "",
                    "REG_SZ",
                    "",
                    "",
                    delete_on_default=True,
                ),
            ],
        ),
    ]


class ExplorerManager:
    def __init__(self, adapter: SystemAdapter, engine: TweakEngine) -> None:
        self.adapter = adapter
        self.engine = engine
        self.tweaks = {t.id: t for t in get_explorer_tweaks()}

    def restart_explorer(self) -> OperationResult:
        if not self.adapter.is_windows:
            return OperationResult(
                False, OperationType.RESTART_EXPLORER.value, "Explorer restart is Windows-only.", exit_code=-1
            )
        stop = self.adapter.run_command(["taskkill.exe", "/f", "/im", "explorer.exe"], timeout=10)
        start = self.adapter.run_command(["cmd.exe", "/c", "start", "", "explorer.exe"], timeout=10)
        ok = start.returncode == 0
        return OperationResult(
            success=ok,
            operation_id=OperationType.RESTART_EXPLORER.value,
            message="File Explorer restarted."
            if ok
            else (stop.stderr or start.stderr or "Failed to restart Explorer."),
            verified=ok,
        )
