# Copyright 2026 ple-harness authors
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""A local MCP server that gives the Claude Code CLI the task container's tools.

Claude Code runs in the serve container, so its built-in tools are switched
off and it gets these instead, over MCP streamable HTTP on 127.0.0.1: `bash`,
`read_file`, `write_file`, `edit_file` and the task's own MCP tools, all run by
`tools.Toolbox` (grading paths refused by `guard.py`). The server lives in the
harness process and answers each JSON-RPC request with a plain JSON body (no
server-sent events, no server-initiated messages), one request per connection.
"""

from __future__ import annotations

import asyncio
import contextlib
import json
import secrets
import sys
from typing import Any, Callable

import taskbridge
from tools import Toolbox, describe

NAME = "task"  # Claude Code calls the tools mcp__task__<tool>
VERSIONS = ("2025-06-18", "2025-03-26", "2024-11-05")
# tool calls running at once: the evaluator takes 8 requests in flight
MAX_CALLS = 6


def mcp_content(block: dict[str, Any]) -> dict[str, Any]:
  """Converts a Messages API content block from `Toolbox.run` to MCP content."""
  if block.get("type") == "image":
    source = block["source"]
    return {"type": "image", "data": source["data"], "mimeType": source["media_type"]}
  return {"type": "text", "text": block.get("text", "")}


class TaskMCPServer:
  """Serves `toolbox` to one Claude Code process; use as an async context manager.

  `time_note()` returns a line appended to every tool result (the time left),
  `bash_cap()` the longest a command may run now, in seconds (or None).
  """

  def __init__(
      self,
      toolbox: Toolbox,
      time_note: Callable[[], str] = lambda: "",
      bash_cap: Callable[[], float | None] = lambda: None,
  ):
    self.toolbox, self.time_note, self.bash_cap = toolbox, time_note, bash_cap
    self.token = secrets.token_hex(16)
    self.url = ""
    self.calls = 0
    self._slots = asyncio.Semaphore(MAX_CALLS)
    self._server: asyncio.AbstractServer | None = None

  async def __aenter__(self) -> TaskMCPServer:
    self._server = await asyncio.start_server(
        self._handle, "127.0.0.1", 0, limit=taskbridge.MAX_HEAD
    )
    port = self._server.sockets[0].getsockname()[1]
    self.url = f"http://127.0.0.1:{port}/{self.token}/mcp"
    return self

  async def __aexit__(self, *exc) -> None:
    self._server.close()
    with contextlib.suppress(Exception):
      await asyncio.wait_for(self._server.wait_closed(), 2)

  def config(self, timeout_ms: int) -> dict[str, Any]:
    """The `--mcp-config` JSON naming this server."""
    return {"mcpServers": {NAME: {"type": "http", "url": self.url, "timeout": timeout_ms}}}

  def tools(self) -> list[dict[str, Any]]:
    return [
        {"name": t["name"], "description": t["description"], "inputSchema": t["input_schema"]}
        for t in self.toolbox.specs(read_only=False)
    ]

  async def _handle(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
    try:
      try:
        method, path, _, _, body = await taskbridge._read_request(reader, writer)  # pylint: disable=protected-access
        status, payload = await self._route(method, path, body)
      except taskbridge.BadRequest as exc:
        status, payload = exc.status, {"error": str(exc)}
      except (asyncio.IncompleteReadError, ConnectionError):
        return
      data = b"" if payload is None else json.dumps(payload).encode()
      head = [f"HTTP/1.1 {status} {'OK' if status < 300 else 'Error'}", "Connection: close",
              f"Content-Length: {len(data)}"]
      if data:
        head.append("Content-Type: application/json")
      writer.write(("\r\n".join(head) + "\r\n\r\n").encode() + data)
      with contextlib.suppress(ConnectionError):
        await writer.drain()
    finally:
      writer.close()

  async def _route(self, method: str, path: str, body: bytes) -> tuple[int, Any]:
    if path.rstrip("/") != f"/{self.token}/mcp":
      return 404, {"error": "not found"}
    if method == "DELETE":
      return 200, None
    if method != "POST":
      return 405, {"error": "only POST"}  # no server-to-client stream
    try:
      message = json.loads(body)
    except ValueError:
      return 400, {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "parse error"}}
    if not isinstance(message, dict):
      return 400, {"jsonrpc": "2.0", "id": None, "error": {"code": -32600, "message": "one message per request"}}
    if "id" not in message:
      return 202, None  # a notification
    return 200, {"jsonrpc": "2.0", "id": message["id"], **await self.answer(message)}

  async def answer(self, message: dict[str, Any]) -> dict[str, Any]:
    """The `result` (or `error`) of one JSON-RPC request."""
    method, params = message.get("method"), message.get("params") or {}
    if method == "initialize":
      asked = params.get("protocolVersion")
      return {"result": {
          "protocolVersion": asked if asked in VERSIONS else VERSIONS[0],
          "capabilities": {"tools": {"listChanged": False}},
          "serverInfo": {"name": NAME, "version": "1"},
      }}
    if method == "ping":
      return {"result": {}}
    if method == "tools/list":
      return {"result": {"tools": self.tools()}}
    if method == "tools/call":
      return {"result": await self.call(str(params.get("name", "")), params.get("arguments") or {})}
    return {"error": {"code": -32601, "message": f"method not found: {method}"}}

  async def call(self, name: str, args: Any) -> dict[str, Any]:
    """Runs one tool through the toolbox and returns the MCP `tools/call` result."""
    self.calls += 1
    print(f"tool #{self.calls}: {describe(name, args)}", file=sys.stderr, flush=True)
    if not isinstance(args, dict):
      blocks, error = [{"type": "text", "text": "error: the arguments must be a JSON object"}], True
    else:
      async with self._slots:
        blocks, error = await self.toolbox.run(name, args, self.bash_cap())
    content = [mcp_content(b) for b in blocks]
    note = self.time_note()
    if note:
      content.append({"type": "text", "text": note})
    return {"content": content, "isError": error}
