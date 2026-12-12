"""Scoped privilege management and narrowly-scoped UAC helper launcher."""

from __future__ import annotations

import json
import os
import sys
import tempfile
from pathlib import Path
from typing import Any

from nar.core.models import OperationResult
from nar.core.operation_registry import OperationType, is_operation_allowed
from nar.core.system_adapter import SystemAdapter


class PermissionManager:
    """Handles standard-user execution and on-demand UAC elevation for allowlisted operations."""

    def __init__(self, adapter: SystemAdapter) -> None:
        self.adapter = adapter

    def is_admin(self) -> bool:
        return self.adapter.is_admin()

    def ensure_or_request_elevation(
        self, operation_type: OperationType, payload: dict[str, Any]
    ) -> OperationResult:
        if not is_operation_allowed(operation_type.value):
            return OperationResult(
                success=False,
                operation_id=operation_type.value,
                message=f"Rejected unallowlisted operation: {operation_type.value}",
                exit_code=-1,
            )
        if self.is_admin():
            return OperationResult(
                success=True, operation_id=operation_type.value, message="Already elevated"
            )
        if not self.adapter.is_windows:
            return OperationResult(
                success=False,
                operation_id=operation_type.value,
                message="Elevation unavailable on non-Windows host",
                requires_elevation=True,
                exit_code=-1,
            )

        # Write typed request to a temporary JSON file (never pass arbitrary shell strings)
        req_data = {"operation": operation_type.value, "payload": payload}
        fd, req_path = tempfile.mkstemp(prefix="nar_elev_", suffix=".json")
        os.close(fd)
        Path(req_path).write_text(json.dumps(req_data), encoding="utf-8")

        try:
            import ctypes

            if getattr(sys, "frozen", False):
                exe = sys.executable
                params = f'--elevated-helper "{req_path}"'
            else:
                exe = sys.executable
                params = f'-m nar.main --elevated-helper "{req_path}"'

            rc = ctypes.windll.shell32.ShellExecuteW(None, "runas", exe, params, None, 1)
            # ShellExecuteW returns > 32 on success; <= 32 (e.g. 5 = access denied / 1223 = cancelled)
            if rc <= 32:
                return OperationResult(
                    success=False,
                    operation_id=operation_type.value,
                    message="Administrator elevation was cancelled or denied by UAC.",
                    requires_elevation=True,
                    cancelled=True,
                    exit_code=int(rc),
                )
            return OperationResult(
                success=True,
                operation_id=operation_type.value,
                message="Elevated helper launched.",
                details={"request_file": req_path},
            )
        except Exception as exc:
            return OperationResult(
                success=False,
                operation_id=operation_type.value,
                message=f"Failed to request elevation: {exc}",
                requires_elevation=True,
                exit_code=-1,
            )
