"""Evaluation runner scaffold."""

from __future__ import annotations

from pathlib import Path
from typing import Any


def run_evaluations(task_dir: str) -> dict[str, Any]:
    return {
        "status": "not_implemented",
        "task_dir": str(Path(task_dir)),
        "message": "Evaluation runner scaffold is ready.",
    }
