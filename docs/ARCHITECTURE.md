# DeepDesk Terminal Agent — Architecture

## Design Philosophy

DeepDesk Terminal Agent (DTA) is built around the equation:

> **Model + Harness = Agent**

The model provides reasoning capability. The harness provides everything else: tools, memory, planning, verification, reflection, and a data flywheel. DTA targets the same space as **Claude Code** and **Codex CLI**: a terminal-native agent that completes real work through natural language.

## Layers

### 1. Terminal UI (`cli.py`)

The entry point is the terminal. Users can:
- Start an interactive session (`dta`)
- Run a single task (`dta -t "..."`)
- Use multi-agent mode (`dta -m -t "..."`)
- Inspect tools (`dta tools`)
- Run quality checks (`dta test`)
- Run benchmarks (`dta eval`)
- Export training data (`dta export`)
- View trajectory history (`dta logs`)

### 2. MCP Host (`mcp/`)

DTA treats every tool as an MCP (Model Context Protocol) server. This makes the tool layer:
- **Modular**: new tools are new servers
- **Standard**: compatible with the emerging MCP ecosystem
- **Secure**: each server runs with constrained permissions

Built-in servers:
- `FileSystemServer`: read/write/list files within the working directory
- `ShellServer`: execute shell commands with a blocked-command list
- `PythonServer`: execute Python code in a temp file
- `SearchServer`: web search with DuckDuckGo HTML, Serper, Brave, and offline fallback
- `BrowserServer`: browser navigation via `requests` with fast failure for unreachable hosts

### 3. Agent Core (`agent/`)

The core implements a **ReAct loop** with reflection:
1. Observe environment (tool results + retrieved memories)
2. Reason (LLM)
3. Act (tool call)
4. Reflect on failure and retry if needed
5. Repeat until task complete

Components:
- `LLMClient`: OpenAI-compatible client targeting DeepSeek API, with a deterministic mock fallback
- `Agent`: executes the ReAct loop, coordinates with memory, reflection, and the logger
- `ReflectionEngine`: diagnoses failures and produces corrected next-step plans

### 4. Memory (`memory/`)

Memory has two tiers:
- **Hierarchical memory** (`MemoryManager`): project, session, and user context persisted as JSON
- **Vector memory** (`VectorMemory`): ChromaDB-backed retrieval of project documents and task experiences

At task start, relevant memories are retrieved and injected into the system prompt. After task completion, the outcome is stored as a new experience, closing the learning loop.

### 5. Multi-Agent Orchestrator (`orchestrator/`)

For complex tasks, a `PlannerAgent` decomposes the request into subtasks, and specialist agents execute them sequentially:
- `CoderAgent`: writes and edits code
- `TesterAgent`: runs tests and reports results
- `ResearchAgent`: searches and synthesizes information
- `ReviewerAgent`: gives a final PASS/NEEDS_WORK verdict

Each specialist can be restricted to a subset of tools (e.g., reviewer gets read-only access).

### 6. Verification (`benchmark/`)

Verifiable execution is a first-class concern:
- Code tasks run `pytest` against generated tests
- Research/general tasks check expected deliverables
- `Evaluator` runs each benchmark task in an isolated temp directory
- `Evaluator.run_all()` executes tasks in parallel for faster feedback

### 7. Data Flywheel (`trajectory/`)

Every task execution produces a trajectory. Trajectories are:
- Logged to `.deepdesk/trajectories/`
- Exportable as SFT conversation data
- Exportable as RL preference/reward data

This closes the loop: real user tasks → trajectories → model training → better agent.

## Security Considerations

- File system access is constrained to the working directory; path escape attempts raise `PermissionError`
- Shell server blocks dangerous commands (`rm`, `sudo`, `del`, `format`, etc.)
- Python execution uses temp files, not `exec()`
- Browser server times out quickly and blocks consistently slow/unreachable hosts
- MCP servers can be individually permissioned via `tool_filter`
- Multi-agent reviewer runs with an empty tool set so it cannot mutate state

## Future Work

- Hierarchical planning with DAG execution and parallel subtasks
- Tool learning from documentation and API specs
- Real browser backend via Playwright for interactive web tasks
- Desktop/GUI agent extension (optional)
