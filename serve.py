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

"""Plan-work-verify harness on Claude through the Anthropic Messages API.

Roles and time budget come from the kit's `plan-verify` sample:

1. The planner inspects the task's files and writes a plan describing each
   deliverable, its path and format, and how to verify it.
2. The worker executes the task using the plan; its answer becomes the final
   message.
3. The verifier starts with a fresh conversation containing only the task, the
   plan, and the worker's summary. It inspects the deliverables and replies
   `PASS` or lists specific gaps, which are sent back to the worker for up to
   `MAX_FIX_ROUNDS` rounds while sufficient time remains.

The planner and verifier get `bash`, `read_file` and the task's MCP tools, and
are told not to change anything. The agent loop is in `agent.py`, the model
call in `model.py`, the tools in `tools.py` and `task_mcp.py`.
"""

from __future__ import annotations

import sys

import anthropic

import model
import taskbridge
from agent import WRAP_UP_SEC, Agent
from tools import Toolbox

# the planner wraps up once it has used this share of the task's time
PLAN_SHARE = 0.1
# the worker wraps up when this share is left, to keep time for checking and
# fixing
CHECK_SHARE = 0.25
# a check or a fix round starts only with this long to work before its own
# wrap-up
MIN_STEP_SEC = 120
MAX_FIX_ROUNDS = 2

CONTAINER = """Your tools act in a Linux container with no internet access; bash starts in {workdir}. read_file \
shows images, so you can look at drawings and pictures (convert other formats to PNG first if needed). \
{time}{mcp}"""

PLANNER = """You plan an engineering task that another engineer will carry out. Inspect the task's files and tools, \
but do not create or change any file or any data held by the task's tools. Then reply with the plan: each \
deliverable with its exact path and format, what it must contain, the data and method to use, and how to check it.

""" + CONTAINER

WORKER = """You are an expert engineer working on a task. A plan for the task follows it; use it, and correct it \
where the files show it is wrong.

How to work:
- Read the whole task, then look at the files you were given before choosing an approach.
- Compute numbers with code rather than by hand, and check units.
- Write each deliverable exactly where, under the name and in the format the task asks for. Write it early, then \
improve it. Produce office and binary formats (docx, xlsx, pdf, ...) with code so they are real files of that format.
- Before you finish, open every deliverable again and check that it is complete and readable.

When you are done, reply without calling a tool: a short summary of each deliverable, where it is, and the key \
results. That answer is graded together with your files.

""" + CONTAINER

VERIFIER = """You check an engineer's work on a task. You get the task, the plan, and the engineer's summary of what \
was delivered. Open every deliverable with your tools and check it against the task: the path, the format, every \
part the task asks for, and the key numbers, recomputed. Do not create or change any file or any data held by the \
task's tools. If everything holds, reply with the single word PASS and nothing else. Otherwise reply with a numbered \
list of the gaps, each specific enough to fix.

""" + CONTAINER


async def solve(session: taskbridge.Session) -> str:
  """Runs the planner, worker and verifier on `session`; returns the final message."""
  print(
      f"task: workdir {session.workdir}, model {model.MODEL}, effort"
      f" {model.EFFORT}, {len(session.mcp_servers)} MCP server(s),"
      f" {session.time_left()} s",
      file=sys.stderr,
      flush=True,
  )
  totals = model.Totals()
  toolbox = Toolbox(session)
  try:
    await toolbox.mcp.connect(lambda text: model.log(session, text))
    return await roles(session, toolbox, totals)
  finally:
    print(f"task tokens: {totals}", file=sys.stderr, flush=True)


async def roles(session: taskbridge.Session, toolbox: Toolbox, totals: model.Totals) -> str:
  total = session.time_left()

  def until(share: float) -> float:
    """Seconds left on the task clock when `share` of its time remains."""
    return 0 if total is None else total * share

  def time_for(wrap_up: float) -> bool:
    """Whether a step can work `MIN_STEP_SEC` before its wrap-up."""
    left = session.time_left()
    return left is None or left - wrap_up >= MIN_STEP_SEC

  def agent(name, system, read_only, prompt, wrap_up, final=False):
    left = session.time_left()
    time = (
        ""
        if left is None
        else f"You have about {int((left - wrap_up) // 60)} minutes for this step; the time left is shown"
        " after your tool results."
    )
    return Agent(
        session,
        toolbox,
        totals,
        name,
        system.format(workdir=session.workdir, time=time, mcp=toolbox.mcp.prompt),
        read_only,
        prompt,
        final,
    )

  task = session.instruction
  planner = agent("planner", PLANNER, True, task, until(1 - PLAN_SHARE))
  try:
    plan = await planner.run(until(1 - PLAN_SHARE))
  except anthropic.APIError as exc:  # the worker can do without a plan
    await model.log(session, f"planner failed: {exc}")
    plan = ""
  await model.log(session, f"plan: {plan[:1000]}")
  worker = agent(
      "worker",
      WORKER,
      False,
      f"{task}\n\n## Plan\n{plan or '(no plan)'}",
      until(CHECK_SHARE),
      final=True,
  )
  summary = await worker.run(until(CHECK_SHARE))
  for _ in range(MAX_FIX_ROUNDS):
    if not time_for(until(CHECK_SHARE / 2)):
      break
    review = (
        f"## Task\n{task}\n\n## Plan\n{plan}\n\n## The engineer's"
        f" summary\n{summary}"
    )
    verifier = agent("verifier", VERIFIER, True, review, until(CHECK_SHARE / 2))
    try:
      verdict = await verifier.run(until(CHECK_SHARE / 2))
    except anthropic.APIError as exc:  # keep the work as it is
      await model.log(session, f"verifier failed: {exc}")
      break
    await model.log(session, f"verifier: {verdict[:1000]}")
    # PASS alone in any letter case (Markdown emphasis and a full stop aside),
    # or an empty reply, names no gaps
    if verdict.strip("*_. \r\n\t").upper() in ("", "PASS") or not time_for(WRAP_UP_SEC):
      break
    worker.add_user(
        "A reviewer checked your files and found these"
        f" gaps:\n{verdict}\n\nFix them, then reply with your updated summary."
    )
    summary = await worker.run(WRAP_UP_SEC, last=True) or summary
  return summary or session.final_message


if __name__ == "__main__":
  taskbridge.run(solve)
