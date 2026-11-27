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

"""How the official Claude Code CLI is launched, and what its output says.

The CLI (`@anthropic-ai/claude-code`, pinned in package.json) runs headless:
`claude -p --output-format stream-json`. Every flag and variable used here is
documented at code.claude.com/docs (cli-reference, env-vars, headless,
llm-gateway-protocol, mcp) for the pinned version.

Authentication: with `CLAUDE_CODE_OAUTH_TOKEN` in the harness environment
(local development on a Claude subscription) the CLI gets only that token,
because `ANTHROPIC_API_KEY` would take precedence over it; otherwise it gets
the evaluator's `ANTHROPIC_BASE_URL` and `ANTHROPIC_API_KEY`.
"""

from __future__ import annotations

import json
import os
import pathlib
import re
import shutil
import sys
from typing import Any, Callable

import taskbridge
from task_mcp import HARNESS_SERVER

HERE = pathlib.Path(__file__).resolve().parent
# npm ci, from package-lock.json
CLAUDE = shutil.which("claude", path=str(HERE / "node_modules" / ".bin")) or "claude"
MODEL = os.environ.get("MODEL_NAME", "claude-opus-5-5")
# reasoning effort: low, medium, high, xhigh or max
EFFORT = os.environ.get("EFFORT") or "medium"
# context size at which the CLI compacts the conversation (100k to 1M tokens)
AUTOCOMPACT = os.environ.get("AUTOCOMPACT") or "250k"
# the longest a tool call may take: a command runs up to 600 s
TOOL_TIMEOUT_MS = 900_000
# variables that must not reach the CLI: the evaluator's model settings (set
# again below for the path in use) and any secret
DROPPED = ("ANTHROPIC_", "MODEL_", "OPENAI_", "CLAUDE_", "GEMINI_", "GOOGLE_")

ENV = {
    # no update checks, telemetry, error reports or feature-flag fetches: the
    # model endpoint is the only host the CLI talks to
    "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1",
    "DISABLE_AUTOUPDATER": "1",
    "DISABLE_TELEMETRY": "1",
    "DISABLE_ERROR_REPORTING": "1",
    "CLAUDE_CODE_DISABLE_FEATURE_FLAGS": "1",
    # the same request shape on every endpoint: no pre-release betas (tool
    # search, context management, ...), no server-side tools
    "CLAUDE_CODE_DISABLE_EXPERIMENTAL_BETAS": "1",
    "ENABLE_TOOL_SEARCH": "false",
    "CLAUDE_CODE_DISABLE_ADVISOR_TOOL": "1",
    "CLAUDE_CODE_DISABLE_FAST_MODE": "1",
    # a max-effort reply can think silently for minutes (docs/models.md)
    "API_FORCE_IDLE_TIMEOUT": "0",
    "CLAUDE_STREAM_IDLE_TIMEOUT_MS": "900000",
    # tool calls are commands in the task container: wait for them in place
    "MCP_TOOL_TIMEOUT": str(TOOL_TIMEOUT_MS),
    "CLAUDE_CODE_MCP_AUTO_BACKGROUND_MS": "0",
    "CLAUDE_CODE_DISABLE_BACKGROUND_TASKS": "1",
    "MAX_MCP_OUTPUT_TOKENS": "50000",
    # nothing from the serve container's files, no side requests
    "CLAUDE_CODE_DISABLE_CLAUDE_MDS": "1",
    "CLAUDE_CODE_DISABLE_AUTO_MEMORY": "1",
    "CLAUDE_CODE_DISABLE_TERMINAL_TITLE": "1",
    "CLAUDE_CODE_DISABLE_FEEDBACK_SURVEY": "1",
    "NO_COLOR": "1",
}


