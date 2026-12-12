"""Secure HTTPS GitHub release checker with untrusted-metadata validation & offline resilience."""

from __future__ import annotations

import json
import urllib.request
from dataclasses import dataclass
from urllib.parse import urlparse

from nar import __version__

GITHUB_RELEASES_API = "https://api.github.com/repos/8pog/Nar-Overpowered/releases/latest"
GITHUB_RELEASES_PAGE = "https://github.com/8pog/Nar-Overpowered/releases"
ALLOWED_HOSTS = {"api.github.com", "github.com", "objects.githubusercontent.com"}


@dataclass
class UpdateCheckResult:
    checked: bool
    update_available: bool
    current_version: str
    latest_version: str
    release_date: str
    release_notes: str
    release_url: str
    error: str = ""


def _parse_semver(ver: str) -> tuple[int, ...]:
    clean = ver.strip().lstrip("vV").split("-")[0]
    parts = []
    for p in clean.split("."):
        digits = "".join(c for c in p if c.isdigit())
        parts.append(int(digits) if digits else 0)
    return tuple(parts)


def is_trusted_https_url(url: str) -> bool:
    try:
        parsed = urlparse(url)
        return parsed.scheme == "https" and (parsed.hostname or "").lower() in ALLOWED_HOSTS
    except Exception:
        return False


def check_for_updates(timeout: int = 6) -> UpdateCheckResult:
    try:
        req = urllib.request.Request(
            GITHUB_RELEASES_API,
            headers={
                "Accept": "application/vnd.github+json",
                "User-Agent": "NAR-OVERPOWERED/2.0.0",
            },
        )
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            if resp.status != 200:
                return UpdateCheckResult(
                    False,
                    False,
                    __version__,
                    __version__,
                    "",
                    "",
                    GITHUB_RELEASES_PAGE,
                    f"HTTP {resp.status}",
                )
            raw = json.loads(resp.read(256 * 1024).decode("utf-8", errors="replace"))

        if not isinstance(raw, dict):
            return UpdateCheckResult(
                False,
                False,
                __version__,
                __version__,
                "",
                "",
                GITHUB_RELEASES_PAGE,
                "Malformed release metadata",
            )

        tag = str(raw.get("tag_name", __version__)).strip()[:32]
        pub = str(raw.get("published_at", ""))[:10]
        notes = str(raw.get("body", ""))[:4000]
        html_url = str(raw.get("html_url", GITHUB_RELEASES_PAGE))
        if not is_trusted_https_url(html_url):
            html_url = GITHUB_RELEASES_PAGE

        is_newer = _parse_semver(tag) > _parse_semver(__version__)
        return UpdateCheckResult(
            checked=True,
            update_available=is_newer,
            current_version=__version__,
            latest_version=tag,
            release_date=pub,
            release_notes=notes,
            release_url=html_url,
        )
    except Exception as exc:
        return UpdateCheckResult(
            checked=False,
            update_available=False,
            current_version=__version__,
            latest_version=__version__,
            release_date="",
            release_notes="",
            release_url=GITHUB_RELEASES_PAGE,
            error=f"Offline or GitHub unreachable: {exc}",
        )
