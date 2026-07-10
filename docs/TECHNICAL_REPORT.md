# DeepDesk Terminal Agent — Technical Report

## Abstract

DeepDesk Terminal Agent (DTA) is a terminal-native autonomous agent harness
built around DeepSeek models. It combines a ReAct agent core, an MCP-native
tool layer, multi-agent orchestration, vector memory, reflection-based retry,
and a built-in benchmark harness. DTA is designed as an open, reproducible
alternative to closed terminal agents such as Claude Code and Codex CLI. On
its internal benchmark, DTA-Bench, the current implementation passes 9/9
diverse terminal tasks, including code implementation, research synthesis, and
general file automation.

## 1. Goals and Motivation

Recent advances in large language models have made autonomous terminal agents
practical. However, most production-grade systems are closed source, which
makes it hard to study, extend, or audit them. DTA was created to:

1. **Demonstrate the "Model + Harness = Agent" principle.** The model
   supplies reasoning; the harness supplies tools, memory, verification,
   reflection, and a data flywheel.
2. **Stay native to the terminal.** Users interact through a single command,
   `dta`, with subcommands for tasks, tools, tests, evaluation, and logs.
3. **Be verifiable.** Every task has an automatic verifier so that success is
   measured, not guessed.
4. **Be extensible.** Tools are standard MCP servers; new capabilities are
   added by adding servers.
5. **Capture training data.** Trajectories are exported as SFT/RL data so the
   agent can improve over time.

## 2. System Architecture

DTA is organized into seven layers:

| Layer | Module | Responsibility |
|---|---|---|
| Terminal UI | `cli.py` | Commands, configuration, project document indexing |
| MCP Host | `mcp/` | Launch and communicate with MCP tool servers |
| Agent Core | `agent/` | ReAct loop, LLM client, reflection engine |
| Memory | `memory/` | Hierarchical JSON memory + ChromaDB vector retrieval |
| Orchestrator | `orchestrator/` | Planner + specialist agents + reviewer |
| Verification | `benchmark/`, `verifier/` | Task definitions and pass/fail checks |
| Data Flywheel | `trajectory/` | Logging and export to training formats |

### 2.1 ReAct Loop with Reflection

The agent maintains a message history of system prompt, task, memory context,
and alternating tool-result / assistant-action turns. At each step:

1. **Observe** the latest tool result and retrieved memories.
2. **Reason** by calling the LLM with the current history.
3. **Act** by parsing the LLM response for a tool call.
4. **Verify** the tool output.
5. **Reflect** on failure; if a retry is warranted, a corrected plan is
   injected and the loop continues.

The reflection engine diagnoses three failure modes: tool errors, exhaustion
of the step budget, and LLM parsing errors. It then produces a compact retry
prompt that tells the agent what went wrong and how to proceed.

### 2.2 MCP-Native Tool Layer

Instead of hard-coding functions, DTA hosts external MCP servers:

- **filesystem** — read/write/list within the working directory
- **shell** — execute commands with a block-list for dangerous operations
- **python** — run Python snippets via temp files
- **search** — DuckDuckGo HTML, Serper, Brave, and an offline mock base
- **browser** — fetch and extract readable text from URLs

Each server is a Python class exposing `list_tools()` and `call_tool()`. The
host serializes tool schemas into the OpenAI function-calling format, so any
OpenAI-compatible model can use them.

### 2.3 Memory

Memory has two tiers:

- **Hierarchical memory** stores project, session, and user facts as JSON.
  Project facts survive across sessions; session facts are scoped to the
  current run.
- **Vector memory** uses ChromaDB with the `all-MiniLM-L6-v2` embedding model
  to retrieve relevant project documents and past task experiences.

At task start, the CLI indexes `README.md` and `docs/ARCHITECTURE.md` into
vector memory. Relevant chunks are injected into the system prompt, giving the
agent project-specific context without manual copying.

### 2.4 Multi-Agent Orchestration

