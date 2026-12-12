"""Safe System Cleaner with symlink/junction protection and actual reclaimed byte reporting."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from nar.core.models import OperationResult
from nar.core.operation_registry import OperationType
from nar.core.system_adapter import SystemAdapter


@dataclass
class CleanCategoryEstimate:
    id: str
    title: str
    description: str
    paths: list[Path]
    file_count: int
    total_bytes: int
    requires_admin: bool = False


FORBIDDEN_ROOT_PARTS = {
    "documents",
    "downloads",
    "pictures",
    "music",
    "videos",
    "desktop",
    "prefetch",
    "softwaredistribution",
    "system32",
    "syswow64",
}


def is_safe_clean_path(target: Path, allowed_roots: list[Path]) -> bool:
    """Prevent path traversal, symlinks/junctions, and accidental personal/system directory deletion."""
    try:
        if target.is_symlink() or any(
            p.exists() and getattr(p.lstat(), "st_file_attributes", 0) & 1024
            for p in [target, *target.parents]
        ):
            return False
        resolved = target.resolve(strict=False)
        low_parts = {p.lower() for p in resolved.parts}
        if FORBIDDEN_ROOT_PARTS.intersection(low_parts):
            return False
        for root in allowed_roots:
            try:
                resolved.relative_to(root.resolve(strict=False))
                return True
            except ValueError:
                continue
        return False
    except OSError:
        return False


class SystemCleaner:
    def __init__(self, adapter: SystemAdapter) -> None:
        self.adapter = adapter

    def _get_categories(self) -> list[tuple[str, str, str, list[Path], bool]]:
        local_app = Path(os.environ.get("LOCALAPPDATA", Path.home() / ".cache"))
        user_temp = Path(os.environ.get("TEMP", local_app / "Temp" if os.name == "nt" else "/tmp"))
        cats: list[tuple[str, str, str, list[Path], bool]] = [
            ("user_temp", "User Temporary Files", "Safe temporary files in %TEMP%.", [user_temp], False),
            (
                "thumb_cache",
                "Thumbnail Cache",
                "Windows Explorer thumbnail cache databases.",
                [local_app / "Microsoft" / "Windows" / "Explorer"],
                False,
            ),
            (
                "crash_dumps",
                "User Crash Dumps",
                "Local application crash dump files.",
                [local_app / "CrashDumps"],
                False,
            ),
        ]
        if os.name == "nt":
            win_dir = Path(os.environ.get("WINDIR", r"C:\Windows"))
            cats.append(
                (
                    "win_temp",
                    "Windows Temp Folder",
                    "System-wide temporary files in C:\\Windows\\Temp.",
                    [win_dir / "Temp"],
                    True,
                )
            )
            cats.append(
                (
                    "edge_cache",
                    "Edge Cache (Optional)",
                    "Microsoft Edge HTTP cache only (preserves profiles & passwords).",
                    [local_app / "Microsoft" / "Edge" / "User Data" / "Default" / "Cache"],
                    False,
                )
            )
        return cats

    def scan(self) -> list[CleanCategoryEstimate]:
        results: list[CleanCategoryEstimate] = []
        for cid, title, desc, paths, req_admin in self._get_categories():
            fcount = 0
            total = 0
            for root in paths:
                if not root.exists() or root.is_symlink():
                    continue
                for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
                    # Skip symlinks/junctions
                    dirnames[:] = [d for d in dirnames if not (Path(dirpath) / d).is_symlink()]
                    for fname in filenames:
                        fp = Path(dirpath) / fname
                        if cid == "thumb_cache" and not fname.lower().startswith("thumbcache_"):
                            continue
                        if not is_safe_clean_path(fp, paths):
                            continue
                        try:
                            st = fp.stat()
                            fcount += 1
                            total += st.st_size
                        except OSError:
                            continue
            results.append(CleanCategoryEstimate(cid, title, desc, paths, fcount, total, req_admin))
        return results

    def clean_categories(self, category_ids: list[str]) -> OperationResult:
        estimates = {c.id: c for c in self.scan()}
        reclaimed = 0
        deleted_files = 0
        skipped_locked = 0

        for cid in category_ids:
            cat = estimates.get(cid)
            if not cat:
                continue
            for root in cat.paths:
                if not root.exists() or root.is_symlink():
                    continue
                for dirpath, dirnames, filenames in os.walk(root, topdown=True, followlinks=False):
                    dirnames[:] = [d for d in dirnames if not (Path(dirpath) / d).is_symlink()]
                    for fname in filenames:
                        fp = Path(dirpath) / fname
                        if cid == "thumb_cache" and not fname.lower().startswith("thumbcache_"):
                            continue
                        if not is_safe_clean_path(fp, cat.paths):
                            continue
                        try:
                            size = fp.stat().st_size
                            fp.unlink()
                            reclaimed += size
                            deleted_files += 1
                        except OSError:
                            skipped_locked += 1

        mb = reclaimed / (1024 * 1024)
        return OperationResult(
            success=True,
            operation_id=OperationType.CLEAN_CATEGORY.value,
            message=f"Reclaimed {mb:.2f} MB across {deleted_files} files ({skipped_locked} locked skipped).",
            verified=True,
            details={
                "reclaimed_bytes": reclaimed,
                "deleted_files": deleted_files,
                "skipped_locked": skipped_locked,
            },
        )
