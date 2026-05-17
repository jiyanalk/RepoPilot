"""Workspace helpers for command execution and Git inspection."""

from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Any

from repopilot.safety import CommandGuard


def validate_workspace_path(path: str) -> str:
    """Validate a workspace path and return its absolute form."""
    workspace = Path(path).expanduser().resolve()
    if not workspace.exists():
        raise ValueError(f"Workspace path does not exist: {path}")
    if not workspace.is_dir():
        raise ValueError(f"Workspace path is not a directory: {path}")
    return str(workspace)


def run_command(command: str, cwd: str, timeout: int = 120) -> dict[str, Any]:
    """Run a shell command and return a structured execution result."""
    guard_result = CommandGuard().check(command)
    base_result = {
        "command": command,
        "cwd": cwd,
        "allowed": bool(guard_result["allowed"]),
        "risk_level": str(guard_result["risk_level"]),
        "safety_reason": str(guard_result["reason"]),
    }

    if not guard_result["allowed"]:
        reason = str(guard_result["reason"])
        return {
            **base_result,
            "returncode": -1,
            "stdout": "",
            "stderr": reason,
            "timeout": False,
            "error": reason,
        }

    try:
        completed = subprocess.run(
            command,
            cwd=cwd,
            shell=True,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
        return {
            **base_result,
            "returncode": completed.returncode,
            "stdout": completed.stdout,
            "stderr": completed.stderr,
            "timeout": False,
            "error": None,
        }
    except subprocess.TimeoutExpired as exc:
        return {
            **base_result,
            "returncode": -1,
            "stdout": _coerce_output(exc.stdout),
            "stderr": _coerce_output(exc.stderr),
            "timeout": True,
            "error": f"Command timed out after {timeout} seconds.",
        }
    except Exception as exc:
        return {
            **base_result,
            "returncode": -1,
            "stdout": "",
            "stderr": "",
            "timeout": False,
            "error": str(exc),
        }


def summarize_command_result(result: dict[str, Any], max_chars: int = 1000) -> str:
    """Convert a command result dict into a compact readable summary."""
    stdout = _truncate_text(str(result.get("stdout", "")), max_chars)
    stderr = _truncate_text(str(result.get("stderr", "")), max_chars)

    lines = [
        f"Command: {result.get('command')}",
        f"CWD: {result.get('cwd')}",
        f"Return code: {result.get('returncode')}",
        f"Timeout: {result.get('timeout')}",
        f"Error: {result.get('error')}",
        f"Allowed: {result.get('allowed')}",
        f"Risk level: {result.get('risk_level')}",
        f"Safety reason: {result.get('safety_reason')}",
        "STDOUT:",
        stdout or "(empty)",
        "STDERR:",
        stderr or "(empty)",
    ]
    return "\n".join(lines)


def _coerce_output(value: str | bytes | None) -> str:
    if value is None:
        return ""
    if isinstance(value, bytes):
        return value.decode(errors="replace")
    return value


def _truncate_text(value: str, max_chars: int) -> str:
    if len(value) <= max_chars:
        return value
    return value[:max_chars] + "\n...[truncated]"


def is_git_repo(path: str) -> bool:
    """Return True when the given path is inside a Git working tree."""
    result = run_command("git rev-parse --is-inside-work-tree", cwd=path)
    return result["returncode"] == 0 and str(result["stdout"]).strip().lower() == "true"


def get_git_diff(repo_path: str) -> str:
    if not is_git_repo(repo_path):
        return "Current repo is not a git repository. Git diff is unavailable."
    result = run_command("git diff", cwd=repo_path)
    return str(result["stdout"]) or ""


def get_git_status(repo_path: str) -> str:
    if not is_git_repo(repo_path):
        return "Current repo is not a git repository. Git status is unavailable."
    result = run_command("git status --short", cwd=repo_path)
    return str(result["stdout"]) or ""


def get_changed_files(repo_path: str) -> list[str]:
    if not is_git_repo(repo_path):
        return []
    status_output = get_git_status(repo_path)
    changed_files: list[str] = []

    for line in status_output.splitlines():
        if not line.strip():
            continue
        entry = line[3:].strip() if len(line) >= 4 else line.strip()
        if " -> " in entry:
            entry = entry.split(" -> ", maxsplit=1)[1].strip()
        if entry:
            changed_files.append(entry)

    return changed_files
