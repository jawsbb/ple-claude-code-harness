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

"""One streamed Claude call through the native Anthropic Messages API.

The evaluator sets `ANTHROPIC_BASE_URL` and `ANTHROPIC_API_KEY` both for a
local `anthropic/` run and for the `google-cloud/` gateway, and the SDK reads
them. Only generally available request features are used: adaptive thinking,
`output_config.effort`, `cache_control` breakpoints and `tool_choice`
`auto`/`none` (no beta headers, strict tools, mid-conversation system messages
or sampling parameters, which the gateway or Claude Opus 5.5 refuse).
"""

from __future__ import annotations

import asyncio
import os
import random
import re
import sys
from typing import Any

import anthropic
import httpx2

MODEL = os.environ.get("MODEL_NAME", "claude-opus-5-5")
EFFORTS = ("low", "medium", "high", "xhigh", "max")
# Opus 5.5 defaults to medium on the Messages API (the gateway would add max
# only when no level is named), so the level is always sent explicitly.
EFFORT = os.environ.get("EFFORT", "max")
if EFFORT not in EFFORTS:
  raise SystemExit(f"EFFORT must be one of {EFFORTS}, not {EFFORT!r}")
# max_tokens covers thinking and the visible answer. A turn that ends at the
# limit with nothing usable doubles it, up to the model's 128K.
MAX_OUTPUT_TOKENS = int(os.environ.get("MAX_OUTPUT_TOKENS", "64000"))
OUTPUT_CEILING = 128_000
CONTEXT_WINDOW = 1_000_000  # Claude Opus 5.5
# Waits between attempts. With a task deadline the last one repeats until the
# caller's reserve; without one the call gives up after the list.
RETRY_WAITS = (5, 15, 30, 60, 120, 240)
CACHE = {"type": "ephemeral"}
CONTEXT_FULL = re.compile(
    r"prompt is too long|context.?(length|window)|too many (input )?tokens"
    r"|exceed[^.]{0,40}(token|context)",
    re.I,
)
# A replayed thinking block that no longer matches its conversation prefix.
THINKING_BINDING = re.compile(r"thinking.{0,80}(signature|bound to)", re.I | re.S)
# A tool definition the API refuses, e.g. "tools.3.custom.input_schema: ..."
TOOL_SCHEMA = re.compile(r"tools\.\d+|input_schema", re.I)

# Retries are handled in call(), so the SDK makes none. The read timeout only
# has to outlast a silent stretch of the stream (the API sends pings); it stays
# under the egress proxy's 30-minute idle limit.
client = anthropic.AsyncAnthropic(
    max_retries=0,
    timeout=anthropic.Timeout(1500.0, connect=30.0),
)


class OutOfTime(Exception):
  """Waiting for another attempt would pass the caller's deadline."""


class CutOff(Exception):
  """The call was still running when the caller's deadline came."""


class StreamCut(Exception):
  """The stream ended without a stop reason (dropped connection)."""


# Everything a model call can end with besides a message.
FAILURES = (anthropic.APIError, httpx2.HTTPError, StreamCut, CutOff, OutOfTime)


class Totals:
  """Token counts summed over a task, for cost accounting in serve.log."""

  def __init__(self):
    self.calls = self.input = self.cache_read = self.cache_write = 0
    self.output = 0

  def add(self, usage: Any) -> None:
    self.calls += 1
    self.input += usage.input_tokens or 0
    self.cache_read += usage.cache_read_input_tokens or 0
    self.cache_write += usage.cache_creation_input_tokens or 0
    self.output += usage.output_tokens or 0

  def __str__(self) -> str:
    return (
        f"calls={self.calls} input={self.input}"
        f" cache_read={self.cache_read} cache_write={self.cache_write}"
        f" output={self.output}"
    )


def context_full(exc: Exception) -> bool:
  return isinstance(exc, anthropic.BadRequestError) and bool(
      CONTEXT_FULL.search(str(exc))
  )


def thinking_mismatch(exc: Exception) -> bool:
  return isinstance(exc, anthropic.BadRequestError) and bool(
      THINKING_BINDING.search(str(exc))
  )


def tool_schema_refused(exc: Exception) -> bool:
  return isinstance(exc, anthropic.BadRequestError) and bool(
      TOOL_SCHEMA.search(str(exc))
  )


def retryable(exc: Exception) -> bool:
  """Whether a failed call may succeed unchanged (never a 400)."""
  if isinstance(exc, (StreamCut, anthropic.APIConnectionError, httpx2.HTTPError)):
    return True
  if isinstance(exc, anthropic.APIStatusError):
    if exc.status_code == 200:  # an error event inside the stream
      return exc.type != "invalid_request_error"
    return exc.status_code in (408, 409, 429) or exc.status_code >= 500
  return False


