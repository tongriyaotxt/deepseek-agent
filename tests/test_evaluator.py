"""Tests for benchmark evaluator."""

import tempfile

import pytest

from deepdesk.agent.core import Agent
from deepdesk.agent.llm import LLMClient
from deepdesk.benchmark.evaluator import Evaluator
from deepdesk.benchmark.tasks import Task
from deepdesk.mcp.host import MCPHost
from deepdesk.mcp.servers.filesystem import FileSystemServer
from deepdesk.mcp.servers.shell import ShellServer
from deepdesk.memory import MemoryManager


@pytest.fixture
def agent_factory():
    def make_agent(working_dir: str) -> Agent:
        host = MCPHost()
        host.register(FileSystemServer(working_dir))
        host.register(ShellServer(working_dir))
        llm = LLMClient(api_key=None, base_url="https://api.deepseek.com", model="mock")
        memory = MemoryManager(working_dir)
        return Agent(llm=llm, mcp_host=host, memory=memory)

    return make_agent


def test_evaluator_runs_task(agent_factory):
    with tempfile.TemporaryDirectory():
        evaluator = Evaluator(agent_factory)
        task = Task(
            id="test-001",
            name="Write file",
            category="general",
            prompt="Create a file named output.txt with content 'hello'.",
            verifier=lambda wd: __import__("os").path.exists(
                __import__("os").path.join(wd, "output.txt")
            ),
        )
        result = evaluator.run_task(task)
        assert result.task_id == "test-001"
        # Mock LLM won't create the file, so success should be False.
        assert result.success is False
