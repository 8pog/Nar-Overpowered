"""Bilingual English (LTR) & Arabic (RTL) localization engine."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


class Translator:
    def __init__(self, lang: str = "en") -> None:
        self._dir = Path(__file__).resolve().parent
        self._data: dict[str, dict[str, Any]] = {}
        self.lang = lang if lang in ("en", "ar") else "en"
        self._load_all()

    def _load_all(self) -> None:
        for code in ("en", "ar"):
            p = self._dir / f"{code}.json"
            if p.exists():
                self._data[code] = json.loads(p.read_text(encoding="utf-8"))
            else:
                self._data[code] = {}

    def set_language(self, lang: str) -> None:
        if lang in ("en", "ar"):
            self.lang = lang

    @property
    def is_rtl(self) -> bool:
        return self.lang == "ar"

    def t(self, key: str, **kwargs: Any) -> str:
        cur: Any = self._data.get(self.lang, {})
        for part in key.split("."):
            if isinstance(cur, dict) and part in cur:
                cur = cur[part]
            else:
                cur = None
                break
        if cur is None:
            # Fallback to English
            cur = self._data.get("en", {})
            for part in key.split("."):
                if isinstance(cur, dict) and part in cur:
                    cur = cur[part]
                else:
                    return key
        text = str(cur)
        if kwargs:
            try:
                return text.format(**kwargs)
            except Exception:
                return text
        return text
