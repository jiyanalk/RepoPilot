"""Evaluation task loading and isolated workspace preparation."""

from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any

from repopilot.workspace import run_command


REQUIRED_TASK_FIELDS = ("id", "source_repo", "instruction", "test_command", "task_type")
COPY_IGNORE_NAMES = (".git", "__pycache__", ".pytest_cache", ".venv", "node_modules", "dist", "build")


def load_eval_tasks(task_dir: str) -> list[dict[str, Any]]:
    """Load and validate evaluation task JSON files from a directory."""
    directory = Path(task_dir).expanduser().resolve()
    if not directory.exists():
        raise FileNotFoundError(f"Eval task directory does not exist: {task_dir}")
    if not directory.is_dir():
        raise ValueError(f"Eval task path is not a directory: {task_dir}")

    tasks: list[dict[str, Any]] = []
    for path in sorted(directory.glob("*.json")):
        tasks.append(_load_eval_task_file(path))
    return tasks


def prepare_task_workspace(task: dict[str, Any], runs_dir: str = ".repopilot_runs") -> dict[str, Any]:
    """Prepare an isolated temporary workspace for one eval task."""
    _validate_task_payload(task, source_label="<in-memory task>")

    source_repo = Path(str(task["source_repo"])).expanduser()
    if not source_repo.is_absolute():
        source_repo = (Path.cwd() / source_repo).resolve()
    else:
        source_repo = source_repo.resolve()

    if not source_repo.exists():
        raise FileNotFoundError(f"Task source_repo does not exist: {task['source_repo']}")
    if not source_repo.is_dir():
        raise ValueError(f"Task source_repo is not a directory: {task['source_repo']}")

    task_id = str(task["id"]).strip()
    runs_root = Path(runs_dir).expanduser()
    if not runs_root.is_absolute():
        runs_root = (Path.cwd() / runs_root).resolve()
    else:
        runs_root = runs_root.resolve()

    run_dir = runs_root / task_id
    workspace_path = run_dir / "workspace"

    if run_dir.exists():
        shutil.rmtree(run_dir)

    run_dir.mkdir(parents=True, exist_ok=True)
    shutil.copytree(
        source_repo,
        workspace_path,
        ignore=shutil.ignore_patterns(*COPY_IGNORE_NAMES),
    )

    _initialize_git_repository(workspace_path)

    prepared_task = dict(task)
    prepared_task["repo_path"] = str(workspace_path)
    prepared_task["workspace_path"] = str(workspace_path)
    prepared_task["run_dir"] = str(run_dir)
    prepared_task["source_repo"] = str(source_repo)
    return prepared_task


def load_task_file(path: str) -> dict[str, Any]:
    """Backward-compatible wrapper for loading a single task file."""
    return _load_eval_task_file(Path(path).expanduser().resolve())


def load_tasks(task_dir: str) -> list[dict[str, Any]]:
    """Backward-compatible wrapper for loading all tasks."""
    return load_eval_tasks(task_dir)


def _load_eval_task_file(path: Path) -> dict[str, Any]:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"Failed to parse eval task JSON {path}: {exc}") from exc

    if not isinstance(payload, dict):
        raise ValueError(f"Eval task file must contain a JSON object: {path}")

    _validate_task_payload(payload, source_label=str(path))
    return payload


def _validate_task_payload(task: dict[str, Any], source_label: str) -> None:
    missing_fields = [field for field in REQUIRED_TASK_FIELDS if field not in task]
    if missing_fields:
        missing = ", ".join(missing_fields)
        raise ValueError(f"Eval task {source_label} is missing required fields: {missing}")


def _initialize_git_repository(workspace_path: Path) -> None:
    commands = [
        'git init',
        'git config user.name "RepoPilot Eval"',
        'git config user.email "eval@repopilot.local"',
        "git add .",
    ]
    for command in commands:
        _run_required_command(command, cwd=workspace_path)

    commit_result = run_command('git commit -m "initial state"', cwd=str(workspace_path))
    if commit_result["returncode"] == 0:
        return

    commit_error_text = f"{commit_result.get('stdout', '')}\n{commit_result.get('stderr', '')}"
    if "author identity unknown" in commit_error_text.lower() or "unable to auto-detect email address" in commit_error_text.lower():
        _run_required_command('git config user.name "RepoPilot Eval"', cwd=workspace_path)
        _run_required_command('git config user.email "eval@repopilot.local"', cwd=workspace_path)
        commit_result = run_command('git commit -m "initial state"', cwd=str(workspace_path))
        if commit_result["returncode"] == 0:
            return

    raise RuntimeError(
        "Failed to initialize git repository for eval workspace: "
        f"{workspace_path}\n{commit_error_text.strip()}"
    )


def _run_required_command(command: str, cwd: Path) -> None:
    result = run_command(command, cwd=str(cwd))
    if result["returncode"] != 0:
        raise RuntimeError(
            f"Command failed while preparing eval workspace: {command}\n"
            f"stdout: {result.get('stdout', '')}\n"
            f"stderr: {result.get('stderr', '')}"
        )
