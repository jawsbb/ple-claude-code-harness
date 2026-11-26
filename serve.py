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

"""Runs the official Claude Code CLI on a task, its tools acting in the task container.

Per task: connect the task's MCP servers, start the local MCP server
(`mcp_server.py`) that serves the task-container tools, then run
`claude -p` (`claude_cli.py`) with the task on stdin until it answers. A run
that ends without an answer is resumed (`--resume`, same session): after a
subscription usage limit, once the limit resets (dev runs only); after an
error, a few times. Near the deadline the CLI is stopped and, if it has not
answered, resumed once to write the final message. The task always ends with
`done` and a final message once the model has produced output.

`MAX_TASK_SEC` (set in `submission.yaml`) caps the active time of a task:
time spent waiting for a usage limit to reset does not count.
"""

from __future__ import annotations

import asyncio
import json
import os
import pathlib
import tempfile
import time
import uuid

import claude_cli
import guard
import taskbridge
from claude_cli import log
from mcp_server import TaskMCPServer
from tools import Toolbox

# seconds left at which tool results tell Claude to finish, and at which the CLI
# is stopped (each at most this share of a short task)
WRAP_UP_SEC, WRAP_UP_SHARE = 900, 0.25
STOP_SEC, STOP_SHARE = 300, 0.1
# the run that only writes the final message needs this long, and is stopped
# this long before the deadline
SUMMARY_MIN_SEC, SUMMARY_STOP_SEC = 120, 30
# after a usage limit: resume this long after the announced reset, poll this
# often when no reset time is known, and resume only with this much work time
# left
RESET_MARGIN_SEC, POLL_SEC, MIN_WORK_SEC = 60, 900, 600
HEARTBEAT_SEC = 600
# resumes after runs that ended in an error (not a usage limit)
MAX_ERROR_RESUMES, ERROR_WAIT_SEC = 3, 30

NOTE = """You are an expert engineer working on a task in a Linux container with no internet access. Your tools \
are the `task` MCP tools: `bash` runs a command in the container (each call is a new shell in {workdir}; only \
files persist), `read_file`, `write_file` and `edit_file` work on the container's files, and `read_file` shows \
images (PNG, JPEG, GIF, WEBP, ...) so you can look at drawings; render other formats such as PDF pages to PNG \
first. Paths that Claude Code itself mentions (for example under ~/.claude or tool-results) are not in the \
container; always work with the container's own paths.

How to work:
- Read the whole instruction first, then every file it points to. If the instruction and a brief in the \
workspace (such as task.md) disagree, the instruction wins.
- Before you design or answer, list every source in a working note that is not a deliverable: each file in the \
workspace (with its page or sheet count) and each kind of record the task's tools expose, including comments, \
replies, history, revisions, attachments and message threads. Mark each source once you have read it in full; \
output from head, grep or a search snippet is not a full read. Read in full the sources the instruction names and \
every record about an item in scope, with all its comments and revision blocks; open the others when they may \
bear on the answer.
- When two sources give a different value, date or status for the same thing, decide which one governs (for \
example the latest revision or the signed record), use it, and report the discrepancy as a finding.
- When the task asks for a register of requirements or constraints, build it as you go: one requirement per row, \
citing the governing, current document and clause (not a superseded or out-of-scope one).
- Write a first complete version of every deliverable early, at the exact path, file name and format asked for, \
then improve it. A missing file scores nothing; the last version on disk is graded.
- Compute numbers with Python scripts in the container, not by hand; check units; do not round intermediate values.
- Follow every format rule of the task exactly (file types, sheet, column and section names, values or formulas, \
layers, no placeholders). Produce office and binary formats (docx, xlsx, pdf, ...) with code so they are real \
files of that format.
- The task's world has its own date: use the dates the task and its files give, never the real clock or the \
system date.
- Nobody answers questions during the task: decide, state your assumption, and go on.
- Answer the question as the record stands on the task's date. If a precondition is not met on the record, \
the answer is no, not yet or hold, followed by what must happen first; never "yes, if ...". When every \
precondition is met, say so plainly. A decision must keep in place any later hold point that depends on it.
- For every date, value or verdict you derive, state the rule that produces it and its source (document and \
clause or section).
- Before you finish, open every deliverable again and check that it is complete and readable.
- End with a reply that calls no tool: your final message, graded together with your files. Say precisely what \
you delivered, where each file is, the key results and numbers, and the assumptions you made.
{time}
""" + guard.PROMPT

TIME = "\nYou have about {minutes} minutes in all; the time left is shown after each tool result.\n"
NEARLY_UP = (
    " Time is nearly up: start nothing new, make sure every deliverable is complete and saved,"
    " then reply with your final message."
)
CONTINUE = (
    "Your work was interrupted ({why}) and can go on now. Continue the task where you stopped;"
    " check the state of your files first if you are unsure."
)
SUMMARY = (
    "Time is up: do not call any more tools. Reply now with your final message: what you"
    " delivered, where each file is, the key results and numbers, the assumptions you made,"
    " and anything left unfinished."
)


class Clock:
  """Time left for the task: its deadline and the optional active-time cap."""

  def __init__(self, session: taskbridge.Session, cap: float | None):
    self.session, self.cap = session, cap
    self.start, self.paused = time.monotonic(), 0.0

  def active(self) -> float:
    return time.monotonic() - self.start - self.paused

  def left(self) -> float | None:
    left = self.session.time_left()
    if not self.cap:
      return left
    capped = self.cap - self.active()
    return capped if left is None else min(left, capped)

  async def pause(self, seconds: float, why: str) -> None:
    """Waits `seconds` without counting them as active time, logging now and then."""
    begun = time.monotonic()
    until = time.time() + seconds
    await announce(self.session, f"paused for {why} until {stamp(until)} ({seconds / 60:.0f} min)")
    try:
      while (rest := until - time.time()) > 0:
        await asyncio.sleep(min(rest, HEARTBEAT_SEC))
        if until - time.time() > 0:
          await announce(self.session, f"still paused, resuming at {stamp(until)}")
    finally:
      self.paused += time.monotonic() - begun
    await announce(self.session, f"pause over after {(time.monotonic() - begun) / 60:.0f} min")


