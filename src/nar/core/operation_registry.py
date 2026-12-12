"""Allowlisted typed operation definitions — prevents arbitrary command execution."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class OperationType(str, Enum):
    APPLY_TWEAK = "apply_tweak"
    RESTORE_TWEAK = "restore_tweak"
    SET_POWER_PLAN = "set_power_plan"
    REMOVE_APPX_USER = "remove_appx_user"
    REMOVE_APPX_ALL_USERS = "remove_appx_all_users"
    SET_SERVICE_CONFIG = "set_service_config"
    CLEAN_CATEGORY = "clean_category"
    RESTART_EXPLORER = "restart_explorer"
    ROLLBACK_TRANSACTION = "rollback_transaction"
    GAMING_SESSION_START = "gaming_session_start"
    GAMING_SESSION_END = "gaming_session_end"


@dataclass(frozen=True)
class AllowlistedOperation:
    op_type: OperationType
    requires_admin: bool
    description: str


OPERATION_ALLOWLIST: dict[OperationType, AllowlistedOperation] = {
    OperationType.APPLY_TWEAK: AllowlistedOperation(
        OperationType.APPLY_TWEAK, False, "Apply allowlisted tweak"
    ),
    OperationType.RESTORE_TWEAK: AllowlistedOperation(
        OperationType.RESTORE_TWEAK, False, "Restore allowlisted tweak"
    ),
    OperationType.SET_POWER_PLAN: AllowlistedOperation(
        OperationType.SET_POWER_PLAN, False, "Switch active Windows power plan"
    ),
    OperationType.REMOVE_APPX_USER: AllowlistedOperation(
        OperationType.REMOVE_APPX_USER, False, "Remove Appx package for current user"
    ),
    OperationType.REMOVE_APPX_ALL_USERS: AllowlistedOperation(
        OperationType.REMOVE_APPX_ALL_USERS, True, "Remove Appx package for all users"
    ),
    OperationType.SET_SERVICE_CONFIG: AllowlistedOperation(
        OperationType.SET_SERVICE_CONFIG, True, "Configure supported optional service"
    ),
    OperationType.CLEAN_CATEGORY: AllowlistedOperation(
        OperationType.CLEAN_CATEGORY, False, "Clean safe temporary/cache files"
    ),
    OperationType.RESTART_EXPLORER: AllowlistedOperation(
        OperationType.RESTART_EXPLORER, False, "Restart Windows Explorer shell"
    ),
    OperationType.ROLLBACK_TRANSACTION: AllowlistedOperation(
        OperationType.ROLLBACK_TRANSACTION, False, "Rollback backup transaction"
    ),
    OperationType.GAMING_SESSION_START: AllowlistedOperation(
        OperationType.GAMING_SESSION_START, False, "Start Gaming Mode session"
    ),
    OperationType.GAMING_SESSION_END: AllowlistedOperation(
        OperationType.GAMING_SESSION_END, False, "Restore post-Gaming Mode state"
    ),
}


def is_operation_allowed(op_name: str) -> bool:
    try:
        OperationType(op_name)
        return True
    except ValueError:
        return False
