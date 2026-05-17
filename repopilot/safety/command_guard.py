"""Basic command safety guard for RepoPilot workspace commands."""

from __future__ import annotations

import re


class CommandGuard:
    """Classify shell commands into safe, warning, or dangerous."""

    def check(self, command: str) -> dict[str, str | bool]:
        normalized = _normalize_command(command)

        dangerous_reason = _match_dangerous_command(normalized)
        if dangerous_reason is not None:
            return {
                "allowed": False,
                "risk_level": "dangerous",
                "reason": dangerous_reason,
            }

        warning_reason = _match_warning_command(normalized)
        if warning_reason is not None:
            return {
                "allowed": True,
                "risk_level": "warning",
                "reason": warning_reason,
            }

        return {
            "allowed": True,
            "risk_level": "safe",
            "reason": "Command is allowed by the basic safety policy.",
        }


def _normalize_command(command: str) -> str:
    return re.sub(r"\s+", " ", command.strip().lower())


def _match_dangerous_command(command: str) -> str | None:
    dangerous_patterns: list[tuple[re.Pattern[str], str]] = [
        (
            re.compile(r"\brm\s+-rf\s+/(?:\*?)\s*(?:$|&&|\|\|)"),
            "Blocked dangerous recursive delete targeting the root path.",
        ),
        (
            re.compile(r"\brm\s+-rf\s+\*\s*(?:$|&&|\|\|)"),
            "Blocked dangerous recursive delete using a wildcard path.",
        ),
        (re.compile(r"\bsudo\b"), "Blocked command using sudo."),
        (re.compile(r"\bchmod\s+-r\s+777\b"), "Blocked dangerous recursive permission change."),
        (re.compile(r"\bchown\s+-r\b"), "Blocked dangerous recursive ownership change."),
        (re.compile(r"\bcurl\b.+\|\s*(bash|sh)\b"), "Blocked remote script execution through curl pipe."),
        (re.compile(r"\bwget\b.+\|\s*(bash|sh)\b"), "Blocked remote script execution through wget pipe."),
        (re.compile(r"\bmkfs\b"), "Blocked destructive filesystem formatting command."),
        (re.compile(r"\bdd\s+if="), "Blocked destructive disk copy command."),
        (re.compile(r"\bshutdown\b"), "Blocked system shutdown command."),
        (re.compile(r"\breboot\b"), "Blocked system reboot command."),
        (re.compile(r":\(\)\s*\{\s*:\|:\s*&\s*\};:"), "Blocked fork bomb pattern."),
        (
            re.compile(
                r"(powershell|pwsh).+remove-item.+-recurse.+-force.+(\s[a-z]:\\\s*$|\s[a-z]:\\\*\s*$|\s/\*\s*$|\s\*\s*$)"
            ),
            "Blocked dangerous PowerShell recursive delete targeting a root or wildcard path.",
        ),
        (
            re.compile(r"\bdel\b.+/s.+/q.+(\s[a-z]:\\\s*$|\s\\\*\s*$|\s/\*\s*$|\s\*\s*$)"),
            "Blocked dangerous bulk delete command.",
        ),
        (
            re.compile(r"\brmdir\b.+/s.+/q.+(\s[a-z]:\\\s*$|\s\\\*\s*$|\s/\*\s*$|\s\*\s*$)"),
            "Blocked dangerous recursive directory removal command.",
        ),
    ]

    for pattern, reason in dangerous_patterns:
        if pattern.search(command):
            return reason
    return None


def _match_warning_command(command: str) -> str | None:
    warning_patterns: list[tuple[re.Pattern[str], str]] = [
        (re.compile(r"\bpip\s+install\b"), "Warning: package installation command detected."),
        (re.compile(r"\bnpm\s+install\b"), "Warning: npm package installation command detected."),
        (re.compile(r"\bgit\s+reset\b"), "Warning: git reset may discard local changes."),
        (re.compile(r"\bgit\s+checkout\b"), "Warning: git checkout may overwrite local files."),
        (re.compile(r"\bdocker\b"), "Warning: docker command detected."),
        (re.compile(r"\bconda\s+install\b"), "Warning: conda package installation command detected."),
        (re.compile(r"\bapt\s+install\b"), "Warning: apt package installation command detected."),
    ]

    for pattern, reason in warning_patterns:
        if pattern.search(command):
            return reason
    return None
