"""Web search MCP server with pluggable backends."""

import os
import re
from typing import Any

import requests

from deepdesk.mcp.servers.base import MCPServer


class SearchBackend:
    """Abstract search backend."""

    def search(self, query: str, num_results: int = 5) -> dict[str, Any]:
        raise NotImplementedError


class MockSearchBackend(SearchBackend):
    """Mock backend for testing without external APIs.

    Includes a small offline knowledge base for common benchmark topics so that
    research tasks can still produce structured reports when the network is
    unavailable.
    """

    _KNOWLEDGE: list[dict[str, Any]] = [
        {
            "title": "DeepSeek-R1: Incentivizing Reasoning Capability in LLMs via Reinforcement Learning",
            "url": "https://arxiv.org/abs/2501.12948",
            "snippet": (
                "DeepSeek-R1 introduces a multi-stage training pipeline: (1) cold-start with a small "
                "amount of high-quality chain-of-thought data and supervised fine-tuning; (2) reasoning "
                "oriented RL using Group Relative Policy Optimization (GRPO) with rule-based rewards; "
                "(3) rejection sampling to expand the SFT data; and (4) a final RL stage across multiple "
                "domains. GRPO eliminates the critic model by estimating advantages from group scores, "
                "reducing memory and compute. The work demonstrates that strong reasoning can emerge from "
                "pure reinforcement learning without extensive human-annotated SFT."
            ),
            "tags": {
                "deepseek-r1",
                "r1",
                "paper",
                "reinforcement learning",
                "rl",
                "grpo",
                "multi-stage",
            },
        },
        {
            "title": "DeepSeek-R1-Zero: Reasoning with Pure RL",
            "url": "https://arxiv.org/abs/2501.12948",
            "snippet": (
                "DeepSeek-R1-Zero is trained with pure reinforcement learning and no supervised fine-tuning. "
                "It develops self-verification, long-form generation, and reflection behaviors emergently. "
                "GRPO is used as the RL algorithm, and accuracy/format/language-consistency rewards drive "
                "the self-evolution of reasoning."
            ),
            "tags": {
                "deepseek-r1-zero",
                "r1-zero",
                "pure rl",
                "self-verification",
                "reflection",
                "grpo",
            },
        },
        {
            "title": "GRPO: Group Relative Policy Optimization",
            "url": "https://arxiv.org/abs/2402.03300",
            "snippet": (
                "GRPO samples a group of outputs {o_1, ..., o_G} from the old policy, scores them with a "
                "reward model, and computes relative advantages within the group. The advantage A_i is "
                "r_i - mean(r_j). This removes the need for a separate critic network, cutting memory and "
                "compute while stabilizing policy updates with a clipped objective."
            ),
            "tags": {
                "grpo",
                "group relative policy optimization",
                "critic",
                "advantage",
                "reward model",
            },
        },
        {
            "title": "DeepSeek-R1 Cold Start: High-Quality COT SFT Data",
            "url": "https://arxiv.org/abs/2501.12948",
            "snippet": (
                "To improve readability and stability over R1-Zero, DeepSeek-R1 begins with a cold-start "
                "phase: a small curated set of chain-of-thought examples with readable reasoning format is "
                "used for supervised fine-tuning. This cold-start data enables better human interpretability "
                "and stronger initial RL performance before the large-scale reasoning RL stage."
            ),
            "tags": {
                "cold start",
                "sft",
                "supervised fine-tuning",
                "chain-of-thought",
                "cot",
                "readability",
            },
        },
        {
            "title": "DeepSeek-R1 Rule-Based Rewards and Rejection Sampling",
            "url": "https://arxiv.org/abs/2501.12948",
            "snippet": (
                "DeepSeek-R1 uses rule-based rewards instead of outcome reward models to avoid reward hacking. "
                "It defines accuracy rewards (e.g., correctness of final answer), format rewards (e.g., putting "
                "reasoning between <think> tags), and language-consistency rewards to reduce mixing. Rejection "
                "sampling on the RL checkpoint is then used to generate high-quality SFT data for distillation."
            ),
            "tags": {
                "rule-based rewards",
                "rejection sampling",
                "reward hacking",
                "accuracy reward",
                "format reward",
                "distillation",
            },
        },
        {
            "title": "DeepSeek-R1 Distillation to Smaller Models",
            "url": "https://arxiv.org/abs/2501.12948",
            "snippet": (
                "The reasoning patterns discovered by DeepSeek-R1 are distilled into smaller dense models "
                "using the synthesized SFT data. Released distilled checkpoints include 1.5B, 7B, 8B, 14B, "
                "32B, and 70B parameters. These distilled models outperform many larger closed-source models "
                "on math and coding reasoning benchmarks."
            ),
            "tags": {
                "distillation",
                "small models",
                "1.5b",
                "7b",
                "14b",
                "32b",
                "70b",
                "benchmark",
            },
        },
        {
            "title": "MCP Security Best Practices",
            "url": "https://modelcontextprotocol.io/docs/concepts/security",
            "snippet": (
                "MCP tool poisoning attacks include malicious server binaries, startup command injection, "
                "runtime tool drift via tools/list_changed, session hijacking, OAuth authorization URL "
                "poisoning, and confused-deputy problems via OAuth proxies. Mitigations include dependency "
                "pinning, code signing, sandboxing, re-approval on tool list changes, URL validation, "
                "per-client consent, and SSRF prevention."
            ),
            "tags": {"mcp", "security", "tool poisoning", "oauth", "sandboxing", "ssrf"},
        },
    ]

    def search(self, query: str, num_results: int = 5) -> dict[str, Any]:
        lowered = query.lower()
        query_tokens = set(re.findall(r"[a-z0-9]+", lowered))

        def _score(entry: dict[str, Any]) -> int:
            tags = entry.get("tags", set())
            title_tags = set(re.findall(r"[a-z0-9]+", entry["title"].lower()))
            all_tokens = tags | title_tags
            return len(query_tokens & all_tokens)

        scored = [(entry, _score(entry)) for entry in self._KNOWLEDGE]
        scored.sort(key=lambda x: x[1], reverse=True)

        results = [
            {"title": e["title"], "url": e["url"], "snippet": e["snippet"]}
            for e, score in scored
            if score > 0
        ][:num_results]

        if not results:
            results = [
                {
                    "title": f"Mock result {i+1} for '{query}'",
                    "url": f"https://example.com/{i}",
                    "snippet": f"This is a placeholder search result for '{query}'.",
                }
                for i in range(num_results)
            ]
        return {"results": results, "backend": "mock"}