def environment(config_dir: str) -> dict[str, str]:
  """The CLI's environment: the harness's own, minus model settings and secrets."""
  env = {k: v for k, v in os.environ.items() if not k.startswith(DROPPED)}
  env.update(ENV, CLAUDE_CONFIG_DIR=config_dir)
  # every model alias and background call goes to the task's model: the
  # evaluator's key works for that model only
  for name in ("ANTHROPIC_DEFAULT_HAIKU_MODEL", "ANTHROPIC_DEFAULT_SONNET_MODEL",
               "ANTHROPIC_DEFAULT_OPUS_MODEL", "CLAUDE_CODE_SUBAGENT_MODEL"):
    env[name] = MODEL
  # the harness's MCP server listens on 127.0.0.1, past the egress proxy
  local = "127.0.0.1,localhost"
  env["NO_PROXY"] = env["no_proxy"] = f"{local},{env['NO_PROXY']}" if env.get("NO_PROXY") else local
  if subscription():
    env["CLAUDE_CODE_OAUTH_TOKEN"] = os.environ["CLAUDE_CODE_OAUTH_TOKEN"]
  else:
    for name in ("ANTHROPIC_BASE_URL", "ANTHROPIC_API_KEY"):
      if os.environ.get(name):
        env[name] = os.environ[name]
  return env


def subscription() -> bool:
  return bool(os.environ.get("CLAUDE_CODE_OAUTH_TOKEN"))


def argv(mcp_config: str, note: str, session_id: str, resume: bool, prompt: str | None) -> list[str]:
  """The command line of one CLI run; the first run reads the task on stdin."""
  args = [
      CLAUDE, "-p", "--output-format", "stream-json", "--verbose",
      "--model", MODEL, "--effort", EFFORT, "--autocompact", AUTOCOMPACT,
      # no built-in tool: they would act on the serve container
      "--tools", "",
      "--mcp-config", mcp_config, "--strict-mcp-config",
      "--allowedTools", f"mcp__{HARNESS_SERVER}", "--permission-mode", "dontAsk",
      "--setting-sources", "", "--disable-slash-commands",
      "--append-system-prompt", note,
  ]
  args += ["--resume", session_id] if resume else ["--session-id", session_id]
  return args + ([prompt] if prompt else [])


LIMIT_TEXT = re.compile(r"hit your .{0,40}limit", re.I)


