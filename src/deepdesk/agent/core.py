"""ReAct agent core with reflection and retry."""

import json
import sys
from typing import Any

from rich.console import Console
from rich.markdown import Markdown

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]

from deepdesk.agent.llm import LLMClient
from deepdesk.agent.reflection import ReflectionEngine
from deepdesk.mcp.host import MCPHost
from deepdesk.memory import MemoryManager
from deepdesk.trajectory.logger import TrajectoryLogger

SYSTEM_PROMPT = """You are DeepDesk Terminal Agent, an autonomous coding and research assistant.
You operate in a terminal environment with access to tools via the Model Context Protocol (MCP).

Your job:
1. Understand the user's task.
2. Plan steps if needed.
3. Use tools to accomplish the task.
4. Verify results when possible.
5. Deliver a concise final answer.

When you need to use a tool, respond with a tool call in the exact format expected.
After receiving tool results, reason about the next step.
Be concise in your reasoning. Do not repeat the full file content in your final answer unless asked.

If web_search or browser_navigate returns an error or timeout, do not keep retrying the same source.
For research tasks, use the information you already have and write the requested report file directly.
"""

REFLECTION_HINT_PROMPT = """
A previous attempt did not succeed. The reflection below explains what went wrong and how to fix it.
Use this guidance when continuing the task.

Reflection:
{reflection}
"""


class Agent:
    """ReAct agent that interacts with MCP tools and can reflect on failures."""

    def __init__(
        self,
        llm: LLMClient,
        mcp_host: MCPHost,
        memory: MemoryManager,
        trajectory_logger: TrajectoryLogger | None = None,
        console: Console | None = None,
        enable_reflection: bool = True,
    ) -> None:
        self.llm = llm
        self.mcp_host = mcp_host
        self.memory = memory
        self.trajectory_logger = trajectory_logger
        self.console = console or Console()
        self.messages: list[dict[str, Any]] = []
        self.tool_filter: set[str] | None = None
        self.reflection_engine = ReflectionEngine(llm) if enable_reflection else None

    def run(self, task: str, max_steps: int = 20, max_retries: int = 1) -> str:
        return self.run_with_prompt(
            task,
            SYSTEM_PROMPT,
            label="Task",
            max_steps=max_steps,
            max_retries=max_retries,
        )

    def run_with_prompt(
        self,
        task: str,
        system_prompt: str,
        label: str | None = None,
        max_steps: int = 20,
        max_retries: int = 1,
    ) -> str:
        label = label or "Task"
        self.console.print(f"\n[bold cyan]{label}:[/bold cyan] {task}\n")

        reflection_hint = ""
        for attempt in range(max_retries + 1):
            result = self._run_once(
                task,
                system_prompt,
                label=label,
                max_steps=max_steps,
                reflection_hint=reflection_hint,
            )
            if not self._looks_stuck(result):
                self.memory.add_experience(task, result, success=True)
                return result

            if attempt < max_retries and self.reflection_engine is not None:
                self.console.print(
                    f"[yellow]Attempt {attempt + 1} did not complete. Reflecting...[/yellow]"
                )
                reflection_hint = self.reflection_engine.reflect(task, self.messages, result)
                self.console.print(f"[dim]Reflection: {reflection_hint[:300]}[/dim]")
                if self.trajectory_logger:
                    self.trajectory_logger.log_step(
                        observation={},
                        thought=reflection_hint,
                        action={"name": "reflect", "arguments": {}},
                        result={"reflection": reflection_hint},
                    )
            else:
                self.memory.add_experience(task, result, success=False)
                return result

        self.memory.add_experience(task, result, success=False)
        return result

    def _run_once(
        self,
        task: str,
        system_prompt: str,
        label: str,
        max_steps: int,
        reflection_hint: str,
    ) -> str:
        memory_context = self.memory.format_memories(task, top_k=3)
        self.messages = [
            {"role": "system", "content": system_prompt},
            {
                "role": "system",
                "content": f"Working directory: {self.memory.working_dir}\n{self.memory.get_project_context()}{memory_context}",
            },
        ]
        if reflection_hint:
            self.messages.append(
                {
                    "role": "system",
                    "content": REFLECTION_HINT_PROMPT.format(reflection=reflection_hint),
                }
            )
        self.messages.append({"role": "user", "content": task})

        if self.trajectory_logger:
            self.trajectory_logger.start(task=task, model=self.llm.model)

        final_result = ""

        for _step in range(max_steps):
            tools = self._build_tools_schema()
            response = self.llm.chat(self.messages, tools=tools)
            self.messages.append(response)

            thought = response.get("content", "")
            action = None

            if response.get("tool_calls"):
                for tool_call in response["tool_calls"]:
                    action = {
                        "id": tool_call["id"],
                        "name": tool_call["function"]["name"],
                        "arguments": tool_call["function"]["arguments"],
                    }
                    result = self._execute_tool(tool_call)
                    self.messages.append(
                        {
                            "role": "tool",
                            "tool_call_id": tool_call["id"],
                            "name": tool_call["function"]["name"],
                            "content": json.dumps(result, ensure_ascii=False),
                        }
                    )
                    if self.trajectory_logger:
                        self.trajectory_logger.log_step(
                            observation={},
                            thought=thought,
                            action=action,
                            result=result,
                        )
            else:
                content: str = response.get("content", "")
                self.console.print(Markdown(content))
                final_result = content
                if self.trajectory_logger:
                    self.trajectory_logger.finish(success=True, final_result=final_result)
                return content

        final_result = "Agent reached maximum steps without completing the task."
        if self.trajectory_logger:
            self.trajectory_logger.finish(success=False, final_result=final_result)
        return final_result

    def _looks_stuck(self, result: str) -> bool:
        """Return True if the result indicates the agent should retry."""
        stuck_markers = [
            "Agent reached maximum steps",
            "LLM error:",
        ]
        return any(marker in result for marker in stuck_markers)

    def _build_tools_schema(self) -> list[dict[str, Any]]:
        tools = self.mcp_host.list_tools()
        if self.tool_filter is not None:
            tools = [t for t in tools if t.name in self.tool_filter]
        return [
            {
                "type": "function",
                "function": {
                    "name": tool.name,
                    "description": tool.description,
                    "parameters": tool.parameters,
                },
            }
            for tool in tools
        ]

    def _execute_tool(self, tool_call: dict[str, Any]) -> dict[str, Any]:
        name = tool_call["function"]["name"]
        try:
            arguments = json.loads(tool_call["function"]["arguments"])
        except json.JSONDecodeError:
            return {"error": "Invalid JSON arguments"}

        self.console.print(f"[dim]🔧 {name}({json.dumps(arguments, ensure_ascii=False)})[/dim]")
        result = self.mcp_host.invoke(name, arguments)
        self._print_result(result)
        return result

    def _print_result(self, result: dict[str, Any]) -> None:
        if "error" in result:
            self.console.print(f"[red]Error: {result['error']}[/red]")
        elif "content" in result and isinstance(result["content"], str):
            snippet = result["content"][:300]
            if len(result["content"]) > 300:
                snippet += "..."
            self.console.print(f"[dim]{snippet}[/dim]")
        elif "stdout" in result:
            snippet = result["stdout"][:300]
            if len(result["stdout"]) > 300:
                snippet += "..."
            self.console.print(f"[dim]{snippet}[/dim]")
