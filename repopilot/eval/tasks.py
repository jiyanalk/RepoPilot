"""Evaluation task loading scaffold."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def load_task_file(path: str) -> dict[str, Any]:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def load_tasks(task_dir: str) -> list[dict[str, Any]]:
    directory = Path(task_dir)
    return [load_task_file(str(path)) for path in sorted(directory.glob("*.json"))]
