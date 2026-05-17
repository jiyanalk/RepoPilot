"""Backend implementations for RepoPilot."""

from __future__ import annotations

from repopilot.backends.base import AgentBackend
from repopilot.backends.mock_backend import MockAgentBackend
from repopilot.backends.openhands_backend import OpenHandsAgentBackend


def get_backend(name: str) -> AgentBackend:
    """Return the backend instance selected by the CLI."""
    normalized_name = name.strip().lower()

    if normalized_name == "mock":
        return MockAgentBackend()
    if normalized_name == "openhands":
        return OpenHandsAgentBackend()
    raise ValueError(f"Unsupported backend: {name}")


__all__ = ["AgentBackend", "MockAgentBackend", "OpenHandsAgentBackend", "get_backend"]
