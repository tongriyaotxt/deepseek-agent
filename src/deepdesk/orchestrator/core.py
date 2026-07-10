"""Multi-agent orchestrator for DeepDesk."""

import json
from typing import Any

from rich.console import Console

from deepdesk.agent.core import Agent
from deepdesk.orchestrator.agents import (
    CoderAgent,
    PlannerAgent,
    ResearchAgent,
    ReviewerAgent,
    TesterAgent,
)


class Orchestrator:
    """Coordinates specialist agents to complete complex tasks."""

    def __init__(self, base_agent: Agent, console: Console | None = None) -> None:
        self.base_agent = base_agent
        self.console = console or Console()
        self.agents = {
            "coder": CoderAgent(base_agent),
            "tester": TesterAgent(base_agent),
            "researcher": ResearchAgent(base_agent),
            "reviewer": ReviewerAgent(base_agent),
        }
        self.planner = PlannerAgent(base_agent)

    def run(self, task: str, max_steps: int = 20) -> str:
        self.console.print(f"\n[bold green]ORCHESTRATOR[/bold green] {task}\n")

        # Step 1: Plan
        plan_result = self.planner.run(
            f"Create a plan for the following task. Return only JSON.\n\nTask: {task}",
            max_steps=5,
        )
        plan = self._parse_plan(plan_result)
        if not plan:
            # Fallback to single-agent execution.
            return self.base_agent.run(task, max_steps=max_steps)

        self.console.print("[bold]Plan:[/bold]")
        for i, step in enumerate(plan, 1):
            self.console.print(f"  {i}. [{step['agent']}] {step['task']}")
        self.console.print()

        # Step 2: Execute plan steps sequentially with summarized context.
        summaries: list[str] = []
        for step in plan:
            agent_name = step["agent"]
            subtask = step["task"]
            agent = self.agents.get(agent_name)
            if agent is None:
                self.console.print(f"[yellow]Unknown agent '{agent_name}', skipping.[/yellow]")
                continue

            context = self._build_context(task, summaries)
            full_task = f"{context}\nCurrent step: {subtask}"
            result = agent.run(full_task, max_steps=max_steps)
            summaries.append(f"[{agent_name}] {subtask}: {self._summarize(result)}")

        # Step 3: Final review.
        review_context = self._build_context(task, summaries)
        review_task = (
            f"Review the completed task and give a PASS/NEEDS_WORK verdict.\n\n{review_context}"
        )
        return self.agents["reviewer"].run(review_task, max_steps=2)

    def _build_context(self, original_task: str, summaries: list[str]) -> str:
        parts = [f"Original task: {original_task}", "Progress so far:"]
        if summaries:
            parts.extend(f"- {s}" for s in summaries)
        else:
            parts.append("- No steps completed yet.")
        return "\n".join(parts)

    def _summarize(self, text: str, max_len: int = 300) -> str:
        text = text.strip().replace("\n", " ")
        if len(text) <= max_len:
            return text
        return text[:max_len].rsplit(" ", 1)[0] + "..."

    def _parse_plan(self, plan_text: str) -> list[dict[str, Any]] | None:
        """Extract JSON plan from planner output."""
        text = plan_text.strip()
        if "```json" in text:
            text = text.split("```json")[1].split("```")[0].strip()
        elif "```" in text:
            text = text.split("```")[1].split("```")[0].strip()

        try:
            data = json.loads(text)
            plan = data.get("plan", [])
            if isinstance(plan, list) and plan:
                return plan
        except json.JSONDecodeError:
            pass

        try:
            data = json.loads(plan_text)
            plan = data.get("plan", [])
            if isinstance(plan, list) and plan:
                return plan
        except json.JSONDecodeError:
            pass

        return None
