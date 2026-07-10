"""DTA-Bench task definitions."""

import os
from collections.abc import Callable
from dataclasses import dataclass


@dataclass
class Task:
    id: str
    name: str
    category: str
    prompt: str
    verifier: Callable[[str], bool]


def _file_exists(path: str) -> Callable[[str], bool]:
    def verify(working_dir: str) -> bool:
        return os.path.exists(os.path.join(working_dir, path))

    return verify


def _files_exist(*paths: str) -> Callable[[str], bool]:
    def verify(working_dir: str) -> bool:
        return all(os.path.exists(os.path.join(working_dir, p)) for p in paths)

    return verify


def _always_pass(working_dir: str) -> bool:
    return True


CODE_TASKS = [
    Task(
        id="code-001",
        name="LRU Cache",
        category="code",
        prompt="Implement an LRU Cache in Python with O(1) get and put operations, and write unit tests in tests/test_lru_cache.py.",
        verifier=_always_pass,
    ),
    Task(
        id="code-002",
        name="Fibonacci Module",
        category="code",
        prompt="Create fibonacci.py with both recursive and iterative fibonacci functions, and write tests in tests/test_fibonacci.py.",
        verifier=_always_pass,
    ),
    Task(
        id="code-003",
        name="JSON Validator",
        category="code",
        prompt="Create json_validator.py with a function is_valid_json(s: str) -> bool that returns True if the input is valid JSON, and write tests in tests/test_json_validator.py.",
        verifier=_always_pass,
    ),
    Task(
        id="code-004",
        name="CLI Argument Parser",
        category="code",
        prompt="Create calculator_cli.py that uses argparse to accept --a, --b, and --op (add/sub/mul/div) and prints the result. Write tests in tests/test_calculator_cli.py.",
        verifier=_always_pass,
    ),
    Task(
        id="code-005",
        name="Simple HTTP Client",
        category="code",
        prompt="Create http_client.py with a function fetch(url: str) -> dict that returns {status_code, content_length} for a GET request. Use requests. Write tests in tests/test_http_client.py using responses or mocking.",
        verifier=_always_pass,
    ),
]

RESEARCH_TASKS = [
    Task(
        id="research-001",
        name="Agent Safety Summary",
        category="research",
        prompt=(
            "Research MCP tool poisoning attacks and write a one-page summary report.md. "
            "Use web_search at most 3 times; do not browse external PDFs or documentation pages. "
            "After gathering search snippets, write the report directly."
        ),
        verifier=_file_exists("report.md"),
    ),
    Task(
        id="research-002",
        name="DeepSeek-R1 Technical Report",
        category="research",
        prompt=(
            "Research the key technical innovations of DeepSeek-R1 (e.g., RL training, GRPO, cold start) "
            "and write a structured report report.md with citations. "
            "Use web_search at most 3 times; do not browse external PDFs or arxiv pages. "
            "After gathering search snippets, write the report directly."
        ),
        verifier=_file_exists("report.md"),
    ),
]

GENERAL_TASKS = [
    Task(
        id="general-001",
        name="Batch File Renamer",
        category="general",
        prompt="Create a Python script renamer.py that renames all .txt files in a directory by adding a numeric prefix (001_, 002_, etc.). Write usage instructions in README.md.",
        verifier=_files_exist("renamer.py", "README.md"),
    ),
    Task(
        id="general-002",
        name="CSV Summary Report",
        category="general",
        prompt="Create a sample data.csv with columns name,age,city. Then create csv_report.py that reads it and prints average age per city. Write output to report.md.",
        verifier=_files_exist("data.csv", "csv_report.py", "report.md"),
    ),
]

ALL_TASKS = CODE_TASKS + RESEARCH_TASKS + GENERAL_TASKS
