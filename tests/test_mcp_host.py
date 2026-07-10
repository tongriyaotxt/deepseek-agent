"""Tests for MCP Host and servers."""

import os
import tempfile

import pytest

from deepdesk.mcp.host import MCPHost
from deepdesk.mcp.servers.filesystem import FileSystemServer
from deepdesk.mcp.servers.shell import ShellServer


@pytest.fixture
def temp_dir():
    with tempfile.TemporaryDirectory() as tmpdir:
        yield tmpdir


@pytest.fixture
def mcp_host(temp_dir):
    host = MCPHost()
    host.register(FileSystemServer(temp_dir))
    host.register(ShellServer(temp_dir))
    return host


def test_list_tools(mcp_host):
    tools = mcp_host.list_tools()
    names = {t.name for t in tools}
    assert "read_file" in names
    assert "write_file" in names
    assert "list_dir" in names
    assert "execute_shell" in names


def test_write_and_read_file(mcp_host, temp_dir):
    result = mcp_host.invoke("write_file", {"path": "hello.txt", "content": "world"})
    assert result["status"] == "ok"

    result = mcp_host.invoke("read_file", {"path": "hello.txt"})
    assert result["content"] == "world"

    full_path = os.path.join(temp_dir, "hello.txt")
    assert os.path.exists(full_path)


def test_path_escape_blocked(mcp_host):
    result = mcp_host.invoke("read_file", {"path": "../etc/passwd"})
    assert "error" in result


def test_blocked_shell_command(mcp_host):
    result = mcp_host.invoke("execute_shell", {"command": "rm -rf /"})
    assert "error" in result
