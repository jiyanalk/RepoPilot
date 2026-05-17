"""Evaluation runner for RepoPilot."""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

from repopilot.agent import RepoPilotAgent, RepoPilotConfig
from repopilot.eval.metrics import compute_metrics, write_eval_report
from repopilot.eval.tasks import load_eval_tasks, prepare_task_workspace


class EvalRunner:
    def __init__(
        self,
        task_dir: str,
        backend_name: str = "mock",
        verbose: bool = False,
        trace: bool = False,
        results_path: str = "eval_results.json",
    ) -> None:
        self.task_dir = task_dir
        self.backend_name = backend_name
        self.verbose = verbose
        self.trace = trace
        self.results_path = Path(results_path)
        self.metrics: dict[str, Any] = {}
        self.eval_report_path: str | None = None

    def run_all(self) -> list[dict[str, Any]]:
        tasks = load_eval_tasks(self.task_dir)
        if not tasks:
            self._write_results([])
            self.metrics = compute_metrics([])
            self.eval_report_path = write_eval_report([], self.metrics)
            return []

        results: list[dict[str, Any]] = []
        for task in tasks:
            results.append(self._run_single_task(task))

        self._write_results(results)
        self.metrics = compute_metrics(results)
        self.eval_report_path = write_eval_report(results, self.metrics)
        return results

    def _run_single_task(self, task: dict[str, Any]) -> dict[str, Any]:
        prepared_task: dict[str, Any] | None = None
        start_time = time.perf_counter()

        try:
            prepared_task = prepare_task_workspace(task)
            config = RepoPilotConfig(
                repo_path=Path(str(prepared_task["repo_path"])),
                task=str(prepared_task["instruction"]),
                test_command=str(prepared_task["test_command"]),
                backend=self.backend_name,
                verbose=self.verbose,
                trace=self.trace,
            )
            agent_result = RepoPilotAgent(config).run()
            runtime_seconds = round(time.perf_counter() - start_time, 3)
            final_test = agent_result.get("final_test") or {}
            changed_files = agent_result.get("changed_files") or []
            test_passed = final_test.get("returncode") == 0
            failure_reason = agent_result.get("error")
            if not failure_reason and not test_passed:
                failure_reason = "Final test did not pass."

            return {
                "task_id": task.get("id"),
                "task_type": task.get("task_type"),
                "source_repo": prepared_task.get("source_repo"),
                "workspace_path": prepared_task.get("workspace_path"),
                "run_dir": prepared_task.get("run_dir"),
                "instruction": task.get("instruction"),
                "test_command": task.get("test_command"),
                "backend": self.backend_name,
                "success": bool(agent_result.get("success")),
                "test_passed": bool(test_passed),
                "runtime_seconds": runtime_seconds,
                "changed_files": changed_files,
                "changed_files_count": len(changed_files) if isinstance(changed_files, list) else 0,
                "report_path": agent_result.get("report_path"),
                "trace_path": agent_result.get("trace_path"),
                "error": agent_result.get("error"),
                "failure_reason": failure_reason,
            }
        except Exception as exc:
            runtime_seconds = round(time.perf_counter() - start_time, 3)
            return {
                "task_id": task.get("id"),
                "task_type": task.get("task_type"),
                "source_repo": task.get("source_repo"),
                "workspace_path": prepared_task.get("workspace_path") if prepared_task else None,
                "run_dir": prepared_task.get("run_dir") if prepared_task else None,
                "instruction": task.get("instruction"),
                "test_command": task.get("test_command"),
                "backend": self.backend_name,
                "success": False,
                "test_passed": False,
                "runtime_seconds": runtime_seconds,
                "changed_files": [],
                "changed_files_count": 0,
                "report_path": None,
                "trace_path": None,
                "error": str(exc),
                "failure_reason": str(exc),
            }

    def _write_results(self, results: list[dict[str, Any]]) -> None:
        output_path = self.results_path.expanduser()
        if not output_path.is_absolute():
            output_path = (Path.cwd() / output_path).resolve()
        output_path.write_text(
            json.dumps(results, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
