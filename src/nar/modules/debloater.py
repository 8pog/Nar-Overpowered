"""Safe Bloatware Remover with exact package identities and post-removal verification."""

from __future__ import annotations

import json
from dataclasses import dataclass
from enum import Enum

from nar.core.models import OperationResult
from nar.core.operation_registry import OperationType
from nar.core.system_adapter import SystemAdapter


class PackageCategory(str, Enum):
    OPTIONAL = "optional"
    ADVANCED = "advanced"
    PROTECTED = "protected"
    UNSUPPORTED = "unsupported"


@dataclass(frozen=True)
class KnownPackageMeta:
    package_name: str
    display_name: str
    category: PackageCategory
    reinstall_hint: str
    dependencies: str = "None"


KNOWN_PACKAGES: dict[str, KnownPackageMeta] = {
    "Microsoft.WindowsCamera": KnownPackageMeta(
        "Microsoft.WindowsCamera", "Windows Camera", PackageCategory.OPTIONAL, "winget install 9WZDNCRFJBBG"
    ),
    "Microsoft.DevHome": KnownPackageMeta(
        "Microsoft.DevHome", "Dev Home", PackageCategory.OPTIONAL, "winget install Microsoft.DevHome"
    ),
    "Microsoft.WindowsFeedbackHub": KnownPackageMeta(
        "Microsoft.WindowsFeedbackHub",
        "Feedback Hub",
        PackageCategory.OPTIONAL,
        "Microsoft Store: Feedback Hub",
    ),
    "Microsoft.Copilot": KnownPackageMeta(
        "Microsoft.Copilot", "Microsoft Copilot App", PackageCategory.OPTIONAL, "Microsoft Store: Copilot"
    ),
    "Microsoft.BingSearch": KnownPackageMeta(
        "Microsoft.BingSearch", "Microsoft Bing Search", PackageCategory.OPTIONAL, "Microsoft Store: Bing"
    ),
    "Clipchamp.Clipchamp": KnownPackageMeta(
        "Clipchamp.Clipchamp",
        "Microsoft Clipchamp",
        PackageCategory.OPTIONAL,
        "winget install Clipchamp.Clipchamp",
    ),
    "Microsoft.BingNews": KnownPackageMeta(
        "Microsoft.BingNews", "Microsoft News", PackageCategory.OPTIONAL, "Microsoft Store: Microsoft News"
    ),
    "MSTeams": KnownPackageMeta(
        "MSTeams", "Microsoft Teams (Personal)", PackageCategory.OPTIONAL, "winget install Microsoft.Teams"
    ),
    "Microsoft.Todos": KnownPackageMeta(
        "Microsoft.Todos", "Microsoft To Do", PackageCategory.OPTIONAL, "Microsoft Store: Microsoft To Do"
    ),
    "Microsoft.OutlookForWindows": KnownPackageMeta(
        "Microsoft.OutlookForWindows",
        "Outlook for Windows",
        PackageCategory.OPTIONAL,
        "Microsoft Store: Outlook for Windows",
    ),
    "Microsoft.PowerAutomateDesktop": KnownPackageMeta(
        "Microsoft.PowerAutomateDesktop",
        "Power Automate",
        PackageCategory.ADVANCED,
        "Microsoft Store: Power Automate",
    ),
    "MicrosoftCorporationII.QuickAssist": KnownPackageMeta(
        "MicrosoftCorporationII.QuickAssist",
        "Quick Assist",
        PackageCategory.ADVANCED,
        "winget install 9P7BP5VNWKX5",
    ),
    "Microsoft.MicrosoftSolitaireCollection": KnownPackageMeta(
        "Microsoft.MicrosoftSolitaireCollection",
        "Microsoft Solitaire Collection",
        PackageCategory.OPTIONAL,
        "Microsoft Store: Solitaire",
    ),
    "Microsoft.WindowsSoundRecorder": KnownPackageMeta(
        "Microsoft.WindowsSoundRecorder",
        "Windows Sound Recorder",
        PackageCategory.OPTIONAL,
        "Microsoft Store: Sound Recorder",
    ),
    "Microsoft.MicrosoftStickyNotes": KnownPackageMeta(
        "Microsoft.MicrosoftStickyNotes",
        "Microsoft Sticky Notes",
        PackageCategory.OPTIONAL,
        "Microsoft Store: Sticky Notes",
    ),
}

PROTECTED_PREFIXES = (
    "Microsoft.WindowsStore",
    "Microsoft.StorePurchaseApp",
    "Microsoft.DesktopAppInstaller",
    "Microsoft.SecHealthUI",
    "Microsoft.Windows.SecHealthUI",
    "Microsoft.WebView2",
    "Microsoft.VCLibs",
    "Microsoft.NET",
    "Microsoft.UI.Xaml",
    "Microsoft.WindowsAppRuntime",
    "Microsoft.GamingServices",
    "Microsoft.XboxGamingOverlay",
    "Microsoft.XboxIdentityProvider",
    "MicrosoftWindows.Client",
)