def marked(messages: list[dict[str, Any]]) -> list[dict[str, Any]]:
  """Returns a copy of `messages` with cache breakpoints on the last two user turns.

  The newest user turn caches the whole conversation for the next call; the
  one before it is where the previous call wrote its cache, so it is read back
  exactly. With the system prompt that makes 3 of Claude's 4 breakpoints. The
  stored conversation is not changed (adding or moving markers does not
  affect thinking blocks).
  """
  out = list(messages)
  users = [n for n, m in enumerate(out) if m["role"] == "user"][-2:]
  for n in users:
    content = out[n]["content"]
    if isinstance(content, str):
      content = [{"type": "text", "text": content}]
    if not content:
      continue
    out[n] = {
        **out[n],
        "content": [*content[:-1], {**content[-1], "cache_control": CACHE}],
    }
  return out


async def stream(
    *,
    system: str,
    tools: list[dict[str, Any]],
    messages: list[dict[str, Any]],
    tool_choice: str,
    max_tokens: int,
) -> Any:
  """Streams one Messages call and returns the final message."""
  extra = {} if tool_choice == "auto" else {"tool_choice": {"type": tool_choice}}
  async with client.messages.stream(
      model=MODEL,
      max_tokens=max_tokens,
      system=[{"type": "text", "text": system, "cache_control": CACHE}],
      tools=tools,
      messages=marked(messages),
      thinking={"type": "adaptive"},
      output_config={"effort": EFFORT},
      **extra,
  ) as s:
    message = await s.get_final_message()
  if message.stop_reason is None:
    raise StreamCut("the stream ended without a stop reason")
  return message


async def call(
    session: Any,
    totals: Totals,
    label: str,
    *,
    reserve: float,
    **request: Any,
) -> Any:
  """Streams one call, retrying transient failures until `reserve` seconds are left.

  A partial reply is never returned: a dropped or failed stream is discarded
  and the call is sent again after a backoff, until the next wait would pass
  `reserve`.

  Args:
    session: The task's `taskbridge.Session` (for the clock, logs and usage).
    totals: Running token totals of the task.
    label: Name of the calling role, for the log.
    reserve: Seconds before the task deadline at which the call is abandoned.
    **request: `system`, `tools`, `messages`, `tool_choice`, `max_tokens`.

  Returns:
    The final `Message`.

  Raises:
    CutOff: The deadline came during the call.
    OutOfTime: A retry would have to wait past the deadline.
    anthropic.APIStatusError: A non-retryable error (such as a 400).
  """
  waits = iter(RETRY_WAITS)
  while True:
    left = session.time_left()
    timeout = None if left is None else left - reserve
    if timeout is not None and timeout <= 1:
      raise OutOfTime("no time left for a model call")
    try:
      message = await asyncio.wait_for(stream(**request), timeout)
    except asyncio.TimeoutError:
      raise CutOff() from None
    except (anthropic.APIError, httpx2.HTTPError, StreamCut) as exc:
      if not retryable(exc):
        await log(session, f"{label}: model call failed: {str(exc)[:1000]}")
        raise
      left = session.time_left()
      wait = next(waits, None if left is None else RETRY_WAITS[-1])
      if wait is None:
        raise
      wait += random.uniform(0, wait / 4)
      after = getattr(getattr(exc, "response", None), "headers", {}) or {}
      try:
        wait = max(wait, min(float(after.get("retry-after", 0)), 300))
      except ValueError:
        pass
      if left is not None and left - wait < reserve:
        raise OutOfTime(str(exc)[:300]) from exc
      await log(
          session,
          f"{label}: model call failed ({type(exc).__name__}:"
          f" {str(exc)[:300]}); again in {wait:.0f} s",
      )
      await asyncio.sleep(wait)
      continue
    await record(session, totals, label, message)
    return message


async def record(session: Any, totals: Totals, label: str, message: Any) -> None:
  """Logs one call's token usage and reports it to the evaluator."""
  u = message.usage
  totals.add(u)
  read, write = u.cache_read_input_tokens or 0, u.cache_creation_input_tokens or 0
  print(
      f"usage {label}: input={u.input_tokens} cache_read={read}"
      f" cache_write={write} output={u.output_tokens}"
      f" stop={message.stop_reason} | task {totals}",
      file=sys.stderr,
      flush=True,
  )
  await session.usage(
      MODEL, (u.input_tokens or 0) + read + write, u.output_tokens or 0, read
  )


async def log(session: Any, text: str) -> None:
  """Writes `text` to serve.log (stderr) and to the evaluator's task log."""
  print(text, file=sys.stderr, flush=True)
  await session.log(text)
