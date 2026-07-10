# Contributing to DeepDesk Terminal Agent

Thank you for your interest in improving DTA! This document covers how to set up the project, run checks, and submit changes.

## Development Setup

```bash
# Clone the repository
git clone <repo-url>
cd deepseek-agent

# Create a virtual environment
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate

# Install in editable mode with dev dependencies
pip install -e ".[dev]"
```

## Environment Configuration

Copy `.env.example` to `.env` and set your DeepSeek API key:

```bash
DEEPSEEK_API_KEY=sk-...
```

If no key is provided, DTA falls back to a deterministic mock LLM for testing and CI.

## Running Checks

Use the built-in quality gate:

```bash
dta test
```

This runs:
- `black --check src tests`
- `ruff check src tests`
- `mypy src`
- `pytest tests -q`

You can also run individual tools:

```bash
python -m black src tests
python -m ruff check src tests --fix
python -m mypy src
python -m pytest tests -q
```

## Running Benchmarks

```bash
# Run all DTA-Bench tasks (parallel execution)
dta eval

# Run a single task
dta eval --task-id code-001
```

## Project Conventions

- Python 3.10+ with type hints
- Formatting: `black` with 100-character line length
- Linting: `ruff` with isort, pyupgrade, and pycodestyle rules
- Type checking: `mypy`
- Tests: `pytest`
- Keep functions small and well-documented
- Add tests for new agent/tool behavior when feasible

## Pre-commit Hooks

Install pre-commit hooks to catch issues before pushing:

```bash
pre-commit install
pre-commit run --all-files
```

## Submitting Changes

1. Create a feature branch
2. Make your changes
3. Run `dta test` and ensure all checks pass
4. Add or update tests and documentation as needed
5. Open a pull request with a clear description of the change and motivation

## Code of Conduct

Be respectful, constructive, and inclusive in all interactions.
