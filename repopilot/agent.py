"""Core RepoPilot workflow scaffold."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from repopilot.backends import get_backend
from repopilot.prompts import build_repair_prompt
from repopilot.report import write_repair_report
from repopilot.tracing import TraceLogger
from repopilot.workspace import (
    get_changed_files,
    get_git_diff,
    get_git_status,
    run_command,
    validate_workspace_path,
)


@dataclass(slots=True)
class RepoPilotConfig:
    repo_path: Path
    task: str
    test_command: str = "pytest -q"
    backend: str = "mock"
    verbose: bool = False
    trace: bool = False


class RepoPilotAgent:
    """Thin orchestration layer for the future repository maintenance workflow."""

    def __init__(self, config: RepoPilotConfig) -> None:
        self.config = config
        self.backend = get_backend(config.backend)

    def run(self) -> dict[str, Any]:
        trace_logger = TraceLogger(enabled=self.config.trace)
        repo_path = str(self.config.repo_path)
        prompt = ""
        initial_test = _empty_command_result(self.config.test_command, repo_path)
        final_test = _empty_command_result(self.config.test_command, repo_path)
        git_status = ""
        git_diff = ""
        changed_files: list[str] = []
        report_path: str | None = None
        agent_summary = ""
        error: str | None = None

        try:
            self._step("Validating workspace")
            trace_logger.log(
                "user_task",
                {
                    "task": self.config.task,
                    "repo_path": str(self.config.repo_path),
                    "test_command": self.config.test_command,
                    "backend": self.config.backend,
                },
            )

            repo_path = validate_workspace_path(str(self.config.repo_path))
            self._step("Running initial test")
            initial_test = run_command(self.config.test_command, cwd=repo_path)
            trace_logger.log("initial_test", initial_test)
            self._step("Building prompt")
            prompt = build_repair_prompt(
                task=self.config.task,
                repo_path=repo_path,
                test_command=self.config.test_command,
                initial_test_result=initial_test,
            )
            trace_logger.log("agent_prompt", prompt)

            self._step("Running backend")
            try:
                agent_summary = self.backend.run(prompt=prompt, repo_path=repo_path)
            except NotImplementedError as exc:
                agent_summary = str(exc)
                error = str(exc)
            except Exception as exc:
                agent_summary = f"Unexpected agent error: {exc}"
                error = str(exc)
            trace_logger.log("agent_summary", {"summary": agent_summary})

            self._step("Running final test")
            final_test = run_command(self.config.test_command, cwd=repo_path)
            trace_logger.log("final_test", final_test)
            self._step("Collecting git info")
            git_status = get_git_status(repo_path)
            trace_logger.log("git_status", git_status)
            git_diff = get_git_diff(repo_path)
            trace_logger.log("git_diff", git_diff)
            changed_files = get_changed_files(repo_path)
            trace_logger.log("changed_files", {"files": changed_files})
        except Exception as exc:
            error = str(exc)
            if not agent_summary:
                agent_summary = f"RepoPilot agent failed before backend completion: {exc}"
            trace_logger.log("error", {"message": error})
        finally:
            self._step("Writing report")
            try:
                report_path = write_repair_report(
                    task=self.config.task,
                    repo_path=repo_path,
                    initial_test=initial_test,
                    final_test=final_test,
                    agent_summary=agent_summary,
                    git_status=git_status,
                    git_diff=git_diff,
                    changed_files=changed_files,
                )
                trace_logger.log("report_generated", {"report_path": report_path})
            except Exception as exc:
                if error is None:
                    error = str(exc)
                trace_logger.log("error", {"message": f"Report generation failed: {exc}"})

            if error:
                trace_logger.log("error", {"message": error})
            self._step("Writing trace")
            trace_logger.close()

        success = final_test["returncode"] == 0
        return {
            "task": self.config.task,
            "repo_path": repo_path,
            "backend": self.config.backend,
            "initial_test": initial_test,
            "agent_summary": agent_summary or None,
            "final_test": final_test,
            "git_status": git_status or None,
            "git_diff": git_diff or None,
            "changed_files": changed_files,
            "report_path": report_path,
            "trace_path": trace_logger.get_path(),
            "success": success,
            "error": error,
        }

    def _step(self, message: str) -> None:
        if self.config.verbose:
            print(message)


def _empty_command_result(command: str, cwd: str) -> dict[str, Any]:
    return {
        "command": command,
        "cwd": cwd,
        "returncode": -1,
        "stdout": "",
        "stderr": "",
        "timeout": False,
        "error": "Command was not executed.",
    }
