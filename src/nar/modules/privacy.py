"""Privacy & Security Center (separates privacy controls from read-only security posture)."""

from __future__ import annotations

from dataclasses import dataclass

from nar.core.models import PrivilegeLevel, RegistrySpec, RiskLevel, TweakDefinition
from nar.core.system_adapter import SystemAdapter


@dataclass
class SecurityPostureItem:
    id: str
    title: str
    status: str
    healthy: bool | None
    detail: str


def get_privacy_tweaks() -> list[TweakDefinition]:
    return [
        TweakDefinition(
            id="priv_advertising_id",
            module="privacy",
            category="privacy",
            title_key="Advertising ID Personalization",
            desc_key="Disables Windows Advertising ID tracking across Store/UWP apps.",
            benefit_key="Prevents cross-app ad profiling.",
            disadvantage_key="Ads in Store apps become non-personalized.",
            justification="Windows AdvertisingInfo: Enabled = 0",
            supported_builds="Windows 10 / Windows 11",
            privilege=PrivilegeLevel.STANDARD,
            restart_required=False,
            risk=RiskLevel.SAFE,
            reversible=True,
            registry_ops=[
                RegistrySpec(
                    "HKCU",
                    r"Software\Microsoft\Windows\CurrentVersion\AdvertisingInfo",
                    "Enabled",
                    "REG_DWORD",
                    0,
                    1,
                ),
            ],
        ),
        TweakDefinition(
            id="priv_diagnostic_data",
            module="privacy",
            category="privacy",
            title_key="Optional Diagnostic Data (Telemetry)",
            desc_key="Limits Windows diagnostic telemetry to minimum/required level via policy.",
            benefit_key="Reduces background diagnostic data uploads.",
            disadvantage_key="Windows Insider Program requires full diagnostics.",
            justification="Microsoft DataCollection Policy: AllowTelemetry = 0",
            supported_builds="Windows 10 / Windows 11",
            privilege=PrivilegeLevel.ADMIN,
            restart_required=False,
            risk=RiskLevel.LOW,
            reversible=True,
            registry_ops=[
                RegistrySpec(
                    "HKLM",
                    r"SOFTWARE\Policies\Microsoft\Windows\DataCollection",
                    "AllowTelemetry",
                    "REG_DWORD",
                    0,
                    1,
                    delete_on_default=True,
                ),
            ],
        ),
        TweakDefinition(
            id="priv_activity_history",
            module="privacy",
            category="privacy",
            title_key="Activity History & Cloud Sync",
            desc_key="Disables publishing and uploading local user activity history to Microsoft.",
            benefit_key="Keeps app/file activity local.",
            disadvantage_key="Cross-device timeline sync is disabled.",
            justification="Windows System Policy: PublishUserActivities=0, UploadUserActivities=0",
            supported_builds="Windows 10 / Windows 11",
            privilege=PrivilegeLevel.ADMIN,
            restart_required=False,
            risk=RiskLevel.SAFE,
            reversible=True,
            registry_ops=[
                RegistrySpec(
                    "HKLM",
                    r"SOFTWARE\Policies\Microsoft\Windows\System",
                    "PublishUserActivities",
                    "REG_DWORD",
                    0,
                    1,
                    delete_on_default=True,
                ),
                RegistrySpec(
                    "HKLM",
                    r"SOFTWARE\Policies\Microsoft\Windows\System",
                    "UploadUserActivities",
                    "REG_DWORD",
                    0,
                    1,
                    delete_on_default=True,
                ),
            ],
        ),
        TweakDefinition(
            id="priv_tailored_experiences",
            module="privacy",
            category="privacy",
            title_key="Tailored Experiences",
            desc_key="Stops Windows from using diagnostic data for personalized tips and offers.",
            benefit_key="Reduces promotional Windows tips and suggestions.",
            disadvantage_key="None.",
            justification="Windows CloudContent: DisableTailoredExperiencesWithDiagnosticData = 1",
            supported_builds="Windows 10 / Windows 11",
            privilege=PrivilegeLevel.STANDARD,
            restart_required=False,
            risk=RiskLevel.SAFE,
            reversible=True,
            registry_ops=[
                RegistrySpec(
                    "HKCU",
                    r"Software\Microsoft\Windows\CurrentVersion\Privacy",
                    "TailoredExperiencesWithDiagnosticDataEnabled",
                    "REG_DWORD",
                    0,
                    1,
                ),
            ],
        ),
    ]


class PrivacySecurityManager:
    def __init__(self, adapter: SystemAdapter) -> None:
        self.adapter = adapter

    def inspect_security_posture(self) -> list[SecurityPostureItem]:
        """Read-only security checks. Never disables Defender, Firewall, UAC, Secure Boot, or TPM."""
        if not self.adapter.is_windows:
            return [
                SecurityPostureItem(
                    "uac",
                    "User Account Control (UAC)",
                    "Unavailable (Non-Windows)",
                    None,
                    "Checked via HKLM\\...\\Policies\\System",
                ),
                SecurityPostureItem(
                    "defender",
                    "Microsoft Defender Antivirus",
                    "Unavailable (Non-Windows)",
                    None,
                    "Checked via WinDefend service",
                ),
                SecurityPostureItem(
                    "firewall",
                    "Windows Defender Firewall",
                    "Unavailable (Non-Windows)",
                    None,
                    "Checked via mpssvc service",
                ),
            ]

        existed, uac_val, _ = self.adapter.reg_read(
            "HKLM", r"SOFTWARE\Microsoft\Windows\CurrentVersion\Policies\System", "EnableLUA"
        )
        uac_ok = (not existed) or (int(uac_val) == 1)

        existed_prompt, prompt_val, _ = self.adapter.reg_read(
            "HKLM", r"SOFTWARE\Microsoft\Windows\CurrentVersion\Policies\System", "ConsentPromptBehaviorAdmin"
        )
        prompt_ok = (not existed_prompt) or (int(prompt_val) >= 2)

        def_info = self.adapter.get_service_info("WinDefend")
        fw_info = self.adapter.get_service_info("mpssvc")

        return [
            SecurityPostureItem(
                "uac",
                "User Account Control (UAC)",
                "Active (Protected)" if (uac_ok and prompt_ok) else "Weakened (Consent Disabled)",
                uac_ok and prompt_ok,
                "NAR OVERPOWERED V2.0 never suppresses UAC prompts.",
            ),
            SecurityPostureItem(
                "defender",
                "Microsoft Defender Antivirus",
                def_info["state"] if def_info else "Unavailable",
                def_info is not None and def_info["state"] == "RUNNING",
                "Real-time antivirus protection.",
            ),
            SecurityPostureItem(
                "firewall",
                "Windows Defender Firewall",
                fw_info["state"] if fw_info else "Unavailable",
                fw_info is not None and fw_info["state"] == "RUNNING",
                "Inbound/outbound network protection.",
            ),
        ]
