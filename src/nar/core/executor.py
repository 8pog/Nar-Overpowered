"""Centralized command execution, logging, verification, and concurrency lock."""

from __future__ import annotations

import logging
import threading
from datetime import UTC, datetime
from pathlib import Path

from nar.core.models import OperationResult
from nar.core.paths import get_logs_dir
from nar.core.system_adapter import SubprocessOutcome, SystemAdapter


def setup_logger(log_dir: Path | None = None) -> logging.Logger:
    logger = logging.getLogger("nar")
    if logger.handlers:
        return logger
    logger.setLevel(logging.INFO)
    target_dir = log_dir or get_logs_dir()
    target_dir.mkdir(parents=True, exist_ok=True)
    log_file = target_dir / f"nar-{datetime.now(UTC).strftime('%Y-%m-%d')}.log"
    fh = logging.FileHandler(log_file, encoding="utf-8")
    fh.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(name)s: %(message)s"))
    logger.addHandler(fh)
    return logger


class CommandExecutor:
    """Thread-safe execution engine with timeout, exit-code validation, and operation locking."""

    def __init__(self, adapter: SystemAdapter, logger: logging.Logger | None = None) -> None:
        self.adapter = adapter
        self.logger = logger or setup_logger()
        self._op_lock = threading.Lock()
        self._cancel_event = threading.Event()

    def request_cancel(self) -> None:
        self._cancel_event.set()

    def clear_cancel(self) -> None:
        self._cancel_event.clear()

    def is_cancelled(self) -> bool:
        return self._cancel_event.is_set()

    def run_checked(self, operation_id: str, args: list[str], timeout: int = 30) -> OperationResult:
        if not args or not isinstance(args, list):
            return OperationResult(False, operation_id, "Invalid empty command arguments", exit_code=-1)
        if self._cancel_event.is_set():
            return OperationResult(
                False, operation_id, "Operation cancelled by user", cancelled=True, exit_code=-2
            )

        with self._op_lock:
            self.logger.info("Executing [%s]: %s", operation_id, args)
            outcome: SubprocessOutcome = self.adapter.run_command(args, timeout=timeout)
            ok = outcome.returncode == 0 and not outcome.timed_out
            if not ok:
                self.logger.warning(
                    "Operation [%s] failed (rc=%s, timeout=%s): %s",
                    operation_id,
                    outcome.returncode,
                    outcome.timed_out,
                    outcome.stderr.strip(),
                )
            else:
                self.logger.info("Operation [%s] exited 0", operation_id)
            return OperationResult(
                success=ok,
                operation_id=operation_id,
                message="Completed"
                if ok
                else (outcome.stderr.strip() or f"Command exited with code {outcome.returncode}"),
                verified=ok,
                exit_code=outcome.returncode,
                stdout=outcome.stdout,
                stderr=outcome.stderr,
            )
