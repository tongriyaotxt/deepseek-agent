"""Benchmark evaluator for DeepDesk."""

import os
import shutil
import subprocess
import tempfile
from collections.abc import Callable
from dataclasses import dataclass

from rich.console import Console
from rich.table import Table

from deepdesk.agent.core import Agent
from deepdesk.benchmark.tasks import Task


@dataclass
class EvaluationResult:
    task_id: str
    task_name: str
    success: bool
    message: str
    steps: int


AgentFactory = Callable[[str], Agent]


class Evaluator:
    """Runs benchmark tasks in isolated temp directories and verifies results."""

    def __init__(self, agent_factory: AgentFactory, console: Console | None = None) -> None:
        self.agent_factory = agent_factory
        self.console = console or Console()

    def run_task(self, task: Task) -> EvaluationResult:
        # Each task runs in a fresh temp directory to avoid cross-contamination.
        tmpdir = tempfile.mkdtemp(prefix=f"dta_{task.id}_")
        try:
            agent = self.agent_factory(tmpdir)
            final_answer = agent.run(task.prompt, max_steps=20)
            success = self._verify_task(task, tmpdir)
            steps = len(agent.messages)
            return EvaluationResult(
                task_id=task.id,
                task_name=task.name,
                success=success,
                message=final_answer[:200],
                steps=steps,
            )
        finally:
            shutil.rmtree(tmpdir, ignore_errors=True)

    def _verify_task(self, task: Task, working_dir: str) -> bool:
        if task.verifier is not None:
            try:
                if not task.verifier(working_dir):
                    return False
            except Exception:
                return False

        if task.category == "code":
            tests_dir = os.path.join(working_dir, "tests")
            if os.path.exists(tests_dir):
                env = os.environ.copy()
                env["PYTHONPATH"] = working_dir + os.pathsep + env.get("PYTHONPATH", "")
                result = subprocess.run(
                    ["python", "-m", "pytest", tests_dir, "-q"],
                    cwd=working_dir,
                    capture_output=True,
                    text=True,
                    env=env,
                )
                return result.returncode == 0
        return True

    def run_all(self, tasks: list[Task], max_workers: int = 4) -> list[EvaluationResult]:
        from concurrent.futures import ThreadPoolExecutor, as_completed

        results: list[EvaluationResult] = []
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            futures = {executor.submit(self.run_task, task): task for task in tasks}
            for future in as_completed(futures):
                results.append(future.result())
        # Preserve original task order.
        results.sort(key=lambda r: next(i for i, t in enumerate(tasks) if t.id == r.task_id))
        return results

    def print_report(self, results: list[EvaluationResult]) -> None:
        total = len(results)
        passed = sum(1 for r in results if r.success)

        self.console.print("\n[bold]=== DTA-Bench Report ===[/bold]")
        self.console.print(f"Passed: {passed}/{total}\n")

        table = Table(show_header=True, header_style="bold magenta")
        table.add_column("Status")
        table.add_column("ID")
        table.add_column("Name")
        table.add_column("Steps")

        for r in results:
            status = "[green]PASS[/green]" if r.success else "[red]FAIL[/red]"
            table.add_row(status, r.task_id, r.task_name, str(r.steps))

        self.console.print(table)
        self.console.print()
