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

"""One role's conversation with Claude and its tool loop.

Context strategy: the conversation is append-only. Claude Opus 5.5 binds each
thinking block to the exact conversation before it, so trimming or editing old
turns would invalidate later thinking blocks (a 400 on enforced accounts). The
only change to a sent message is adding text to the newest user turn, which no
thinking block follows yet. Per-turn notices ("N minutes left") are new text
blocks after the tool results and are never removed.

When the prompt grows past `COMPACT_AT_TOKENS` (or the API reports the context
is full), Claude writes notes on its work and the conversation restarts from
the role's first prompt plus those notes: no earlier turn or thinking block is
replayed ("simple compaction"). If the context is already too full to ask for
notes (or a replayed thinking block is refused), the notes are asked in a fresh
conversation holding a text-only transcript of the work, so no thinking block
is involved at all.

A role never raises a model failure: retries run until the role's deadline,
then the role wraps up, and a worker that produced no answer leaves a fallback
summary (files written, last notes) as the final message.
"""

from __future__ import annotations

import asyncio
import os
from typing import Any

import anthropic

import model
from tools import Toolbox, clip, describe, text_block

# Opus 5.5 has a 1M-token context; compaction stays well below it, leaving room
# for the largest output. The default also bounds the cost of each turn.
COMPACT_AT_TOKENS = min(
    int(os.environ.get("COMPACT_AT_TOKENS", "250000")),
    model.CONTEXT_WINDOW - model.OUTPUT_CEILING - 100_000,
)
# Claude takes at most 100 images per request (and 32 MB in all)
MAX_IMAGES = 60
MAX_IMAGE_B64 = 16_000_000
# a step's last call (the wrap-up) gets at most this long, and at most a fifth
# of the time left
WRAP_UP_SEC = 300
TOOL_SLOTS = 4  # tool calls run at once (the evaluator allows 8 requests in flight)
MAX_NUDGES = 2
RESULT_KEEP = 2000  # characters of each tool result in a text-only transcript
TRANSCRIPT_CHARS = 400_000

WRAP_UP = (
    "Time is up for this step. Stop working and reply now, without calling a"
    " tool, with your answer as it stands."
)
NOTES = (
    "The conversation is getting long, so it will restart from the task and"
    " your notes. Write notes that let you continue without the earlier turns:"
    " what the task requires, what you found in the files and tools, every"
    " file you created or changed (path and state), the numbers and decisions"
    " so far, and what remains to do. Be specific; do not call a tool."
)
TRANSCRIPT = (
    "Below is a text-only transcript of your work on a task so far (your"
    " reasoning and images are left out, and long tool results are cut).\n\n"
)


def text_of(message: Any) -> str:
  return "".join(b.text for b in message.content if b.type == "text").strip()


def transcript(messages: list[dict[str, Any]]) -> str:
  """Renders a conversation as plain text: texts, tool calls and cut tool results."""
  lines = []
  for m in messages:
    content = m["content"]
    for b in [text_block(content)] if isinstance(content, str) else content:
      kind = b["type"] if isinstance(b, dict) else b.type
      if kind == "text":
        lines.append(f"[{m['role']}] {b['text'] if isinstance(b, dict) else b.text}")
      elif kind == "tool_use":
        lines.append(f"[tool call] {describe(b.name, b.input)}")
      elif kind == "tool_result":
        text = "\n".join(c["text"] for c in b["content"] if c["type"] == "text")
        lines.append(f"[tool result] {clip(text, RESULT_KEEP)}")
  return clip("\n".join(lines), TRANSCRIPT_CHARS)


