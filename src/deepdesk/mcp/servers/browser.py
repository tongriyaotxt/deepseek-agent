"""Browser MCP server with basic web page fetching."""

import re
from html.parser import HTMLParser
from typing import Any

import requests

from deepdesk.mcp.servers.base import MCPServer


class TextExtractor(HTMLParser):
    """Extract readable text from HTML."""

    def __init__(self) -> None:
        super().__init__()
        self.text_parts: list[str] = []
        self.skip = 0
        self.skip_tags = {"script", "style", "nav", "footer", "header", "aside"}

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in self.skip_tags:
            self.skip += 1

    def handle_endtag(self, tag: str) -> None:
        if tag in self.skip_tags and self.skip > 0:
            self.skip -= 1

    def handle_data(self, data: str) -> None:
        if self.skip == 0:
            self.text_parts.append(data)

    def get_text(self) -> str:
        text = " ".join(self.text_parts)
        text = re.sub(r"\s+", " ", text)
        return text.strip()


class BrowserServer(MCPServer):
    """Provides browser navigation and page text extraction."""

    def _register_tools(self) -> None:
        self._add_tool(
            name="browser_navigate",
            description="Navigate to a URL and return page title and text.",
            parameters={
                "type": "object",
                "properties": {
                    "url": {"type": "string", "description": "URL to navigate to"},
                },
                "required": ["url"],
            },
            handler=self.browser_navigate,
        )

    def browser_navigate(self, url: str) -> dict[str, Any]:
        # Some hosts are consistently slow or unreachable in this environment;
        # fail fast and let the agent rely on search snippets / internal knowledge.
        blocked_hosts = {"arxiv.org", "github.com", "raw.githubusercontent.com"}
        from urllib.parse import urlparse

        host = urlparse(url).hostname or ""
        if any(h in host for h in blocked_hosts):
            return {
                "error": f"{host} is not reachable in this environment. Rely on search snippets or write the report from your knowledge.",
                "url": url,
            }
        try:
            response = requests.get(
                url,
                timeout=10,
                headers={
                    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
                },
            )
            response.raise_for_status()
            html = response.text

            # Extract title.
            title_match = re.search(r"<title[^>]*>(.*?)</title>", html, re.IGNORECASE | re.DOTALL)
            title = title_match.group(1).strip() if title_match else "No title"

            # Extract text.
            extractor = TextExtractor()
            extractor.feed(html)
            text = extractor.get_text()

            # Limit text length to avoid huge context.
            max_len = 8000
            if len(text) > max_len:
                text = text[:max_len] + "\n...[truncated]"

            return {"url": url, "title": title, "text": text}
        except Exception as e:
            return {"error": str(e), "url": url}
