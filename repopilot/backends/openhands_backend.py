"""OpenHands SDK backend integration for RepoPilot."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from dotenv import load_dotenv

from repopilot.backends.base import AgentBackend


class OpenHandsAgentBackend(AgentBackend):
    def run(self, prompt: str, repo_path: str) -> str:
        load_dotenv()

        workspace_type = os.getenv("OPENHANDS_WORKSPACE_TYPE", "local").strip().lower() or "local"
        if workspace_type != "local":
            return (
                "Only local workspace is supported right now. "
                "Set OPENHANDS_WORKSPACE_TYPE=local."
            )

        api_key = os.getenv("LLM_API_KEY", "").strip()
        if not api_key:
            return "LLM_API_KEY is not configured."

        workspace_path = Path(repo_path).expanduser().resolve()
        if not workspace_path.exists() or not workspace_path.is_dir():
            return f"Workspace path does not exist or is not a directory: {repo_path}"

        try:
            from openhands.sdk import Agent, Conversation, LLM, Tool
            from openhands.tools.file_editor import FileEditorTool
            from openhands.tools.task_tracker import TaskTrackerTool
            from openhands.tools.terminal import TerminalTool
        except ImportError:
            return "OpenHands SDK is not installed. Please install it according to the README."

        provider = os.getenv("LLM_PROVIDER", "openai").strip() or "openai"
        model = os.getenv("LLM_MODEL", "gpt-4.1").strip() or "gpt-4.1"
        base_url = os.getenv("LLM_BASE_URL", "").strip() or None
        model_name = _normalize_model_name(provider=provider, model=model)

        conversation = None
        try:
            llm_kwargs: dict[str, Any] = {
                "usage_id": "agent",
                "model": model_name,
                "api_key": api_key,
            }
            if base_url:
                llm_kwargs["base_url"] = base_url

            llm = LLM(**llm_kwargs)
            tools = [
                Tool(name=TerminalTool.name),
                Tool(name=FileEditorTool.name),
                Tool(name=TaskTrackerTool.name),
            ]
            agent = Agent(llm=llm, tools=tools)
            conversation = Conversation(
                agent=agent,
                workspace=str(workspace_path),
                max_iteration_per_run=20,
            )
            conversation.send_message(prompt)
            conversation.run()

            try:
                summary = conversation.ask_agent(
                    "Summarize what you changed, the root cause, and the final test status in 3 short sentences."
                )
            except Exception:
                summary = _extract_summary_from_events(conversation)

            return summary.strip() or "OpenHands agent run completed, but no summary was produced."
        except Exception as exc:
            return f"OpenHands backend execution failed: {exc}"
        finally:
            if conversation is not None:
                try:
                    conversation.close()
                except Exception:
                    pass


def _normalize_model_name(provider: str, model: str) -> str:
    if "/" in model:
        return model
    return f"{provider}/{model}"


def _extract_summary_from_events(conversation: Any) -> str:
    try:
        from openhands.sdk.event import MessageEvent
    except ImportError:
        return ""

    messages: list[str] = []
    for event in getattr(conversation.state, "events", []):
        if isinstance(event, MessageEvent) and getattr(event, "source", None) == "agent":
            llm_message = getattr(event, "llm_message", None)
            content = getattr(llm_message, "content", []) if llm_message is not None else []
            text_parts = [getattr(block, "text", "") for block in content if getattr(block, "text", "")]
            if text_parts:
                messages.append("\n".join(text_parts))

    if not messages:
        return ""
    return messages[-1]