@dataclass
class InstalledPackageInfo:
    name: str
    display_name: str
    package_full_name: str
    publisher: str
    version: str
    scope: str
    category: PackageCategory
    eligible_for_removal: bool
    reinstall_hint: str
    dependencies: str


class BloatwareManager:
    def __init__(self, adapter: SystemAdapter) -> None:
        self.adapter = adapter

    def _classify(self, name: str) -> tuple[PackageCategory, str, str, str]:
        for prefix in PROTECTED_PREFIXES:
            if name.startswith(prefix) or "WebView2" in name:
                return (
                    PackageCategory.PROTECTED,
                    name,
                    "Protected system/runtime/Store/gaming component",
                    "System Component",
                )
        if name in KNOWN_PACKAGES:
            meta = KNOWN_PACKAGES[name]
            return meta.category, meta.display_name, meta.reinstall_hint, meta.dependencies
        return PackageCategory.ADVANCED, name, "Microsoft Store / winget", "Verify before removing"

    def scan_packages(self, all_users: bool = False) -> tuple[bool, list[InstalledPackageInfo], str]:
        if not self.adapter.is_windows:
            return False, [], "Appx scanning requires Windows."
        ps_cmd = (
            "Get-AppxPackage"
            + (" -AllUsers" if all_users else "")
            + " | Select-Object Name,PackageFullName,Publisher,Version | ConvertTo-Json -Compress"
        )
        res = self.adapter.run_command(
            ["powershell", "-NoProfile", "-NonInteractive", "-Command", ps_cmd],
            timeout=30,
        )
        if res.returncode != 0:
            return False, [], res.stderr.strip() or "Failed to query Appx packages."

        raw_text = res.stdout.strip()
        if not raw_text:
            return True, [], ""
        try:
            parsed = json.loads(raw_text)
            if isinstance(parsed, dict):
                parsed = [parsed]
        except json.JSONDecodeError as exc:
            return False, [], f"Failed to parse package list: {exc}"

        items: list[InstalledPackageInfo] = []
        for entry in parsed:
            name = str(entry.get("Name", "")).strip()
            full_name = str(entry.get("PackageFullName", "")).strip()
            if not name or not full_name:
                continue
            cat, disp, hint, deps = self._classify(name)
            items.append(
                InstalledPackageInfo(
                    name=name,
                    display_name=disp,
                    package_full_name=full_name,
                    publisher=str(entry.get("Publisher", "Unknown")),
                    version=str(entry.get("Version", "Unknown")),
                    scope="AllUsers" if all_users else "CurrentUser",
                    category=cat,
                    eligible_for_removal=cat in (PackageCategory.OPTIONAL, PackageCategory.ADVANCED),
                    reinstall_hint=hint,
                    dependencies=deps,
                )
            )
        items.sort(key=lambda x: (x.category != PackageCategory.OPTIONAL, x.display_name.lower()))
        return True, items, ""

    def remove_package(
        self,
        package_full_name: str,
        package_name: str,
        all_users: bool = False,
        all_users_confirmed: bool = False,
    ) -> OperationResult:
        cat, _, _, _ = self._classify(package_name)
        if cat == PackageCategory.PROTECTED:
            return OperationResult(
                False,
                OperationType.REMOVE_APPX_USER.value,
                f"Blocked: '{package_name}' is a protected Windows/runtime/security/gaming component.",
                exit_code=5,
            )
        if all_users and not all_users_confirmed:
            return OperationResult(
                False,
                OperationType.REMOVE_APPX_ALL_USERS.value,
                "All-users removal requires explicit separate confirmation.",
                cancelled=True,
                exit_code=-2,
            )
        if all_users and not self.adapter.is_admin():
            return OperationResult(
                False,
                OperationType.REMOVE_APPX_ALL_USERS.value,
                "Administrator privileges required for All-Users package removal.",
                requires_elevation=True,
                exit_code=5,
            )

        # Exact package identity only (never wildcard matching)
        safe_full = package_full_name.replace("'", "''")
        ps = f"Remove-AppxPackage -Package '{safe_full}'" + (" -AllUsers" if all_users else "")
        res = self.adapter.run_command(
            ["powershell", "-NoProfile", "-NonInteractive", "-Command", ps], timeout=60
        )
        if res.returncode != 0:
            return OperationResult(
                False,
                OperationType.REMOVE_APPX_ALL_USERS.value
                if all_users
                else OperationType.REMOVE_APPX_USER.value,
                res.stderr.strip() or res.stdout.strip() or f"Removal failed for {package_name}",
                verified=False,
                exit_code=res.returncode,
            )

        # Rescan and verify package is actually gone
        ok_scan, remaining, _ = self.scan_packages(all_users=all_users)
        still_present = ok_scan and any(p.package_full_name == package_full_name for p in remaining)
        if still_present:
            return OperationResult(
                False,
                OperationType.REMOVE_APPX_USER.value,
                f"Package '{package_name}' still detected after removal command.",
                verified=False,
                exit_code=1,
            )
        return OperationResult(
            True,
            OperationType.REMOVE_APPX_ALL_USERS.value if all_users else OperationType.REMOVE_APPX_USER.value,
            f"Removed and verified: {package_name}",
            verified=True,
        )
