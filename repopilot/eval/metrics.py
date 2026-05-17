"""Evaluation metrics scaffold."""

from __future__ import annotations

from typing import Any


def summarize_results(results: list[dict[str, Any]]) -> dict[str, Any]:
    return {
        "task_count": len(results),
        "success_count": sum(1 for item in results if item.get("task_success")),
        "results": results,
    }
