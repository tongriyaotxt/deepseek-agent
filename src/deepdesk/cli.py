"""Command-line interface for DeepDesk Terminal Agent."""

import os
import sys

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]

import click
from rich.console import Console
from rich.panel import Panel
from rich.text import Text

from deepdesk.agent.core import Agent
from deepdesk.agent.llm import LLMClient
from deepdesk.benchmark.evaluator import Evaluator
from deepdesk.benchmark.tasks import ALL_TASKS
from deepdesk.mcp.host import MCPHost
from deepdesk.mcp.servers.browser import BrowserServer
from deepdesk.mcp.servers.filesystem import FileSystemServer
from deepdesk.mcp.servers.python import PythonServer
from deepdesk.mcp.servers.search import SearchServer
from deepdesk.mcp.servers.shell import ShellServer
from deepdesk.memory import MemoryManager
from deepdesk.orchestrator.core import Orchestrator
from deepdesk.trajectory.exporter import TrajectoryExporter
from deepdesk.trajectory.logger import TrajectoryLogger
from deepdesk.utils.config import Config

console = Console()


def _index_project_documents(working_dir: str, memory: MemoryManager) -> None:
    """Index README and docs into long-term vector memory."""
    for filename in ("README.md", "docs/ARCHITECTURE.md"):
        path = os.path.join(working_dir, filename)
        if os.path.isfile(path):
            try:
                with open(path, encoding="utf-8") as f:
                    memory.add_project_document(filename, f.read())
            except Exception:
                pass


def create_agent(working_dir: str) -> Agent:
    config = Config.from_env(working_dir)
    mcp_host = MCPHost()
    mcp_host.register(FileSystemServer(config.working_dir))
    mcp_host.register(ShellServer(config.working_dir))
    mcp_host.register(PythonServer(config.working_dir))
    mcp_host.register(SearchServer())
    mcp_host.register(BrowserServer())

    llm = LLMClient(
        api_key=config.deepseek_api_key,
        base_url=config.deepseek_base_url,
        model=config.default_model,
    )
    memory = MemoryManager(config.working_dir)
    _index_project_documents(config.working_dir, memory)
    trajectory_logger = TrajectoryLogger(config.working_dir)
    return Agent(
        llm=llm,
        mcp_host=mcp_host,
        memory=memory,
        trajectory_logger=trajectory_logger,
        console=console,
    )


@click.group(invoke_without_command=True)
@click.option("--working-dir", "-C", default=".", help="Working directory")
@click.option("--task", "-t", default=None, help="Single task to execute")
@click.option("--multi-agent", "-m", is_flag=True, help="Use multi-agent orchestration")
@click.option("--max-retries", "-r", default=1, help="Max reflection retries for a task")
@click.pass_context
def cli(
    ctx: click.Context,
    working_dir: str,
    task: str | None,
    multi_agent: bool,
    max_retries: int,
) -> None:
    """DeepDesk Terminal Agent — type natural language tasks in your terminal."""
    if ctx.invoked_subcommand is not None:
        return

    agent = create_agent(working_dir)

    if task:
        if multi_agent:
            orchestrator = Orchestrator(agent)
            orchestrator.run(task)
        else:
            agent.run(task, max_retries=max_retries)
        return

    _print_banner()
    while True:
        try:
            user_input = console.input("[bold green]dta>[/bold green] ")
        except (EOFError, KeyboardInterrupt):
            console.print("\n[dim]Goodbye.[/dim]")
            break

        user_input = user_input.strip()
        if not user_input:
            continue
        if user_input in {"exit", "quit", "/quit"}:
            console.print("[dim]Goodbye.[/dim]")
            break

        if multi_agent:
            Orchestrator(agent).run(user_input)
        else:
            agent.run(user_input, max_retries=max_retries)


def _print_banner() -> None:
    title = Text("DeepDesk Terminal Agent", style="bold cyan")
    subtitle = Text("Model + Harness = Agent", style="dim")
    console.print(Panel(f"{title}\n{subtitle}", border_style="cyan", safe_box=True))
    console.print("Type a task and press Enter. Use 'exit' to quit.\n")


