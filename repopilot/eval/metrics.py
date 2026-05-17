"""Evaluation metrics and Markdown report generation."""

from __future__ import annotations

from pathlib import Path
from typing import Any


def compute_metrics(results: list[dict[str, Any]]) -> dict[str, Any]:
    total_tasks = len(results)
    success_count = sum(1 for item in results if item.get("success") is True)
    test_passed_count = sum(1 for item in results if item.get("test_passed") is True)
    failed_count = total_tasks - success_count

    runtime_values = [float(item.get("runtime_seconds", 0) or 0) for item in results]
    changed_file_values = [float(item.get("changed_files_count", 0) or 0) for item in results]

    avg_runtime_seconds = round(sum(runtime_values) / total_tasks, 4) if total_tasks else 0.0
    avg_changed_files = round(sum(changed_file_values) / total_tasks, 4) if total_tasks else 0.0
    task_success_rate = round(success_count / total_tasks, 4) if total_tasks else 0.0
    test_pass_rate = round(test_passed_count / total_tasks, 4) if total_tasks else 0.0

    return {
        "total_tasks": total_tasks,
        "success_count": success_count,
        "test_passed_count": test_passed_count,
        "failed_count": failed_count,
        "task_success_rate": task_success_rate,
        "test_pass_rate": test_pass_rate,
        "avg_runtime_seconds": avg_runtime_seconds,
        "avg_changed_files": avg_changed_files,
    }


def write_eval_report(
    results: list[dict[str, Any]],
    metrics: dict[str, Any],
    output_path: str = "eval_report.md",
) -> str:
    report_path = Path(output_path).expanduser()
    if not report_path.is_absolute():
        report_path = (Path.cwd() / report_path).resolve()

    report_path.write_text(_render_eval_report(results, metrics), encoding="utf-8")
    return str(report_path)


def summarize_results(results: list[dict[str, Any]]) -> dict[str, Any]:
    """Backward-compatible wrapper around compute_metrics()."""
    return compute_metrics(results)


def _render_eval_report(results: list[dict[str, Any]], metrics: dict[str, Any]) -> str:
    task_rows = _render_task_rows(results)
    failure_details = _render_failure_details(results)

    return f"""# RepoPilot Evaluation Report

## Summary

- Total Tasks: {metrics.get("total_tasks", 0)}
- Success Count: {metrics.get("success_count", 0)}
- Failed Count: {metrics.get("failed_count", 0)}
- Task Success Rate: {metrics.get("task_success_rate", 0.0)}
- Test Pass Rate: {metrics.get("test_pass_rate", 0.0)}
- Average Runtime: {metrics.get("avg_runtime_seconds", 0.0)}
- Average Changed Files: {metrics.get("avg_changed_files", 0.0)}

## Task Results

| Task ID | Type | Backend | Success | Test Passed | Runtime | Changed Files | Report | Trace |
|---|---|---|---:|---:|---:|---:|---|---|
{task_rows}

## Failure Details

{failure_details}

## Notes

- Each evaluation task runs in an isolated temporary workspace under `.repopilot_runs/`.
- `eval_results.json` stores structured machine-readable results.
- `eval_report.md` provides a human-readable summary.
- The current safety mechanism is a basic command blacklist and risk warning system, not a production-grade sandbox.
"""


def _render_task_rows(results: list[dict[str, Any]]) -> str:
    if not results:
        return "| None | None | None | 0 | 0 | 0 | 0 | None | None |"

    rows: list[str] = []
    for item in results:
        rows.append(
            "| {task_id} | {task_type} | {backend} | {success} | {test_passed} | {runtime} | {changed_files} | {report} | {trace} |".format(
                task_id=item.get("task_id") or "None",
                task_type=item.get("task_type") or "None",
                backend=item.get("backend") or "None",
                success="1" if item.get("success") else "0",
                test_passed="1" if item.get("test_passed") else "0",
                runtime=item.get("runtime_seconds", 0),
                changed_files=item.get("changed_files_count", 0),
                report=item.get("report_path") or "None",
                trace=item.get("trace_path") or "None",
            )
        )
    return "\n".join(rows)


def _render_failure_details(results: list[dict[str, Any]]) -> str:
    failed = [item for item in results if not item.get("success")]
    if not failed:
        return "No failed tasks."

    blocks: list[str] = []
    for item in failed:
        blocks.append(
            "\n".join(
                [
                    f"- Task ID: {item.get('task_id') or 'None'}",
                    f"- Failure Reason: {item.get('failure_reason') or 'None'}",
                    f"- Error: {item.get('error') or 'None'}",
                ]
            )
        )
    return "\n\n".join(blocks)
