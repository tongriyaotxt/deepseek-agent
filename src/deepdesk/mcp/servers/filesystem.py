"""Filesystem MCP server."""

import os
from typing import Any

from deepdesk.mcp.servers.base import MCPServer


class FileSystemServer(MCPServer):
    """Provides safe file system operations constrained to a working directory."""

    def __init__(self, working_dir: str) -> None:
        self.working_dir = os.path.abspath(working_dir)
        super().__init__()

    def _resolve(self, path: str) -> str:
        resolved = os.path.abspath(os.path.join(self.working_dir, path))
        if not resolved.startswith(self.working_dir):
            raise ValueError(f"Path '{path}' escapes working directory")
        return resolved

    def _register_tools(self) -> None:
        self._add_tool(
            name="read_file",
            description="Read the contents of a file within the working directory.",
            parameters={
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "Relative path to the file"},
                },
                "required": ["path"],
            },
            handler=self.read_file,
        )
        self._add_tool(
            name="write_file",
            description="Write content to a file within the working directory.",
            parameters={
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "Relative path to the file"},
                    "content": {"type": "string", "description": "Content to write"},
                },
                "required": ["path", "content"],
            },
            handler=self.write_file,
        )
        self._add_tool(
            name="list_dir",
            description="List files and directories within the working directory.",
            parameters={
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "Relative directory path (default: root)",
                    },
                },
            },
            handler=self.list_dir,
        )

    def read_file(self, path: str) -> dict[str, Any]:
        target = self._resolve(path)
        if not os.path.isfile(target):
            return {"error": f"File not found: {path}"}
        try:
            with open(target, encoding="utf-8") as f:
                return {"content": f.read(), "path": path}
        except UnicodeDecodeError:
            return {"error": "File is not text-readable"}

    def write_file(self, path: str, content: str) -> dict[str, Any]:
        target = self._resolve(path)
        os.makedirs(os.path.dirname(target), exist_ok=True)
        with open(target, "w", encoding="utf-8") as f:
            f.write(content)
        return {"status": "ok", "path": path, "bytes_written": len(content.encode("utf-8"))}

    def list_dir(self, path: str = ".") -> dict[str, Any]:
        target = self._resolve(path)
        if not os.path.isdir(target):
            return {"error": f"Directory not found: {path}"}
        entries = []
        for name in os.listdir(target):
            full = os.path.join(target, name)
            entries.append(
                {
                    "name": name,
                    "type": "directory" if os.path.isdir(full) else "file",
                }
            )
        return {"entries": entries, "path": path}
