# DTA Examples

This directory contains example tasks and usage patterns for DeepDesk Terminal Agent.

## Example Tasks

Run any of these with `dta`:

```bash
# Coding task
dta -t "Implement a function that returns the nth prime number and write pytest tests"

# Research task
dta -t "Research the pros and cons of async vs sync Python web frameworks and write a one-page report.md"

# General automation task
dta -t "Create a Python script that lists all files larger than 1MB in the current directory tree"

# Multi-agent mode
dta -m -t "Create a tiny URL shortener in Python with tests and a README"
```

## Batch Tasks

The `tasks.json` file contains a list of tasks that can be fed into the benchmark or used for regression testing.
