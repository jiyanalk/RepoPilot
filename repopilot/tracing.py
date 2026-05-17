"""Simple JSONL execution tracing."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any


class TraceLogger:
    """A lightweight JSONL trace logger for RepoPilot runs."""

    def __init__(self, enabled: bool = False, log_dir: str = "logs") -> None:
        self.enabled = enabled
        self.path: Path | None = None
        self._handle = None

        if not self.enabled:
            return

        directory = Path(log_dir)
        directory.mkdir(parents=True, exist_ok=True)
        filename = datetime.now().strftime("session_%Y%m%d_%H%M%S.jsonl")
        self.path = directory / filename
        self._handle = self.path.open("a", encoding="utf-8")

    def log(self, event_type: str, content: dict[str, Any] | str) -> None:
        """Append one JSONL trace event when tracing is enabled."""
        if not self.enabled or self._handle is None:
            return

        record = {
            "timestamp": datetime.now().isoformat(timespec="seconds"),
            "event_type": event_type,
            "content": self._sanitize_content(content),
        }
        self._handle.write(json.dumps(record, ensure_ascii=False) + "\n")
        self._handle.flush()

    def close(self) -> None:
        if self._handle is not None:
            self._handle.close()
            self._handle = None

    def get_path(self) -> str | None:
        return str(self.path) if self.path is not None else None

    def _sanitize_content(self, content: dict[str, Any] | str) -> Any:
        return _sanitize_value(content)


_MAX_TEXT_LENGTH = 2000
_SENSITIVE_KEYS = ("api_key", "token", "secret", "password", "authorization")


def _sanitize_value(value: Any, parent_key: str = "") -> Any:
    if isinstance(value, dict):
        sanitized: dict[str, Any] = {}
        for key, item in value.items():
            key_text = str(key)
            if _is_sensitive_key(key_text):
                sanitized[key_text] = "[REDACTED]"
            else:
                sanitized[key_text] = _sanitize_value(item, parent_key=key_text)
        return sanitized

    if isinstance(value, list):
        return [_sanitize_value(item, parent_key=parent_key) for item in value]

    if isinstance(value, tuple):
        return [_sanitize_value(item, parent_key=parent_key) for item in value]

    if isinstance(value, str):
        return _truncate_text(value)

    return value


def _is_sensitive_key(key: str) -> bool:
    lowered = key.lower()
    return any(marker in lowered for marker in _SENSITIVE_KEYS)


def _truncate_text(value: str, max_chars: int = _MAX_TEXT_LENGTH) -> str:
    if len(value) <= max_chars:
        return value
    preview = value[:max_chars]
    return preview + "\n...[truncated]"
