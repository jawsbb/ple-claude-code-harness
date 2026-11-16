# Copyright 2026 Google LLC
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

"""The task's own MCP tools, ported from the kit's `custom-openai` sample.

A small catalog is offered to Claude as direct tools (`<server>__<tool>`); a
large one (catalogs can reach ~500 KB), or one whose schemas the API refuses,
only through `mcp_find` and `mcp_call`, with the tool names listed in the
system prompt.
"""

from __future__ import annotations

import base64
import json
import re
from typing import Any

import taskbridge

# MCP tools are offered directly up to this many characters of JSON in all
DIRECT_MCP_CHARS = 40_000
# Claude Code calls a tool of the harness's MCP server mcp__task__<name>, and
# the API takes tool names of 64 characters at most.
NAME_LIMIT = 64 - len("mcp__task__")
DIRECT_MCP_TOOLS = 64
FIND_RESULTS = 8
FIND_CHARS = 30_000
# Claude refuses these keywords at the top level of a tool's input_schema.
TOP_LEVEL_UNSUPPORTED = ("oneOf", "anyOf", "allOf", "not", "enum", "$ref")

MCP_DIRECT = """

The task also offers its own tools (the tools named <server>__<tool>)."""

MCP_CATALOG = """

The task also offers its own tools, listed below by server. Call mcp_find to see a tool's description and \
parameters, then mcp_call to run it.
{catalog}"""

FIND_TOOLS = [
    {
        "name": "mcp_find",
        "description": (
            "Show the description and parameters of the task's own tools that"
            " match a query."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": (
                        "A tool name, or words describing what you need."
                    ),
                }
            },
            "required": ["query"],
        },
    },
    {
        "name": "mcp_call",
        "description": "Run one of the task's own tools.",
        "input_schema": {
            "type": "object",
            "properties": {
                "tool": {
                    "type": "string",
                    "description": "The tool's name as listed.",
                },
                "arguments": {
                    "type": "object",
                    "description": "The tool's arguments.",
                },
            },
            "required": ["tool", "arguments"],
        },
    },
]


def unique_name(name: str, taken: Any) -> str:
  """Cuts `name` to `NAME_LIMIT` characters and appends `_2`, `_3`, ... if it is taken."""
  candidate, n = name[:NAME_LIMIT], 1
  while candidate in taken:
    n += 1
    candidate = f"{name[:NAME_LIMIT - 1 - len(str(n))]}_{n}"
  return candidate


def input_schema(tool: dict[str, Any]) -> dict[str, Any]:
  """Returns the MCP tool's input schema as Claude takes it."""
  schema = {
      k: v for k, v in (tool.get("inputSchema") or {}).items() if k != "$schema"
  }
  return {**schema, "type": "object"}


def direct_ok(schema: dict[str, Any]) -> bool:
  """Whether Claude accepts `schema` as a tool's input_schema as it is."""
  return not any(k in schema for k in TOP_LEVEL_UNSUPPORTED)


class MCPServer(taskbridge.MCPClient):
  """One task MCP server and its tools."""

  def __init__(self, session: taskbridge.Session, spec: dict[str, Any]):
    super().__init__(session, spec["url"], client="ple-harness")
    self.name = spec["name"]
    self.tools: list[dict[str, Any]] = []

  async def start(self) -> None:
    await self.initialize()
    self.tools = await self.list_tools()

  async def call(self, name: str, arguments: dict[str, Any]) -> tuple[list, bool]:
    """Calls tool `name` and returns its content as `(parts, is_error)`.

    Each part is a string or `(mime_type, bytes)` for an image.
    """
    result = await self.call_tool(name, arguments)
    parts: list[Any] = []
    content = result.get("content")
    for item in content if isinstance(content, list) else []:
      kind = item.get("type") if isinstance(item, dict) else None
      if kind == "text":
        parts.append(str(item.get("text", "")))
      elif kind == "image" and isinstance(item.get("data"), str):
        try:
          parts.append((item.get("mimeType", ""), base64.b64decode(item["data"])))
        except ValueError:
          parts.append("[image content that is not valid base64]")
      elif kind == "resource":
        resource = item.get("resource") or {}
        if isinstance(resource.get("text"), str):
          parts.append(resource["text"])
        else:
          parts.append(
              f"[resource {resource.get('uri', '')}"
              f" ({resource.get('mimeType', 'binary')}) not shown]"
          )
      elif kind == "resource_link":
        parts.append(json.dumps(item))
      else:
        parts.append(f"[{kind or 'unknown'} content not shown]")
    if not any(isinstance(p, str) and p for p in parts):
      if result.get("structuredContent") is not None:
        parts.append(json.dumps(result["structuredContent"]))
    if not parts:
      parts.append("(no content)")
    return parts, bool(result.get("isError"))


