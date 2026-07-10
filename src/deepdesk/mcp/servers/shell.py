"""Shell MCP server."""

import os
import subprocess
from typing import Any

from deepdesk.mcp.servers.base import MCPServer


class ShellServer(MCPServer):
    """Executes shell commands within the working directory."""

    BLOCKED_COMMANDS = {"rm", "sudo", "chmod", "chown", "mkfs", "dd", "fdisk"}

    def __init__(self, working_dir: str) -> None:
        self.working_dir = os.path.abspath(working_dir)
        super().__init__()

    def _register_tools(self) -> None:
        self._add_tool(
            name="execute_shell",
            description="Execute a shell command in the working directory.",
            parameters={
                "type": "object",
                "properties": {
                    "command": {"type": "string", "description": "Shell command to execute"},
                    "timeout": {
                        "type": "integer",
                        "description": "Timeout in seconds (default: 30)",
                    },
                },
                "required": ["command"],
            },
            handler=self.execute_shell,
        )

    def execute_shell(self, command: str, timeout: int = 30) -> dict[str, Any]:
        tokens = command.strip().split()
        if tokens and tokens[0].lower() in self.BLOCKED_COMMANDS:
            return {"error": f"Command '{tokens[0]}' is not allowed"}
        try:
            result = subprocess.run(
                command,
                shell=True,
                cwd=self.working_dir,
                capture_output=True,
                text=True,
                timeout=timeout,
            )
            return {
                "stdout": result.stdout,
                "stderr": result.stderr,
                "returncode": result.returncode,
            }
        except subprocess.TimeoutExpired:
            return {"error": f"Command timed out after {timeout}s"}
        except Exception as e:
            return {"error": str(e)}
