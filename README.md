# DeepDesk Terminal Agent (DTA)

A terminal-native, MCP-powered autonomous agent harness for DeepSeek models.

> **Model + Harness = Agent**

DTA turns natural-language tasks into verified deliverables: you type a task in your terminal, and the agent plans, executes, reflects on failures, and delivers results. It is designed as an open, reproducible alternative to closed terminal agents such as Claude Code and Codex CLI.

## Features

- 🖥️ **Terminal-native UX** — start with `dta` in any project directory
- 🔧 **MCP-native tool layer** — tools are modular MCP servers (filesystem, shell, python, search, browser)
- 🤖 **Multi-agent orchestration** — Planner + Coder + Tester + Researcher + Reviewer
- 🧠 **ReAct agent core** — reasoning + acting loop with tool use
- 🔁 **Reflection & retry** — automatic diagnosis and recovery when the agent gets stuck
- 🧠 **Long-term memory** — ChromaDB-backed vector memory for project knowledge and task experience
- 📝 **Trajectory logging** — every execution is recorded for analysis and training
- 🔄 **Data flywheel** — export trajectories as SFT/RL training data
- 📊 **Benchmark harness** — `DTA-Bench` with 9 real terminal tasks
- 🔒 **Safety-first** — path sandboxing, blocked shell commands, tool filtering
- 🚀 **DeepSeek-optimized** — OpenAI-compatible API client for DeepSeek-V3 / R1
- ✅ **Built-in quality gate** — `dta test` runs format, lint, type-check, and unit tests

## Architecture

```
Terminal UI (dta)
    |
Orchestrator (Planner + Specialist Agents)
    |
Agent Core (ReAct + Reflection + Memory)
    |
MCP Host (filesystem / shell / python / search / browser)
    |
Verification + Trajectory Logger + Data Flywheel
```

## Quick Start

```bash
# Create and activate a virtual environment (recommended)
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# macOS/Linux:
source .venv/bin/activate

# Install in editable mode
pip install -e ".[dev]"

# Configure your DeepSeek API key
# Get your key at: https://platform.deepseek.com/api_keys
cp .env.example .env  # Windows: copy .env.example .env
# Edit .env and set DEEPSEEK_API_KEY=sk-...
```

After activation, the `dta` command is available. On Windows you can also
invoke it directly without activating the environment:

```powershell
.\.venv\Scripts\dta
```

### Common commands

```bash
# Start interactive session
dta

# Or run a single task
dta -t "Implement an LRU cache in Python and write unit tests in tests/test_lru_cache.py"

# Use multi-agent orchestration
dta -m -t "Create a hello.py and write a pytest test for it"

# List available tools
dta tools

# Run quality checks
dta test

# Run benchmark
dta eval

# Export trajectories as training data
dta export

# View recorded trajectories
dta logs
```

## DTA-Bench

A benchmark of 9 real terminal tasks, run in isolated temp directories:

| ID | Task | Category | Verification |
|---|---|---|---|
| code-001 | Implement LRU Cache | Code | deliverable + pytest |
| code-002 | Fibonacci module | Code | deliverable + pytest |
| code-003 | JSON validator | Code | deliverable + pytest |
| code-004 | CLI argument parser | Code | deliverable + pytest |
| code-005 | Simple HTTP client | Code | deliverable + pytest |
| research-001 | MCP tool poisoning summary | Research | report.md exists |
| research-002 | DeepSeek-R1 technical report | Research | report.md exists |
| general-001 | Batch file renamer | General | script + README exist |
| general-002 | CSV summary report | General | CSV + script + report exist |

Run all tasks:

```bash
dta eval
```

Run a single task:

```bash
dta eval --task-id code-001
```

## Search & Browser Backends

Search supports multiple backends via environment variables:

```bash
# DuckDuckGo HTML (default, no key required; falls back to mock offline knowledge base if unreachable)
# Serper.dev
set SERPER_API_KEY=your-key
# Brave Search
set BRAVE_API_KEY=your-key
```

Browser uses `requests` to fetch and extract readable text from web pages. Slow or unreachable hosts (e.g., arxiv.org, github.com) fail fast so the agent can rely on search snippets or its own knowledge.

## Project Structure

```
src/deepdesk/
├── agent/          # Agent core, LLM client, reflection
├── benchmark/      # DTA-Bench tasks and evaluator
├── memory/         # Hierarchical and vector memory
├── mcp/            # MCP Host and built-in servers
├── orchestrator/   # Multi-agent coordination
├── trajectory/     # Trajectory logging and export
├── utils/          # Configuration
└── cli.py          # Terminal interface
```

## Development

```bash
# Run all quality checks
dta test

# Or run them individually
python -m black --check src tests
python -m ruff check src tests
python -m mypy src
python -m pytest tests -q
```

CI is configured in `.github/workflows/ci.yml` and runs on Python 3.10, 3.11, and 3.12.

## Roadmap

- [x] Terminal MVP, MCP Host, ReAct Agent, trajectory logging
- [x] DTA-Bench, verifier system, data export
- [x] Multi-agent orchestration
- [x] Reflection & retry
- [x] Long-term vector memory with ChromaDB
- [x] Unified quality gate (`dta test`) and CI
- [ ] Hierarchical planning with DAG execution
- [ ] Tool learning from documentation
- [ ] Web UI / desktop packaging

## License

MIT
