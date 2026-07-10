"""LLM client for DeepDesk."""

import json
from typing import Any

from openai import OpenAI


class LLMClient:
    """OpenAI-compatible client with DeepSeek backend. Falls back to mock mode."""

    def __init__(self, api_key: str | None, base_url: str, model: str) -> None:
        self.api_key = api_key
        self.base_url = base_url
        self.model = model
        self.mock = api_key is None or api_key.strip() == ""
        if not self.mock:
            self.client = OpenAI(api_key=api_key, base_url=base_url)

    def chat(
        self, messages: list[dict[str, str]], tools: list[dict[str, Any]] | None = None
    ) -> dict[str, Any]:
        if self.mock:
            return self._mock_response(messages, tools)
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,  # type: ignore[arg-type]
                tools=tools or [],  # type: ignore[arg-type]
                temperature=0.2,
            )
            return self._openai_to_dict(response.choices[0].message)
        except Exception as e:
            return {"role": "assistant", "content": f"LLM error: {e}"}

    def _openai_to_dict(self, message: Any) -> dict[str, Any]:
        result: dict[str, Any] = {"role": message.role, "content": message.content or ""}
        if getattr(message, "tool_calls", None):
            result["tool_calls"] = [
                {
                    "id": tc.id,
                    "type": tc.type,
                    "function": {
                        "name": tc.function.name,
                        "arguments": tc.function.arguments,
                    },
                }
                for tc in message.tool_calls
            ]
        return result

    def _mock_response(
        self, messages: list[dict[str, str]], tools: list[dict[str, Any]] | None = None
    ) -> dict[str, Any]:
        """Return a deterministic mock response for testing without API key."""
        last_msg = messages[-1]

        # Check history to decide next action.
        written_files = set()
        for msg in messages:
            if msg.get("role") == "tool" and msg.get("name") == "write_file":
                try:
                    result = json.loads(msg.get("content", "{}"))
                    written_files.add(result.get("path", ""))
                except json.JSONDecodeError:
                    pass

        user_msg = last_msg.get("content", "")

        # LRU Cache task
        if "LRU" in user_msg.upper() or "lru" in user_msg:
            if "lru_cache.py" not in written_files:
                return self._make_write_file_call("lru_cache.py", LRU_CACHE_CODE)
            if "tests/test_lru_cache.py" not in written_files:
                return self._make_write_file_call("tests/test_lru_cache.py", LRU_CACHE_TEST_CODE)
            if last_msg.get("role") == "tool":
                return {
                    "role": "assistant",
                    "content": "I've implemented the LRU Cache in `lru_cache.py` and written unit tests in `tests/test_lru_cache.py`. Run `pytest tests/test_lru_cache.py` to verify.",
                }

        # Fibonacci task
        if "fibonacci" in user_msg.lower():
            if "fibonacci.py" not in written_files:
                return self._make_write_file_call("fibonacci.py", FIBONACCI_CODE)
            if "tests/test_fibonacci.py" not in written_files:
                return self._make_write_file_call("tests/test_fibonacci.py", FIBONACCI_TEST_CODE)
            if last_msg.get("role") == "tool":
                return {
                    "role": "assistant",
                    "content": "I've created `fibonacci.py` with recursive and iterative implementations and added tests in `tests/test_fibonacci.py`.",
                }

        if last_msg.get("role") == "tool" and last_msg.get("name") == "write_file":
            return {
                "role": "assistant",
                "content": "Task completed. Please set DEEPSEEK_API_KEY for full agent capabilities.",
            }

        return {
            "role": "assistant",
            "content": "I received your request. Please set DEEPSEEK_API_KEY for full agent capabilities.",
        }

    def _make_write_file_call(self, path: str, content: str) -> dict[str, Any]:
        return {
            "role": "assistant",
            "content": "",
            "tool_calls": [
                {
                    "id": f"call_{path}",
                    "type": "function",
                    "function": {
                        "name": "write_file",
                        "arguments": json.dumps({"path": path, "content": content}),
                    },
                }
            ],
        }


LRU_CACHE_CODE = """from collections import OrderedDict


class LRUCache:
    def __init__(self, capacity: int):
        self.capacity = capacity
        self.cache = OrderedDict()

    def get(self, key: int) -> int:
        if key not in self.cache:
            return -1
        self.cache.move_to_end(key)
        return self.cache[key]

    def put(self, key: int, value: int) -> None:
        if key in self.cache:
            self.cache.move_to_end(key)
        self.cache[key] = value
        if len(self.cache) > self.capacity:
            self.cache.popitem(last=False)
"""

LRU_CACHE_TEST_CODE = """import pytest

from lru_cache import LRUCache


def test_basic_operations():
    cache = LRUCache(2)
    cache.put(1, 1)
    cache.put(2, 2)
    assert cache.get(1) == 1
    cache.put(3, 3)
    assert cache.get(2) == -1
    cache.put(4, 4)
    assert cache.get(1) == -1
    assert cache.get(3) == 3
    assert cache.get(4) == 4


def test_update_existing_key():
    cache = LRUCache(2)
    cache.put(1, 1)
    cache.put(1, 10)
    assert cache.get(1) == 10


def test_zero_capacity():
    cache = LRUCache(0)
    cache.put(1, 1)
    assert cache.get(1) == -1
"""

FIBONACCI_CODE = """def fibonacci_recursive(n: int) -> int:
    if n <= 1:
        return n
    return fibonacci_recursive(n - 1) + fibonacci_recursive(n - 2)


def fibonacci_iterative(n: int) -> int:
    if n <= 1:
        return n
    a, b = 0, 1
    for _ in range(2, n + 1):
        a, b = b, a + b
    return b
"""

FIBONACCI_TEST_CODE = """import pytest

from fibonacci import fibonacci_recursive, fibonacci_iterative


@pytest.mark.parametrize("func", [fibonacci_recursive, fibonacci_iterative])
def test_fibonacci_base_cases(func):
    assert func(0) == 0
    assert func(1) == 1


@pytest.mark.parametrize("func", [fibonacci_recursive, fibonacci_iterative])
def test_fibonacci_sequence(func):
    expected = [0, 1, 1, 2, 3, 5, 8, 13, 21, 34]
    for i, exp in enumerate(expected):
        assert func(i) == exp


def test_recursive_matches_iterative():
    for i in range(10):
        assert fibonacci_recursive(i) == fibonacci_iterative(i)
"""