class Run:
  """Reads the stream-json events of one CLI run.

  Keeps the final message (the `result` text, else the text after the last
  tool call), reports token usage per model reply, and notes a usage-limit
  rejection with its reset time (`rate_limit_event`, epoch seconds).
  """

  def __init__(
      self, session: taskbridge.Session, totals: dict[str, int], fallback: Callable[[str], str]
  ):
    # fallback(notes) is the final message to send if the run stops early
    self.session, self.totals, self.fallback = session, totals, fallback
    self.replies = 0
    self.result: dict[str, Any] | None = None
    self.tail: list[str] = []  # text after the last tool call
    self.notes = ""  # latest non-empty assistant text
    self.limited = False
    self.resets_at: float | None = None
    self._usage: dict[str, dict[str, Any]] = {}  # message id -> latest usage
    self._open: str | None = None

  @property
  def answer(self) -> str:
    """The final message of a run that ended normally, else ''."""
    r = self.result or {}
    if r.get("subtype") == "success" and not r.get("is_error") and isinstance(r.get("result"), str):
      return r["result"].strip() or "".join(self.tail).strip()
    return ""

  async def on_line(self, line: bytes) -> None:
    if line.startswith(b'{"type":"user"'):
      return  # tool results, images included: nothing to read there
    try:
      event = json.loads(line)
    except ValueError:
      return
    if isinstance(event, dict):
      await self.on_event(event)

  async def on_event(self, event: dict[str, Any]) -> None:
    kind = event.get("type")
    if kind == "assistant" and not event.get("parent_tool_use_id"):
      await self.on_assistant(event)
    elif kind == "rate_limit_event":
      self.on_rate_limit(event.get("rate_limit_info") or {})
    elif kind == "result":
      await self.flush()
      await self.reconcile(event.get("modelUsage"))
      self.result = event
      text = event.get("result") if isinstance(event.get("result"), str) else ""
      if event.get("is_error") and LIMIT_TEXT.search(text or ""):
        self.limited = True
      log(f"cli result: {json.dumps({k: event.get(k) for k in ('subtype', 'is_error', 'terminal_reason', 'api_error_status', 'num_turns', 'total_cost_usd', 'modelUsage')})}")
      if event.get("is_error") or event.get("subtype") != "success":
        log(f"cli result text: {(text or json.dumps(event.get('errors')))[:2000]}")
    elif kind == "system" and event.get("subtype") in ("init", "api_retry", "compact_boundary"):
      keep = ("model", "tools", "mcp_servers", "permissionMode", "apiKeySource",
              "claude_code_version", "attempt", "retry_delay_ms", "error_status", "error")
      log(f"cli {event['subtype']}: {json.dumps({k: event[k] for k in keep if k in event})[:1500]}")

  async def on_assistant(self, event: dict[str, Any]) -> None:
    message = event.get("message") or {}
    if event.get("error") == "rate_limit":
      self.limited = True
    if event.get("error") or message.get("model") == "<synthetic>":
      # an API error the CLI shows as a reply: not the model's words
      log(f"cli error reply ({event.get('error')}): {json.dumps(message.get('content'))[:1000]}")
      return
    mid = message.get("id") or ""
    if mid != self._open:
      await self.flush()
      self._open = mid
      self.replies += 1
    if isinstance(message.get("usage"), dict):
      self._usage[mid] = message["usage"]
    for block in message.get("content") or []:
      if block.get("type") == "text" and block.get("text", "").strip():
        self.tail.append(block["text"])
        self.notes = block["text"].strip()
      elif block.get("type") == "tool_use":
        self.tail = []
    self.session.final_message = self.fallback(self.notes)

  def on_rate_limit(self, info: dict[str, Any]) -> None:
    if info.get("status") != "rejected":
      return
    self.limited = True
    log(f"cli usage limit: {json.dumps(info)[:2000]}")
    times = [w.get("resetsAt") for w in (info.get("unifiedWindows") or {}).values()
             if isinstance(w, dict) and w.get("status") == "rejected"]
    times = [t for t in times + [info.get("resetsAt")] if isinstance(t, (int, float)) and t > 0]
    if times:
      self.resets_at = max(times)

  async def flush(self) -> None:
    """Logs and reports the usage of the latest model reply.

    The stream shows a reply's usage as it starts, so its output tokens fall
    short; `reconcile` adds the rest when the run ends.
    """
    if self._open is None or self._open not in self._usage:
      return
    u = self._usage.pop(self._open)
    self.totals["replies"] = self.totals.get("replies", 0) + 1
    await self.count(f"reply {self.totals['replies']}", int(u.get("input_tokens") or 0),
                     int(u.get("cache_read_input_tokens") or 0),
                     int(u.get("cache_creation_input_tokens") or 0), int(u.get("output_tokens") or 0))

  async def reconcile(self, model_usage: Any) -> None:
    """Counts what the run's totals (`modelUsage`, whole session) hold beyond the replies counted."""
    if not isinstance(model_usage, dict):
      return
    keys = ("inputTokens", "cacheReadInputTokens", "cacheCreationInputTokens", "outputTokens")
    sums = [sum(int(m.get(k) or 0) for m in model_usage.values() if isinstance(m, dict)) for k in keys]
    seen = [self.totals.get(k, 0) for k in ("input", "cache_read", "cache_write", "output")]
    extra = [max(0, a - b) for a, b in zip(sums, seen)]
    if any(extra):
      await self.count("rest of the run", *extra)

  async def count(self, what: str, fresh: int, read: int, write: int, out: int) -> None:
    for k, v in (("input", fresh), ("cache_read", read), ("cache_write", write), ("output", out)):
      self.totals[k] = self.totals.get(k, 0) + v
    log(f"usage, {what}: input {fresh}, cache read {read}, cache write {write}, output {out}"
        f" | task {self.totals}")
    # input_tokens counts cached prompt tokens too
    await self.session.usage(MODEL, input_tokens=fresh + read + write, output_tokens=out,
                             cache_read_tokens=read)


def log(text: str) -> None:
  print(text, file=sys.stderr, flush=True)