@cli.command()
@click.option("--working-dir", "-C", default=".")
def tools(working_dir: str) -> None:
    """List available MCP tools."""
    agent = create_agent(working_dir)
    console.print("[bold]Available tools:[/bold]")
    for tool in agent.mcp_host.list_tools():
        console.print(f"  - {tool.name}: {tool.description}")


@cli.command("logs")
@click.option("--working-dir", "-C", default=".")
def logs(working_dir: str) -> None:
    """List recorded trajectories."""
    logger = TrajectoryLogger(os.path.abspath(working_dir))
    files = logger.list_trajectories()
    if not files:
        console.print("[dim]No trajectories recorded yet.[/dim]")
        return
    console.print(f"[bold]Trajectories in {working_dir}/.deepdesk/trajectories:[/bold]")
    for name in files:
        console.print(f"  - {name}")


@cli.command("eval")
@click.option("--task-id", default=None, help="Run a single task by ID")
def eval_command(task_id: str | None) -> None:
    """Run DTA-Bench evaluation."""

    def agent_factory(working_dir: str) -> Agent:
        return create_agent(working_dir)

    evaluator = Evaluator(agent_factory)
    tasks = [t for t in ALL_TASKS if task_id is None or t.id == task_id]
    if not tasks:
        console.print(f"[red]Task '{task_id}' not found.[/red]")
        return
    results = evaluator.run_all(tasks)
    evaluator.print_report(results)


@cli.command("test")
@click.option("--working-dir", "-C", default=".")
def test_command(working_dir: str) -> None:
    """Run all quality checks (format, lint, type-check, tests)."""
    import subprocess

    working_dir = os.path.abspath(working_dir)
    python = sys.executable
    checks = [
        ("black --check", [python, "-m", "black", "--check", "src", "tests"]),
        ("ruff check", [python, "-m", "ruff", "check", "src", "tests"]),
        ("mypy", [python, "-m", "mypy", "src"]),
        ("pytest", [python, "-m", "pytest", "tests", "-q"]),
    ]

    all_passed = True
    for name, cmd in checks:
        console.print(f"[bold]Running {name}...[/bold]")
        result = subprocess.run(cmd, cwd=working_dir, capture_output=True, text=True)
        if result.returncode == 0:
            console.print(f"  [green]✓ {name} passed[/green]")
        else:
            all_passed = False
            console.print(f"  [red]✗ {name} failed[/red]")
            console.print(result.stdout or result.stderr)

    if all_passed:
        console.print("\n[bold green]All checks passed.[/bold green]")
    else:
        console.print("\n[bold red]Some checks failed.[/bold red]")
        raise click.ClickException("Quality checks failed.")


@cli.command("export")
@click.option("--working-dir", "-C", default=".")
@click.option("--format", "fmt", default="all", type=click.Choice(["sft", "rl", "all"]))
def export_command(working_dir: str, fmt: str) -> None:
    """Export recorded trajectories as training data."""
    working_dir = os.path.abspath(working_dir)
    traj_dir = os.path.join(working_dir, ".deepdesk", "trajectories")
    out_dir = os.path.join(working_dir, ".deepdesk", "training_data")
    exporter = TrajectoryExporter(traj_dir, out_dir)

    logger = TrajectoryLogger(working_dir)
    files = logger.list_trajectories()
    if not files:
        console.print("[dim]No trajectories to export.[/dim]")
        return

    trajectories = []
    for name in files:
        traj_id = name.replace(".json", "")
        traj = logger.load(traj_id)
        if traj:
            trajectories.append(traj)

    exported: dict[str, list[str]] = {"sft": [], "rl": []}
    for traj in trajectories:
        if fmt in ("sft", "all"):
            exported["sft"].append(exporter.export_sft(traj))
        if fmt in ("rl", "all"):
            exported["rl"].append(exporter.export_rl(traj))

    console.print(f"[bold]Exported {len(trajectories)} trajectories to {out_dir}:[/bold]")
    console.print(f"  SFT samples: {len(exported['sft'])}")
    console.print(f"  RL samples: {len(exported['rl'])}")


def main() -> None:
    cli()


if __name__ == "__main__":
    main()
