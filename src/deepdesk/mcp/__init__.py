"""MCP-compatible tool layer for DeepDesk."""

from deepdesk.mcp.host import MCPHost
from deepdesk.mcp.servers.browser import BrowserServer
from deepdesk.mcp.servers.filesystem import FileSystemServer
from deepdesk.mcp.servers.python import PythonServer
from deepdesk.mcp.servers.search import SearchServer
from deepdesk.mcp.servers.shell import ShellServer

__all__ = [
    "MCPHost",
    "FileSystemServer",
    "ShellServer",
    "PythonServer",
    "SearchServer",
    "BrowserServer",
]
