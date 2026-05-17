"""Mock backend used before OpenHands integration."""

from __future__ import annotations

from repopilot.backends.base import AgentBackend


class MockAgentBackend(AgentBackend):
    def run(self, prompt: str, repo_path: str) -> str:
        return "Mock backend executed. OpenHands integration is not enabled yet."
