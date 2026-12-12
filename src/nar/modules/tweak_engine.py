"""Shared policy-aware tweak inspection, application, and verification engine."""

from __future__ import annotations

from nar.core.compatibility import WindowsEnvironment, is_build_supported
from nar.core.models import (
    FeatureStatus,
    OperationResult,
    PrivilegeLevel,
    TweakDefinition,
    TweakRuntimeState,
)
from nar.core.system_adapter import SystemAdapter
from nar.recovery.engine import BackupRecoveryEngine


class TweakEngine:
    def __init__(
        self,
        adapter: SystemAdapter,
        recovery: BackupRecoveryEngine,
        env: WindowsEnvironment,
    ) -> None:
        self.adapter = adapter
        self.recovery = recovery
        self.env = env

    def inspect_tweak(self, tweak: TweakDefinition) -> TweakRuntimeState:
        if self.env.is_windows and not is_build_supported(self.env, tweak.min_build):
            return TweakRuntimeState(
                tweak_id=tweak.id,
                status=FeatureStatus.UNSUPPORTED,
                current_value_label="Unsupported",
                proposed_value_label="N/A",
                can_modify=False,
                reason=f"Requires Windows build {tweak.min_build}+ (current: {self.env.build_number})",
            )

        # Check GPO/MDM policy override if defined
        if tweak.policy_hive_path:
            hive, path, name = tweak.policy_hive_path
            existed, val, _ = self.adapter.reg_read(hive, path, name)
            if existed and hive == "HKLM" and tweak.privilege == PrivilegeLevel.STANDARD:
                return TweakRuntimeState(
                    tweak_id=tweak.id,
                    status=FeatureStatus.MANAGED_BY_ORG,
                    current_value_label=f"Policy={val}",
                    proposed_value_label="Managed",
                    can_modify=False,
                    reason="Controlled by machine/organization policy",
                )

        if not tweak.registry_ops:
            return TweakRuntimeState(
                tweak_id=tweak.id,
                status=FeatureStatus.UNKNOWN,
                current_value_label="Unknown",
                proposed_value_label="Optimized",
                can_modify=True,
            )

        matches_optimized = True
        current_parts: list[str] = []
        proposed_parts: list[str] = []
        for op in tweak.registry_ops:
            existed, val, _ = self.adapter.reg_read(op.hive, op.path, op.name, op.view)
            cur_val = val if existed else op.default_value
            current_parts.append(f"{op.name}={cur_val}")
            proposed_parts.append(f"{op.name}={op.optimized_value}")
            if str(cur_val) != str(op.optimized_value):
                matches_optimized = False

        status = FeatureStatus.ENABLED if matches_optimized else FeatureStatus.DISABLED
        # Note: for AI features where optimized = disabled, module interprets semantic state
        return TweakRuntimeState(
            tweak_id=tweak.id,
            status=status,
            current_value_label=", ".join(current_parts[:2]),
            proposed_value_label=", ".join(proposed_parts[:2]),
            can_modify=True,
        )

    def apply_tweak(
        self, tweak: TweakDefinition, optimize: bool = True, create_backup: bool = True
    ) -> OperationResult:
        if not self.adapter.is_windows:
            return OperationResult(
                success=False,
                operation_id=f"tweak:{tweak.id}",
                message="Windows registry is unavailable on non-Windows host.",
                exit_code=-1,
            )

        if tweak.privilege == PrivilegeLevel.ADMIN and not self.adapter.is_admin():
            return OperationResult(
                success=False,
                operation_id=f"tweak:{tweak.id}",
                message="Administrator privileges required for this setting.",
                requires_elevation=True,
                exit_code=5,
            )

        tx = None
        if create_backup:
            tx = self.recovery.begin_transaction(
                module=tweak.module,
                description=f"{'Apply' if optimize else 'Restore'} {tweak.id}",
                registry_specs=tweak.registry_ops,
                service_names=[tweak.service_name] if tweak.service_name else None,
            )

        errors: list[str] = []
        for op in tweak.registry_ops:
            if optimize:
                ok, err = self.adapter.reg_write(
                    op.hive, op.path, op.name, op.optimized_value, op.value_type, op.view
                )
            else:
                if op.delete_on_default:
                    ok, err = self.adapter.reg_delete_value(op.hive, op.path, op.name, op.view)
                else:
                    ok, err = self.adapter.reg_write(
                        op.hive, op.path, op.name, op.default_value, op.value_type, op.view
                    )
            if not ok:
                errors.append(f"{op.hive}\\{op.path}\\{op.name}: {err}")

        if not errors and tweak.service_name and tweak.service_optimized_start is not None:
            mode = "disabled" if (optimize and tweak.service_optimized_start == 4) else "demand"
            ok, err = self.adapter.set_service_start(tweak.service_name, mode)
            if not ok:
                errors.append(f"Service {tweak.service_name}: {err}")

        if errors:
            if tx:
                self.recovery.mark_interrupted(tx)
                self.recovery.restore_transaction(tx.transaction_id)
            return OperationResult(
                success=False,
                operation_id=f"tweak:{tweak.id}",
                message="; ".join(errors),
                verified=False,
                transaction_id=tx.transaction_id if tx else None,
                exit_code=1,
            )

        # Post-execution verification
        verified = True
        for op in tweak.registry_ops:
            existed, val, _ = self.adapter.reg_read(op.hive, op.path, op.name, op.view)
            if optimize:
                if not existed or str(val) != str(op.optimized_value):
                    verified = False
            else:
                if (
                    op.delete_on_default
                    and existed
                    or not op.delete_on_default
                    and str(val) != str(op.default_value)
                ):
                    verified = False

        if tx:
            self.recovery.commit_transaction(tx)

        return OperationResult(
            success=verified,
            operation_id=f"tweak:{tweak.id}",
            message="Applied and verified."
            if verified
            else "Write succeeded but post-check verification mismatched.",
            verified=verified,
            requires_restart=tweak.restart_required,
            transaction_id=tx.transaction_id if tx else None,
        )
