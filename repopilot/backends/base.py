"""Abstract backend interface."""

from __future__ import annotations

from abc import ABC, abstractmethod


class AgentBackend(ABC):
    @abstractmethod
    def run(self, prompt: str, repo_path: str) -> str:
        pass
