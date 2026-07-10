"""Reflection and retry logic for the ReAct agent."""

from typing import Any

from deepdesk.agent.llm import LLMClient


class ReflectionEngine:
    """Analyzes failed trajectories and produces a corrected plan."""

    def __init__(self, llm: LLMClient) -> None:
        self.llm = llm

    def reflect(
        self,
        task: str,
        messages: list[dict[str, Any]],
        last_result: str,
    ) -> str:
        """Return a concise diagnosis and next-step plan.

        The returned string is injected back into the conversation as a
        system-level hint so the agent can retry more effectively.
        """
        reflection_prompt = (
            "You are a debugging assistant. The agent has been working on the task below "
            "but is stuck or produced a poor result.\n\n"
            f"Task: {task}\n\n"
            f"Latest outcome: {last_result}\n\n"
            "Review the recent conversation. Identify the root cause of the failure "
            "(e.g., wrong file path, missing dependency, incorrect assumption, tool misuse, "
            "premature stopping). Then produce a concise 2-3 sentence diagnosis and a "
            "corrected next action. Do not repeat the full task."
        )
        response = self.llm.chat(
            [
                {"role": "system", "content": reflection_prompt},
                {
                    "role": "user",
                    "content": "Recent conversation (last 10 messages): "
                    + self._summarize(messages),
                },
            ],
            tools=None,
        )
        return str(response.get("content", ""))

    def _summarize(self, messages: list[dict[str, Any]]) -> str:
        """Keep only the most recent messages to fit in context."""
        recent = messages[-10:]
        parts = []
        for msg in recent:
            role = msg.get("role", "unknown")
            content = msg.get("content", "")
            if isinstance(content, str):
                parts.append(f"{role}: {content[:300]}")
            else:
                parts.append(f"{role}: <non-text>")
        return "\n".join(parts)