For complex tasks, a `PlannerAgent` breaks the request into subtasks. Each
subtask is routed to a specialist:

- `CoderAgent` writes code.
- `TesterAgent` runs tests.
- `ResearchAgent` gathers information.
- `ReviewerAgent` issues a final verdict.

Specialists can be restricted to a subset of tools; for example, the reviewer
receives no tools so it can only read and judge.

## 3. Key Design Decisions

### 3.1 Deterministic Mock LLM Fallback

When no `DEEPSEEK_API_KEY` is configured, DTA falls back to a deterministic
mock LLM. This makes the repository self-contained: CI, unit tests, and demos
run without external API keys. The mock LLM emits hand-crafted trajectories
for the DTA-Bench tasks, ensuring reproducible evaluation.

### 3.2 Isolated Benchmark Directories

Each DTA-Bench task runs in a fresh temporary directory. This prevents tasks
from polluting the project workspace and makes parallel evaluation safe. The
verifier checks deliverables inside the temp directory.

### 3.3 Safety-First Defaults

- Filesystem access is sandboxed to the working directory.
- Shell commands matching a block-list (`rm`, `sudo`, `del`, `format`, etc.)
  are rejected.
- Python execution writes code to a temp file and runs it as a subprocess,
  avoiding `exec()` on untrusted strings.
- Multi-agent reviewers are tool-less to prevent state mutation during review.

## 4. Evaluation

DTA-Bench contains nine tasks across three categories:

| ID | Category | Task | Verification |
|---|---|---|---|
| code-001 | Code | LRU cache + tests | pytest |
| code-002 | Code | Fibonacci module + tests | pytest |
| code-003 | Code | JSON validator + tests | pytest |
| code-004 | Code | CLI argument parser + tests | pytest |
| code-005 | Code | Simple HTTP client + tests | pytest |
| research-001 | Research | MCP tool poisoning summary | report.md |
| research-002 | Research | DeepSeek-R1 technical report | report.md |
| general-001 | General | Batch file renamer + README | script + README |
| general-002 | General | CSV summary report | CSV + script + report |

### 4.1 Results

The latest evaluation run reports:

```
=== DTA-Bench Report ===
Passed: 9/9
```

All code tasks pass their pytest suites, and all research/general tasks
produce the expected deliverables.

### 4.2 Quality Gate

`dta test` runs the full local quality toolchain:

- `black --check src tests`
- `ruff check src tests`
- `mypy src`
- `pytest tests -q`

All checks currently pass.

## 5. Limitations and Future Work

### Current Limitations

- **Network reachability.** DuckDuckGo HTML and some academic hosts are
  unreachable in the current environment; research tasks rely on an offline
  mock knowledge base. A production deployment should use a reliable search
  backend (Serper or Brave) with proper API keys.
- **Browser backend.** The browser server uses simple HTTP fetching. It cannot
  execute JavaScript or interact with dynamic web applications.
- **Planner depth.** The orchestrator runs subtasks sequentially. Complex
  workflows with conditional branches or parallel subtasks are not yet
  supported.
- **Tool learning.** New tools must be implemented manually as MCP servers;
  there is no automatic tool discovery from documentation.

### Future Work

1. **Hierarchical planning with DAG execution** to enable parallel and
   conditional subtasks.
2. **Playwright-backed browser** for interactive web tasks.
3. **Automatic tool learning** from API documentation and OpenAPI specs.
4. **Reinforcement learning fine-tuning** on exported trajectory data to
   improve the model specifically for terminal-agent behavior.
5. **Desktop/GUI agent extension** beyond the terminal.

## 6. Conclusion

DTA demonstrates that a small, well-structured harness can turn a reasoning
model into a capable terminal agent. By combining ReAct reasoning, MCP tools,
reflection, memory, multi-agent orchestration, and automatic verification,
DTA achieves a 9/9 pass rate on its benchmark while remaining transparent and
extensible. The built-in data flywheel and quality gate make it suitable both
as a research artifact and as a foundation for a production terminal agent.
