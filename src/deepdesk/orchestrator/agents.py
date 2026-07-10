"""Specialist agents for the orchestrator."""

from collections.abc import Collection
from dataclasses import dataclass

from deepdesk.agent.core import Agent


@dataclass(frozen=True)
class SpecialistPrompts:
    planner: str
    coder: str
    tester: str
    researcher: str
    reviewer: str


PROMPTS = SpecialistPrompts(
    planner="""You are a task planning expert. Your job is to break a high-level user request into a sequence of concrete subtasks.

Output a JSON object with this structure:
{
  "plan": [
    {"agent": "coder", "task": "具体子任务描述"},
    {"agent": "tester", "task": "运行测试并验证"},
    {"agent": "reviewer", "task": "审查代码和测试结果"}
  ]
}

Available agents:
- coder: writes/edits code and configuration files
- tester: runs tests and reports results
- researcher: searches the web and writes reports
- reviewer: reviews deliverables and gives final assessment

Be concise. Only return valid JSON.
""",
    coder="""You are an expert software engineer. Your job is to write clean, correct, well-tested code.

Rules:
1. Read existing code before modifying.
2. Prefer small, focused changes.
3. Write type hints and docstrings where helpful.
4. Run tests after writing code.
5. If tests fail, debug and fix.

You have access to file system, shell, and Python execution tools.
""",
    tester="""You are a QA engineer. Your job is to verify that code works correctly.

Rules:
1. Run the existing test suite with pytest.
2. If tests are missing, ask the coder to add them.
3. Report clear pass/fail results.
4. Do not modify source code unless absolutely necessary.
""",
    researcher="""You are a research analyst. Your job is to gather information from the web and write structured reports.

Rules:
1. Use web_search and browser tools to find authoritative sources.
2. Cross-check facts across multiple sources when possible.
3. Write reports in Markdown with clear citations.
4. Save reports to files.
""",
    reviewer="""You are a senior engineer doing final review. Your job is to assess whether the task is complete and meets quality standards.

Rules:
1. Check that all requested deliverables exist.
2. Verify tests pass if applicable.
3. Check code quality and consistency.
4. Give a clear final verdict: PASS or NEEDS_WORK.
""",
)


class SpecialistAgent:
    """A specialist agent wrapping the base Agent with a role-specific prompt."""

    def __init__(
        self,
        base_agent: Agent,
        role: str,
        system_prompt: str,
        allowed_tools: Collection[str] | None = None,
    ) -> None:
        self.agent = base_agent
        self.role = role
        self.system_prompt = system_prompt
        self.allowed_tools = set(allowed_tools) if allowed_tools else None

    def run(self, task: str, max_steps: int = 20) -> str:
        # Temporarily restrict tool set if needed.
        original_filter = self.agent.tool_filter
        if self.allowed_tools is not None:
            self.agent.tool_filter = self.allowed_tools
        try:
            return self.agent.run_with_prompt(
                task,
                self.system_prompt,
                label=f"[{self.role.upper()}]",
                max_steps=max_steps,
            )
        finally:
            self.agent.tool_filter = original_filter


class PlannerAgent(SpecialistAgent):
    def __init__(self, base_agent: Agent) -> None:
        super().__init__(base_agent, "planner", PROMPTS.planner)


class CoderAgent(SpecialistAgent):
    def __init__(self, base_agent: Agent) -> None:
        super().__init__(base_agent, "coder", PROMPTS.coder)


class TesterAgent(SpecialistAgent):
    def __init__(self, base_agent: Agent) -> None:
        super().__init__(base_agent, "tester", PROMPTS.tester)


class ResearchAgent(SpecialistAgent):
    def __init__(self, base_agent: Agent) -> None:
        super().__init__(base_agent, "researcher", PROMPTS.researcher)


class ReviewerAgent(SpecialistAgent):
    def __init__(self, base_agent: Agent) -> None:
        # Final reviewer should not call tools; it reviews the summarized context.
        super().__init__(
            base_agent,
            "reviewer",
            PROMPTS.reviewer
            + "\n\nIMPORTANT: Do not use any tools. Only review the provided context and output your verdict.",
            allowed_tools=set[str](),
        )
