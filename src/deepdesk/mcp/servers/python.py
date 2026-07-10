"""Python execution MCP server."""

import os
import subprocess
import tempfile
from typing import Any

from deepdesk.mcp.servers.base import MCPServer


class PythonServer(MCPServer):
    """Executes Python code in a sandboxed subprocess."""

    def __init__(self, working_dir: str) -> None:
        self.working_dir = os.path.abspath(working_dir)
        super().__init__()

    def _register_tools(self) -> None:
        self._add_tool(
            name="execute_python",
            description="Execute Python code and return stdout/stderr.",
            parameters={
                "type": "object",
                "properties": {
                    "code": {"type": "string", "description": "Python code to execute"},
                    "timeout": {"type": "integer", "description": "Timeout in seconds"},
                },
                "required": ["code"],
            },
            handler=self.execute_python,
        )

    def execute_python(self, code: str, timeout: int = 30) -> dict[str, Any]:
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".py", delete=False, dir=self.working_dir
        ) as f:
            f.write(code)
            temp_path = f.name
        try:
            result = subprocess.run(
                ["python", temp_path],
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
            return {"error": f"Python execution timed out after {timeout}s"}
        except Exception as e:
            return {"error": str(e)}
        finally:
            try:
                os.remove(temp_path)
            except OSError:
                pass
