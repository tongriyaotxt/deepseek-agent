"""MCP Host: discovers and dispatches tools."""

from typing import Any

from deepdesk.mcp.servers.base import MCPServer, ToolSchema


class MCPHost:
    """Central registry for all MCP tools."""

    def __init__(self) -> None:
        self.servers: list[MCPServer] = []
        self._tools: dict[str, MCPServer] = {}

    def register(self, server: MCPServer) -> None:
        self.servers.append(server)
        for tool in server.tools:
            if tool.name in self._tools:
                raise ValueError(f"Tool '{tool.name}' already registered")
            self._tools[tool.name] = server

    def list_tools(self) -> list[ToolSchema]:
        tools = []
        for server in self.servers:
            tools.extend(server.tools)
        return tools

    def get_tool(self, name: str) -> ToolSchema:
        for tool in self.list_tools():
            if tool.name == name:
                return tool
        raise KeyError(f"Tool '{name}' not found")

    def invoke(self, name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        server = self._tools.get(name)
        if server is None:
            return {"error": f"Tool '{name}' not found"}
        try:
            return server.invoke(name, arguments)
        except Exception as e:
            return {"error": str(e)}
