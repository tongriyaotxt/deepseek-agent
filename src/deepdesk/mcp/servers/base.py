"""Base classes for MCP servers."""

from abc import ABC, abstractmethod
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class ToolSchema:
    name: str
    description: str
    parameters: dict[str, Any]


class MCPServer(ABC):
    """Base class for an MCP server exposing a set of tools."""

    def __init__(self) -> None:
        self._handlers: dict[str, Callable[..., dict[str, Any]]] = {}
        self._schemas: list[ToolSchema] = []
        self._register_tools()

    @property
    def tools(self) -> list[ToolSchema]:
        return self._schemas

    @abstractmethod
    def _register_tools(self) -> None:
        """Register tool schemas and handlers."""
        raise NotImplementedError

    def _add_tool(
        self,
        name: str,
        description: str,
        parameters: dict[str, Any],
        handler: Callable[..., dict[str, Any]],
    ) -> None:
        self._schemas.append(ToolSchema(name=name, description=description, parameters=parameters))
        self._handlers[name] = handler

    def invoke(self, name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        handler = self._handlers.get(name)
        if handler is None:
            return {"error": f"Tool '{name}' not implemented in this server"}
        return handler(**arguments)