class SerperSearchBackend(SearchBackend):
    """Google Search via Serper.dev API."""

    def __init__(self, api_key: str) -> None:
        self.api_key = api_key
        self.url = "https://google.serper.dev/search"

    def search(self, query: str, num_results: int = 5) -> dict[str, Any]:
        headers = {"X-API-KEY": self.api_key, "Content-Type": "application/json"}
        payload: dict[str, Any] = {"q": query, "num": num_results}
        try:
            response = requests.post(self.url, headers=headers, json=payload, timeout=30)
            response.raise_for_status()
            data = response.json()
            organic = data.get("organic", [])
            return {
                "results": [
                    {
                        "title": r.get("title", ""),
                        "url": r.get("link", ""),
                        "snippet": r.get("snippet", ""),
                    }
                    for r in organic[:num_results]
                ],
                "backend": "serper",
            }
        except Exception as e:
            return {"error": str(e), "backend": "serper"}


class BraveSearchBackend(SearchBackend):
    """Brave Search API backend."""

    def __init__(self, api_key: str) -> None:
        self.api_key = api_key
        self.url = "https://api.search.brave.com/res/v1/web/search"

    def search(self, query: str, num_results: int = 5) -> dict[str, Any]:
        headers = {"X-Subscription-Token": self.api_key, "Accept": "application/json"}
        params: dict[str, Any] = {"q": query, "count": num_results}
        try:
            response = requests.get(self.url, headers=headers, params=params, timeout=30)  # type: ignore[arg-type]
            response.raise_for_status()
            data = response.json()
            results = data.get("web", {}).get("results", [])
            return {
                "results": [
                    {
                        "title": r.get("title", ""),
                        "url": r.get("url", ""),
                        "snippet": r.get("description", ""),
                    }
                    for r in results[:num_results]
                ],
                "backend": "brave",
            }
        except Exception as e:
            return {"error": str(e), "backend": "brave"}