def stamp(epoch: float) -> str:
  return time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime(epoch))


async def announce(session: taskbridge.Session, text: str) -> None:
  log(text)
  await session.log(text)


def cap_from_env() -> float | None:
  return taskbridge.positive_int(os.environ.get("MAX_TASK_SEC"), 0) or None


async def solve(session: taskbridge.Session) -> str:
  clock = Clock(session, cap_from_env())
  total = clock.left()
  wrap_up = 0 if total is None else min(WRAP_UP_SEC, total * WRAP_UP_SHARE)
  stop = 0 if total is None else min(STOP_SEC, total * STOP_SHARE)
  log(f"task: workdir {session.workdir}, model {claude_cli.MODEL}, effort {claude_cli.EFFORT},"
      f" {'subscription' if claude_cli.subscription() else 'API key'}, {len(session.mcp_servers)}"
      f" MCP server(s), deadline {session.time_left()} s, cap {clock.cap} s")
  toolbox = Toolbox(session)
  await toolbox.mcp.connect(lambda text: announce(session, text))

  def time_note() -> str:
    left = clock.left()
    if left is None:
      return ""
    note = f"[about {max(0, int((left - stop) // 60))} minutes left]"
    return note + NEARLY_UP if left <= wrap_up else note

  def bash_cap() -> float | None:
    left = clock.left()
    return None if left is None else max(1.0, left - stop)

  minutes = "" if total is None else TIME.format(minutes=int((total - stop) // 60))
  note = NOTE.format(workdir=session.workdir, time=minutes) + toolbox.mcp.prompt
  totals: dict[str, int] = {}
  home = os.environ.get("HOME") or None
  with tempfile.TemporaryDirectory(prefix="claude-", dir=home, ignore_cleanup_errors=True) as scratch:
    root = pathlib.Path(scratch)
    (root / "work").mkdir()
    async with TaskMCPServer(toolbox, time_note, bash_cap) as server:
      mcp = root / "mcp.json"
      mcp.write_text(json.dumps(server.config(claude_cli.TOOL_TIMEOUT_MS)))
      env = claude_cli.environment(str(root / "config"))

      sid, started, errors, notes = str(uuid.uuid4()), False, 0, ""
      prompt: str | None = None

      async def cli(resume: bool, prompt: str | None, until: float) -> tuple[claude_cli.Run, bool]:
        """Runs the CLI until it exits or `until` seconds are left (then it is stopped: True)."""
        nonlocal notes
        run = claude_cli.Run(session, totals, toolbox.report)
        log(f"claude: {'resume' if resume else 'start'} session {sid}")
        left = clock.left()
        # this timer stops the CLI (the cap counts too), not run_process's own
        job = taskbridge.run_process(
            claude_cli.argv(str(mcp), note, sid, resume, prompt), session, env=env,
            cwd=str(root / "work"), stdin=None if resume else session.instruction.encode(),
            on_line=run.on_line, stop_before_sec=0, log_prefix="claude: ",
        )
        stopped = False
        try:
          done = await asyncio.wait_for(job, None if left is None else max(0.0, left - until))
          log(f"claude: exited with {done.code}")
        except asyncio.TimeoutError:
          await announce(session, "claude: stopped for time")
          stopped = True
        await run.flush()
        notes = run.notes or notes
        return run, stopped

      def final() -> str:
        return toolbox.report(notes)

      try:
        while True:
          run, stopped = await cli(started, prompt, stop)
          if run.answer:
            return run.answer
          if run.replies:
            started = True
          elif not started and not run.limited and errors >= MAX_ERROR_RESUMES:
            raise RuntimeError(f"claude ended before the model answered: {run.result}")
          if stopped:
            break
          if run.limited:
            wait = POLL_SEC if run.resets_at is None else run.resets_at - time.time() + RESET_MARGIN_SEC
            deadline = session.time_left()
            if deadline is not None and wait > deadline - stop - MIN_WORK_SEC:
              await announce(session, "usage limit: the reset comes too late for this task; finishing")
              return final()
            why = "the usage limit" + ("" if run.resets_at else " (reset time unknown, polling)")
            await clock.pause(max(0.0, wait), why)
            prompt = CONTINUE.format(why="a usage limit")
          else:
            errors += 1
            left = clock.left()
            if errors > MAX_ERROR_RESUMES or (left is not None and left - stop < MIN_WORK_SEC):
              return final()
            await asyncio.sleep(ERROR_WAIT_SEC)
            prompt = CONTINUE.format(why="an error")
          if not started:
            sid, prompt = str(uuid.uuid4()), None  # no conversation to resume yet
        left = clock.left()
        if started and left is not None and left - SUMMARY_STOP_SEC >= SUMMARY_MIN_SEC:
          run, _ = await cli(True, SUMMARY, SUMMARY_STOP_SEC)
          if run.answer:
            return run.answer
        return final()
      finally:
        log(f"task tokens: {totals}, tool calls {server.calls}, active {clock.active():.0f} s,"
            f" paused {clock.paused:.0f} s")


if __name__ == "__main__":
  taskbridge.run(solve)
