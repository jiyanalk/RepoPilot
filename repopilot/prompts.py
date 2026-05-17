"""Prompt templates for RepoPilot."""

from __future__ import annotations

from typing import Any


_MAX_FIELD_CHARS = 2000
_SENSITIVE_MARKERS = ("api_key", "token", "secret", "password", "authorization")


def build_repair_prompt(
    task: str,
    repo_path: str,
    test_command: str,
    initial_test_result: dict[str, Any],
) -> str:
    """Build a stable repair prompt for test-driven repository maintenance."""
    test_result_block = _format_initial_test_result(initial_test_result)

    return f"""You are RepoPilot, a code repository maintenance agent.

Goal:
Use the user task to reproduce the problem in the target repository, identify the root cause, make the smallest necessary code change, run tests, and summarize the result.

Required Workflow:
1. Inspect the project structure before changing code.
2. Read the failing test logs carefully before making changes.
3. Identify the root cause instead of patching symptoms.
4. Modify only the necessary files.
5. After changes, run the provided test command.
6. If tests still fail, continue analyzing and iterating.
7. Finish with a concise summary of root cause, changed files, and test result.

Constraints:
1. Do not delete unrelated files.
2. Do not run dangerous commands.
3. Do not create git commits automatically.
4. Do not expose environment variables, API keys, tokens, or secrets.
5. Do not rewrite unrelated code at large scale.
6. Prefer the smallest effective change.
7. Do not modify files unrelated to the task.
8. Do not delete or weaken tests just to make them pass.

Inputs:
- User Task: {task}
- Target Repository: {repo_path}
- Test Command: {test_command}
- Initial Test Result:
```text
{test_result_block}
```

Output Format:
Root Cause: <short explanation>
Changed Files: <comma-separated paths or "None">
Test Result: <pass/fail with short note>
Summary: <2-4 concise sentences>
"""


def _format_initial_test_result(result: dict[str, Any]) -> str:
    sanitized = _sanitize_mapping(result)
    return "\n".join(
        [
            f"command: {sanitized.get('command')}",
            f"cwd: {sanitized.get('cwd')}",
            f"returncode: {sanitized.get('returncode')}",
            f"timeout: {sanitized.get('timeout')}",
            f"error: {sanitized.get('error')}",
            "stdout:",
            _truncate_text(str(sanitized.get("stdout", ""))) or "(empty)",
            "stderr:",
            _truncate_text(str(sanitized.get("stderr", ""))) or "(empty)",
        ]
    )


def _sanitize_mapping(value: Any) -> Any:
    if isinstance(value, dict):
        sanitized: dict[str, Any] = {}
        for key, item in value.items():
            key_text = str(key)
            if _is_sensitive_key(key_text):
                sanitized[key_text] = "[REDACTED]"
            else:
                sanitized[key_text] = _sanitize_mapping(item)
        return sanitized

    if isinstance(value, list):
        return [_sanitize_mapping(item) for item in value]

    if isinstance(value, tuple):
        return [_sanitize_mapping(item) for item in value]

    if isinstance(value, str):
        return _truncate_text(value)

    return value


def _is_sensitive_key(key: str) -> bool:
    lowered = key.lower()
    return any(marker in lowered for marker in _SENSITIVE_MARKERS)


def _truncate_text(value: str, max_chars: int = _MAX_FIELD_CHARS) -> str:
    if len(value) <= max_chars:
        return value
    return value[:max_chars] + "\n...[truncated]"
