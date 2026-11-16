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
import json
import sys
from typing import Any, Callable

import taskbridge
from task_mcp import HARNESS_SERVER as NAME  # Claude Code calls the tools mcp__task__<tool>
from tools import Toolbox, describe

VERSIONS = ("2025-06-18", "2025-03-26", "2024-11-05")
# tool calls running at once: the evaluator takes 8 requests in flight
MAX_CALLS = 6
JSON = {"Content-Type": "application/json"}


class TaskMCPServer(taskbridge.Relay):
  """Serves `toolbox` to one Claude Code process; use as an async context manager.

  The kit's `Relay` provides the local HTTP server (127.0.0.1, random token
  in the path, one request per connection, errors answered as JSON); only the
  routing differs. `time_note()` returns a line appended to every tool result
  (the time left), `bash_cap()` the longest a command may run now, in seconds
  (or None).
  """

  def __init__(
      self,
      toolbox: Toolbox,
      time_note: Callable[[], str] = lambda: "",
      bash_cap: Callable[[], float | None] = lambda: None,
  ):
    super().__init__(toolbox.session)
    self.toolbox, self.time_note, self.bash_cap = toolbox, time_note, bash_cap
    self.calls = 0
    self._slots = asyncio.Semaphore(MAX_CALLS)

  @property
  def endpoint(self) -> str:
    return f"{self.url}/mcp"

  def config(self, timeout_ms: int) -> dict[str, Any]:
    """The `--mcp-config` JSON naming this server."""
    return {"mcpServers": {NAME: {"type": "http", "url": self.endpoint, "timeout": timeout_ms}}}

  async def _route(self, method, path, query, headers, body) -> tuple[int, dict[str, str], bytes]:
    del query, headers  # unused
    if path.rstrip("/") != f"/{self.token}/mcp":
      return 404, {}, b""
    if method == "DELETE":
      return 200, {}, b""
    if method != "POST":
      return 405, {}, b""  # no server-to-client stream
    try:
      message = json.loads(body)
    except ValueError:
      message = None
    if not isinstance(message, dict):
      error = {"code": -32600, "message": "one JSON-RPC message per request"}
      return 400, JSON, json.dumps({"jsonrpc": "2.0", "id": None, "error": error}).encode()
    if "id" not in message:
      return 202, {}, b""  # a notification
    reply = {"jsonrpc": "2.0", "id": message["id"], **await self.answer(message)}
    return 200, JSON, json.dumps(reply).encode()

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
      tools = [{"name": t["name"], "description": t["description"], "inputSchema": t["input_schema"]}
               for t in self.toolbox.specs()]
      return {"result": {"tools": tools}}
    if method == "tools/call":
      return {"result": await self.call(str(params.get("name", "")), params.get("arguments") or {})}
    return {"error": {"code": -32601, "message": f"method not found: {method}"}}

  async def call(self, name: str, args: Any) -> dict[str, Any]:
    """Runs one tool through the toolbox and returns the MCP `tools/call` result."""
    self.calls += 1
    print(f"tool #{self.calls}: {describe(name, args)}", file=sys.stderr, flush=True)
    if not isinstance(args, dict):
      content, error = [{"type": "text", "text": "error: the arguments must be a JSON object"}], True
    else:
      async with self._slots:
        content, error = await self.toolbox.run(name, args, self.bash_cap())
    note = self.time_note()
    return {"content": content + ([{"type": "text", "text": note}] if note else []), "isError": error}