class Agent:
  """A conversation with one system prompt and one fixed tool set."""

  def __init__(
      self,
      session: Any,
      toolbox: Toolbox,
      totals: model.Totals,
      name: str,
      system: str,
      read_only: bool,
      prompt: str,
      final: bool = False,
  ):
    self.session, self.toolbox, self.totals = session, toolbox, totals
    self.name, self.base_system, self.prompt, self.final = name, system, prompt, final
    self.read_only = read_only
    self.set_tools()
    self.max_tokens = model.MAX_OUTPUT_TOKENS
    self.slots = asyncio.Semaphore(TOOL_SLOTS)
    self.answer = ""  # the latest answer given without a tool call
    self.notes = ""  # the latest notes written at a compaction
    self.restart(prompt)

  def set_tools(self) -> None:
    """System prompt and tools, fixed for a conversation (they depend on the MCP mode)."""
    self.system = self.base_system + self.toolbox.mcp.prompt
    self.tools = self.toolbox.specs(self.read_only)

  def restart(self, prompt: str) -> None:
    self.messages: list[dict[str, Any]] = [{"role": "user", "content": prompt}]
    self.context = 0  # prompt tokens of the last call
    self.images = self.image_b64 = 0

  def add_user(self, text: str) -> None:
    """Adds `text` to the newest user turn (no thinking block follows it yet) or starts one."""
    last = self.messages[-1]
    if last["role"] != "user":
      self.messages.append({"role": "user", "content": [text_block(text)]})
    elif isinstance(last["content"], str):
      last["content"] = [text_block(last["content"]), text_block(text)]
    else:
      last["content"].append(text_block(text))

  def fallback(self) -> str:
    """A summary for a worker that gave no answer: the files it wrote and its notes."""
    return self.toolbox.report(self.notes)

  def answered(self, text: str) -> str:
    """Records an answer given without a tool call; a worker's becomes the final message."""
    if text:
      self.answer = text
      if self.final:
        self.session.final_message = text
    return text

  async def call(self, reserve: float, tool_choice: str = "auto", messages=None) -> Any:
    message = await model.call(
        self.session,
        self.totals,
        self.name,
        reserve=reserve,
        system=self.system,
        tools=self.tools,
        messages=self.messages if messages is None else messages,
        tool_choice=tool_choice,
        max_tokens=self.max_tokens,
    )
    if messages is None:
      u = message.usage
      self.context = (
          (u.input_tokens or 0)
          + (u.cache_read_input_tokens or 0)
          + (u.cache_creation_input_tokens or 0)
      )
    return message

  async def ask(self, reserve: float, tool_choice: str = "auto") -> Any:
    """`call`, recovering once from a 400 that a restart of the conversation fixes.

    A full context or a refused thinking block restarts from notes. A task MCP
    tool whose schema Claude refuses switches all roles to mcp_find/mcp_call
    (the tool list changes, so the conversation restarts too).
    """
    try:
      return await self.call(reserve, tool_choice)
    except anthropic.BadRequestError as exc:
      schema = model.tool_schema_refused(exc) and self.toolbox.mcp.direct
      if not (schema or model.context_full(exc) or model.thinking_mismatch(exc)):
        raise
      await model.log(self.session, f"{self.name}: restarting after: {str(exc)[:500]}")
      if schema:
        self.toolbox.mcp.use_catalog()
        self.set_tools()
      if len(self.messages) > 1:
        await self.compact(reserve, full=True)
    return await self.call(reserve, tool_choice)

  async def run(self, until: float, last: bool = False) -> str:
    """Runs the tool loop until Claude answers, wrapping up when `until` seconds are left.

    Args:
      until: Seconds before the task deadline at which this step wraps up.
      last: Whether this is the task's last step; its wrap-up may use all the
        time left instead of a share of it.

    Returns:
      The answer (empty if none came).
    """
    nudges, head = 0, ""  # head: an answer cut off at the output limit
    while True:
      left = self.session.time_left()
      if left is not None and left <= until:
        return await self.wrap_up(head, last)
      try:
        reply = await self.ask(reserve=until)
      except model.FAILURES as exc:
        if not isinstance(exc, (model.CutOff, model.OutOfTime)):
          await model.log(self.session, f"{self.name}: giving up on the model: {type(exc).__name__}")
        return await self.wrap_up(head, last)
      text = text_of(reply)
      calls = [b for b in reply.content if b.type == "tool_use"]
      if text or calls:
        self.messages.append({"role": "assistant", "content": reply.content})
      if reply.stop_reason == "refusal":
        await model.log(self.session, f"{self.name}: refusal {reply.stop_details}")
      if not calls:
        if reply.stop_reason == "max_tokens" and nudges < MAX_NUDGES:
          nudges += 1
          if text:
            head += text
            self.add_user(
                "Your reply was cut off at the output limit. Continue where it"
                " stopped, and put long content in files rather than in a reply."
            )
          else:  # the whole budget went to thinking
            self.max_tokens = min(2 * self.max_tokens, model.OUTPUT_CEILING)
          continue
        if text or nudges >= MAX_NUDGES:
          return self.answered(head + text)
        nudges += 1
        self.add_user("Continue the task; when it is done, reply with your answer.")
        continue
      nudges, head = 0, ""
      results = await self.run_tools(calls, until, cut=reply.stop_reason == "max_tokens")
      left = self.session.time_left()
      if left is not None:
        results.append(text_block(f"[{max(0, int((left - until) // 60))} minutes left for this step]"))
      self.messages.append({"role": "user", "content": results})
      if self.final and not self.answer:  # a cancel before any answer still reports the work
        self.session.final_message = self.fallback()
      if self.context > COMPACT_AT_TOKENS:
        await self.compact(until)

  async def run_tools(self, calls: list[Any], until: float, cut: bool) -> list[dict]:
    """Runs the turn's tool calls (a few at a time) and returns their tool_result blocks."""

    async def one(call):
      if cut:  # its input may be incomplete: never run it
        return [text_block(
            "error: your reply hit the output limit inside this call, so it was"
            " not run; write large content in parts"
        )], True
      if not isinstance(call.input, dict):
        return [text_block("error: the input must be a JSON object")], True
      async with self.slots:
        await model.log(self.session, f"{self.name}: {describe(call.name, call.input)}")
        left = self.session.time_left()
        return await self.toolbox.run(
            call.name, call.input, None if left is None else left - until
        )

    done = await asyncio.gather(*(one(c) for c in calls))
    return [
        {
            "type": "tool_result",
            "tool_use_id": call.id,
            "content": self.budget_images(blocks),
            **({"is_error": True} if error else {}),
        }
        for call, (blocks, error) in zip(calls, done)
    ]

  def budget_images(self, blocks: list[dict]) -> list[dict]:
    """Replaces images beyond the conversation's image budget by a note."""
    out = []
    for b in blocks:
      if b["type"] == "image":
        size = len(b["source"]["data"])
        if self.images >= MAX_IMAGES or self.image_b64 + size > MAX_IMAGE_B64:
          out.append(text_block(
              "[image not shown: this conversation holds too many images;"
              " describe what you need from it with other tools]"
          ))
          continue
        self.images, self.image_b64 = self.images + 1, self.image_b64 + size
      out.append(b)
    return out

  async def wrap_up(self, head: str, last: bool) -> str:
    """Asks for the answer without tools, within the step's wrap-up time."""
    left = self.session.time_left()
    if left is None:
      reserve = 0.0
    else:
      reserve = 5.0 if last else left - min(WRAP_UP_SEC, max(30, left / 5))
    await model.log(self.session, f"{self.name}: wrap-up")
    self.add_user(WRAP_UP)
    try:
      reply = await self.ask(reserve=reserve, tool_choice="none")
    except model.FAILURES as exc:
      await model.log(self.session, f"{self.name}: wrap-up failed: {type(exc).__name__}")
      return self.answered(head)
    text = head + text_of(reply)
    if text:
      self.messages.append({"role": "assistant", "content": reply.content})
    return self.answered(text)

  async def compact(self, reserve: float, full: bool = False) -> None:
    """Restarts the conversation from the role's prompt and Claude's notes on the work.

    With `full`, the notes come from a fresh conversation holding a text-only
    transcript, and the conversation restarts even without notes.
    """
    if full:
      request = [{"role": "user", "content": TRANSCRIPT + transcript(self.messages) + "\n\n" + NOTES}]
    else:
      last = self.messages[-1]
      request = [*self.messages[:-1], {**last, "content": [
          *([text_block(last["content"])] if isinstance(last["content"], str) else last["content"]),
          text_block(NOTES),
      ]}]
    try:
      notes = text_of(await self.call(reserve, "none", messages=request))
    except model.FAILURES as exc:
      await model.log(self.session, f"{self.name}: notes failed: {type(exc).__name__}: {str(exc)[:300]}")
      notes = ""
    if not notes and not full:
      return  # keep going; the next check tries again
    self.notes = notes or self.notes
    await model.log(self.session, f"{self.name}: context restarted from notes ({len(notes)} chars)")
    self.restart(
        f"{self.prompt}\n\n## Your notes on the work so far\n(The earlier turns"
        " were removed to save context; check files you wrote with your tools"
        " when in doubt.)\n"
        + (self.notes or "(no notes could be written; inspect the files to see what was done)")
        + "\n\nContinue the task."
    )