class MCPTools:
  """All MCP servers of a task, exposed directly or through find/call."""

  def __init__(self, session: taskbridge.Session):
    self.session = session
    self.tools: dict[str, tuple[MCPServer, dict[str, Any]]] = {}
    self.specs: list[dict[str, Any]] = []  # tool definitions for Claude
    self.direct = False
    self.prompt = ""  # the system-prompt section describing the tools

  async def connect(self, log: Any) -> None:
    """Starts every server and chooses how to offer their tools."""
    for spec in self.session.mcp_servers:
      server = MCPServer(self.session, spec)
      try:
        await server.start()
      except (taskbridge.TaskError, RuntimeError, ValueError) as exc:
        await log(f"MCP server {server.name} unavailable: {exc}")
        continue
      for t in server.tools:
        name = re.sub(r"[^A-Za-z0-9_-]", "_", f"{server.name}__{t['name']}")
        self.tools[unique_name(name, self.tools)] = (server, t)
      await log(f"MCP server {server.name}: {len(server.tools)} tools")
    if not self.tools:
      return
    direct = [
        {
            "name": name,
            "description": (t.get("description") or t["name"])[:1024],
            "input_schema": input_schema(t),
        }
        for name, (_, t) in self.tools.items()
    ]
    if (
        len(direct) <= DIRECT_MCP_TOOLS
        and len(json.dumps(direct)) <= DIRECT_MCP_CHARS
        and all(direct_ok(d["input_schema"]) for d in direct)
    ):
      self.direct, self.specs, self.prompt = True, direct, MCP_DIRECT
    else:
      self.use_catalog()
    await log(
        f"MCP: {len(self.tools)} tools offered"
        f" {'directly' if self.direct else 'through mcp_find/mcp_call'}"
    )

  def use_catalog(self) -> None:
    """Offers the tools through mcp_find/mcp_call, their names listed in the prompt."""
    servers: dict[str, list[str]] = {}
    for name, (server, _) in self.tools.items():
      servers.setdefault(server.name, []).append(name)
    self.direct, self.specs = False, FIND_TOOLS
    self.prompt = MCP_CATALOG.format(
        catalog="\n".join(f"{s}: {', '.join(n)}" for s, n in servers.items())
    )

  def handles(self, name: str) -> bool:
    return name in ("mcp_find", "mcp_call") or name in self.tools

  async def run(self, name: str, args: dict[str, Any]) -> tuple[list, bool]:
    """Runs a direct MCP tool, `mcp_find` or `mcp_call`."""
    if name == "mcp_find":
      return [self.find(str(args.get("query", "")))], False
    if name == "mcp_call":
      name, args = str(args.get("tool", "")), args.get("arguments") or {}
      if isinstance(args, str):
        args = json.loads(args)
      if name not in self.tools:
        return [f"error: no tool named {name!r}; use mcp_find"], True
    if not isinstance(args, dict):
      return ["error: the arguments must be a JSON object"], True
    server, t = self.tools[name]
    return await server.call(t["name"], args)

  def find(self, query: str) -> str:
    """Describes the tools that best match `query`, within `FIND_CHARS`."""
    words = [w for w in re.split(r"[^a-z0-9]+", query.lower()) if w]

    def score(item):
      name, (_, t) = item
      text = f"{name} {t.get('description') or ''}".lower()
      return (
          (query == name) * 100
          + sum(w in name.lower() for w in words) * 3
          + sum(w in text for w in words)
      )

    best = [
        item
        for item in sorted(self.tools.items(), key=score, reverse=True)[
            :FIND_RESULTS
        ]
        if score(item) > 0
    ]
    if not best:
      return f"no tool matches {query!r}; the names are listed in the system prompt"
    found = [
        f"{name}: {(t.get('description') or '')[:1000]}\nparameters:"
        f" {json.dumps(t.get('inputSchema') or {})}"
        for name, (_, t) in best
    ]
    while len(found) > 1 and len("\n\n".join(found)) > FIND_CHARS:
      found.pop()
    return "\n\n".join(found)