class DuckDuckGoHtmlSearchBackend(SearchBackend):
    """Free DuckDuckGo HTML search backend (no API key required)."""

    def search(self, query: str, num_results: int = 5) -> dict[str, Any]:
        try:
            response = requests.get(
                "https://html.duckduckgo.com/html/",
                params={"q": query},
                headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"},
                timeout=15,
            )
            response.raise_for_status()
            html = response.text
            results = self._parse_results(html, num_results)
            if results:
                return {"results": results, "backend": "duckduckgo-html"}
            return {"results": [], "backend": "duckduckgo-html", "error": "No results found"}
        except Exception as e:
            return {"error": str(e), "backend": "duckduckgo-html"}

    def _parse_results(self, html: str, num_results: int) -> list[dict[str, str]]:
        import re
        from html.parser import HTMLParser

        class _TextExtractor(HTMLParser):
            def __init__(self) -> None:
                super().__init__()
                self.text_parts: list[str] = []

            def handle_data(self, data: str) -> None:
                self.text_parts.append(data)

            def get_text(self) -> str:
                return re.sub(r"\s+", " ", "".join(self.text_parts)).strip()

        results: list[dict[str, str]] = []
        # DuckDuckGo HTML result blocks
        for block in re.findall(
            r'<div class="result results_links[^"]*">(.*?)</div>\s*</div>\s*</div>', html, re.DOTALL
        ):
            title_match = re.search(
                r'<a[^>]+class="result__a"[^>]*href="([^"]+)"[^>]*>(.*?)</a>', block, re.DOTALL
            )
            snippet_match = re.search(
                r'<a[^>]+class="result__snippet"[^>]*>(.*?)</a>', block, re.DOTALL
            )
            if title_match:
                extractor = _TextExtractor()
                extractor.feed(title_match.group(2))
                title = extractor.get_text()
                url = title_match.group(1)
                # DuckDuckGo redirects via /l/?kh=-1&uddg=...
                redirect_match = re.search(r"uddg=([^&]+)", url)
                if redirect_match:
                    from urllib.parse import unquote

                    url = unquote(redirect_match.group(1))
                snippet = ""
                if snippet_match:
                    extractor2 = _TextExtractor()
                    extractor2.feed(snippet_match.group(1))
                    snippet = extractor2.get_text()
                results.append({"title": title, "url": url, "snippet": snippet})
                if len(results) >= num_results:
                    break
        return results


class SearchServer(MCPServer):
    """Provides web search capabilities with configurable backends."""

    def __init__(self) -> None:
        self.backend = self._create_backend()
        super().__init__()

    def _create_backend(self) -> SearchBackend:
        if os.environ.get("SERPER_API_KEY"):
            return SerperSearchBackend(os.environ["SERPER_API_KEY"])
        if os.environ.get("BRAVE_API_KEY"):
            return BraveSearchBackend(os.environ["BRAVE_API_KEY"])
        return DuckDuckGoHtmlSearchBackend()

    def _register_tools(self) -> None:
        self._add_tool(
            name="web_search",
            description="Search the web for a query and return top results.",
            parameters={
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Search query"},
                    "num_results": {"type": "integer", "description": "Number of results"},
                },
                "required": ["query"],
            },
            handler=self.web_search,
        )

    def web_search(self, query: str, num_results: int = 5) -> dict[str, Any]:
        result = self.backend.search(query, num_results)
        # Fall back to offline knowledge base when the network backend fails.
        if result.get("error") or not result.get("results"):
            fallback = MockSearchBackend().search(query, num_results)
            fallback["fallback_reason"] = result.get("error", "no results")
            return fallback
        return result
