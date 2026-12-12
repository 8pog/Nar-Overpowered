"""Windows AI & Privacy Control Center (replaces unverified ai_manager.py)."""

from __future__ import annotations

from nar.core.models import (
    FeatureStatus,
    PrivilegeLevel,
    RegistrySpec,
    RiskLevel,
    TweakDefinition,
    TweakRuntimeState,
)
from nar.modules.tweak_engine import TweakEngine


def get_ai_controls() -> list[TweakDefinition]:
    """Documented Microsoft policy controls for Windows AI features (accessibility kept separate)."""
    return [
        TweakDefinition(
            id="ai_windows_copilot",
            module="ai_manager",
            category="core_ai",
            title_key="Windows Copilot",
            desc_key="Turns off Windows Copilot via documented Group Policy (TurnOffWindowsCopilot).",
            benefit_key="Removes Copilot shell integration and background web host.",
            disadvantage_key="Copilot sidebar and shortcut are disabled.",
            justification="Microsoft Policy CSP / ADMX: TurnOffWindowsCopilot",
            supported_builds="Windows 11 23H2+ (22631+)",
            privilege=PrivilegeLevel.ADMIN,
            restart_required=True,
            risk=RiskLevel.LOW,
            reversible=True,
            min_build=22621,
            policy_hive_path=(
                "HKLM",
                r"SOFTWARE\Policies\Microsoft\Windows\WindowsCopilot",
                "TurnOffWindowsCopilot",
            ),
            registry_ops=[
                RegistrySpec(
                    "HKCU",
                    r"Software\Policies\Microsoft\Windows\WindowsCopilot",
                    "TurnOffWindowsCopilot",
                    "REG_DWORD",
                    1,
                    0,
                    delete_on_default=True,
                ),
                RegistrySpec(
                    "HKLM",
                    r"SOFTWARE\Policies\Microsoft\Windows\WindowsCopilot",
                    "TurnOffWindowsCopilot",
                    "REG_DWORD",
                    1,
                    0,
                    delete_on_default=True,
                ),
            ],
        ),
        TweakDefinition(
            id="ai_windows_recall",
            module="ai_manager",
            category="core_ai",
            title_key="Windows Recall (Snapshots / AI Data Analysis)",
            desc_key="Disables Windows Recall snapshot capture and AI data analysis via documented WindowsAI policy.",
            benefit_key="Prevents periodic desktop snapshot capture and local indexing.",
            disadvantage_key="Recall timeline search is unavailable (Copilot+ PCs).",
            justification="Microsoft WindowsAI Policy: DisableAIDataAnalysis = 1",
            supported_builds="Windows 11 24H2+ (26100+) on Copilot+ hardware",
            privilege=PrivilegeLevel.ADMIN,
            restart_required=True,
            risk=RiskLevel.SAFE,
            reversible=True,
            min_build=26100,
            policy_hive_path=(
                "HKLM",
                r"SOFTWARE\Policies\Microsoft\Windows\WindowsAI",
                "DisableAIDataAnalysis",
            ),
            registry_ops=[
                RegistrySpec(
                    "HKLM",
                    r"SOFTWARE\Policies\Microsoft\Windows\WindowsAI",
                    "DisableAIDataAnalysis",
                    "REG_DWORD",
                    1,
                    0,
                    delete_on_default=True,
                ),
            ],
        ),
        TweakDefinition(
            id="ai_edge_copilot",
            module="ai_manager",
            category="apps_ai",
            title_key="Microsoft Edge Copilot & Sidebar",
            desc_key="Disables the Edge Hubs/Copilot sidebar via Microsoft Edge Enterprise policy.",
            benefit_key="Cleans Edge toolbar and stops sidebar AI pre-loading.",
            disadvantage_key="Hides Edge sidebar tools.",
            justification="Microsoft Edge Policy: HubsSidebarEnabled = 0",
            supported_builds="Windows 10 / Windows 11",
            privilege=PrivilegeLevel.ADMIN,
            restart_required=False,
            risk=RiskLevel.SAFE,
            reversible=True,
            policy_hive_path=("HKLM", r"SOFTWARE\Policies\Microsoft\Edge", "HubsSidebarEnabled"),
            registry_ops=[
                RegistrySpec(
                    "HKLM",
                    r"SOFTWARE\Policies\Microsoft\Edge",
                    "HubsSidebarEnabled",
                    "REG_DWORD",
                    0,
                    1,
                    delete_on_default=True,
                ),
            ],
        ),
        TweakDefinition(
            id="ai_bing_search_box",
            module="ai_manager",
            category="search_ai",
            title_key="Windows Search Web & AI Suggestions",
            desc_key="Disables web/Bing-powered suggestions in the Windows Start search box.",
            benefit_key="Keeps Start search local, faster, and private.",
            disadvantage_key="Web results no longer appear inside Start menu search.",
            justification="Microsoft Explorer Policy: DisableSearchBoxSuggestions = 1",
            supported_builds="Windows 10 / Windows 11",
            privilege=PrivilegeLevel.STANDARD,
            restart_required=True,
            risk=RiskLevel.SAFE,
            reversible=True,
            registry_ops=[
                RegistrySpec(
                    "HKCU",
                    r"Software\Policies\Microsoft\Windows\Explorer",
                    "DisableSearchBoxSuggestions",
                    "REG_DWORD",
                    1,
                    0,
                    delete_on_default=True,
                ),
            ],
        ),
        TweakDefinition(
            id="ai_input_personalization",
            module="ai_manager",
            category="privacy_ai",
            title_key="Inking & Typing Personalization",
            desc_key="Disables local typing/inking harvesting used for predictive text suggestions.",
            benefit_key="Stops collection of personal typing/inking dictionary data.",
            disadvantage_key="Reduces personalized autocorrect/prediction accuracy.",
            justification="Windows Input Privacy: HKCU\\Software\\Microsoft\\Input\\TIPC\\Enabled = 0",
            supported_builds="Windows 10 / Windows 11",
            privilege=PrivilegeLevel.STANDARD,
            restart_required=False,
            risk=RiskLevel.SAFE,
            reversible=True,
            registry_ops=[
                RegistrySpec("HKCU", r"Software\Microsoft\Input\TIPC", "Enabled", "REG_DWORD", 0, 1),
            ],
        ),
        TweakDefinition(
            id="ai_office_copilot_policy",
            module="ai_manager",
            category="apps_ai",
            title_key="Microsoft 365 / Office Connected AI Experiences",
            desc_key="Controls Microsoft 365 connected experiences analyzing content via documented Office policy.",
            benefit_key="Prevents Office apps from sending document context to cloud AI features.",
            disadvantage_key="Disables cloud-assisted Office design/smart lookup features.",
            justification="Microsoft Office Policy: disconnectedstate / TurnOffCopilot",
            supported_builds="Windows 10 / Windows 11 (Microsoft 365)",
            privilege=PrivilegeLevel.STANDARD,
            restart_required=False,
            risk=RiskLevel.LOW,
            reversible=True,
            registry_ops=[
                RegistrySpec(
                    "HKCU",
                    r"Software\Policies\Microsoft\Office\16.0\Common\Privacy",
                    "controllerconnectedservicesenabled",
                    "REG_DWORD",
                    2,
                    1,
                    delete_on_default=True,
                ),
            ],
        ),
        TweakDefinition(
            id="ai_voice_access_protected",
            module="ai_manager",
            category="accessibility",
            title_key="Windows Voice Access (Accessibility — Protected)",
            desc_key="Assistive hands-free voice control. Kept enabled by default and excluded from bulk AI disabling.",
            benefit_key="Essential accessibility tool for hands-free navigation.",
            disadvantage_key="Disabling removes voice dictation & control.",
            justification="Windows Accessibility Setting (Protected from bulk disable)",
            supported_builds="Windows 11 22H2+ (22621+)",
            privilege=PrivilegeLevel.STANDARD,
            restart_required=False,
            risk=RiskLevel.PROTECTED,
            reversible=True,
            min_build=22621,
            is_accessibility=True,
            registry_ops=[
                RegistrySpec(
                    "HKCU",
                    r"Software\Microsoft\Speech_OneCore\Settings\VoiceAccess",
                    "Enabled",
                    "REG_DWORD",
                    0,
                    1,
                    delete_on_default=True,
                ),
            ],
        ),
    ]


class AIManager:
    def __init__(self, engine: TweakEngine) -> None:
        self.engine = engine
        self.controls = {c.id: c for c in get_ai_controls()}

    def inspect(self, control_id: str) -> TweakRuntimeState:
        ctrl = self.controls[control_id]
        state = self.engine.inspect_tweak(ctrl)
        # In AI Manager, "optimized_value" means AI feature is turned OFF (Disabled)
        if state.status == FeatureStatus.ENABLED:
            state.status = FeatureStatus.DISABLED
        elif state.status == FeatureStatus.DISABLED:
            state.status = FeatureStatus.ENABLED
        return state
