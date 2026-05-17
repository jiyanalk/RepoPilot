"""Markdown repair report generation helpers."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any


def write_repair_report(
    task: str,
    repo_path: str,
    initial_test: dict[str, Any],
    final_test: dict[str, Any],
    agent_summary: str,
    git_status: str,
    git_diff: str,
    changed_files: list[str],
    output_dir: str = "reports",
) -> str:
    """Write a Markdown repair report and return the output path."""
    directory = Path(output_dir)
    directory.mkdir(parents=True, exist_ok=True)
    filename = datetime.now().strftime("repair_report_%Y%m%d_%H%M%S.md")
    output_path = directory / filename
    output_path.write_text(
        _render_repair_report(
            task=task,
            repo_path=repo_path,
            initial_test=initial_test,
            final_test=final_test,
            agent_summary=agent_summary,
            git_status=git_status,
            git_diff=git_diff,
            changed_files=changed_files,
        ),
        encoding="utf-8",
    )
    return str(output_path)


def _render_repair_report(
    task: str,
    repo_path: str,
    initial_test: dict[str, Any],
    final_test: dict[str, Any],
    agent_summary: str,
    git_status: str,
    git_diff: str,
    changed_files: list[str],
) -> str:
    changed_files_lines = "\n".join(f"- {path}" for path in changed_files) or "无"
    diff_content = git_diff.strip() or "无可用 diff。"
    conclusion = (
        "最终测试通过，任务可能已完成。"
        if final_test.get("returncode") == 0
        else "最终测试仍未通过，需要继续分析或接入真实 Agent backend。"
    )

    return f"""# RepoPilot 修复报告

## 1. 任务描述
{task}

## 2. 目标仓库
{repo_path}

## 3. 初始测试结果
```text
{_format_command_result(initial_test)}
```

## 4. Agent 执行总结
{agent_summary}

## 5. 最终测试结果
```text
{_format_command_result(final_test)}
```

## 6. Git Status
```text
{git_status.strip() or "无"}
```

## 7. 修改文件
{changed_files_lines}

## 8. Git Diff
```diff
{diff_content}
```

## 9. 结论
{conclusion}
"""


def _format_command_result(result: dict[str, Any], max_chars: int = 2000) -> str:
    return "\n".join(
        [
            f"command: {result.get('command')}",
            f"cwd: {result.get('cwd')}",
            f"returncode: {result.get('returncode')}",
            f"timeout: {result.get('timeout')}",
            f"error: {result.get('error')}",
            "stdout:",
            _truncate_text(str(result.get("stdout", "")), max_chars) or "(empty)",
            "stderr:",
            _truncate_text(str(result.get("stderr", "")), max_chars) or "(empty)",
        ]
    )


def _truncate_text(value: str, max_chars: int) -> str:
    if len(value) <= max_chars:
        return value
    return value[:max_chars] + "\n...[truncated]"
