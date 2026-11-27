# Copyright 2026 ple-harness authors
# Licensed under the Apache License, Version 2.0 (see LICENSE).
"""Offline checks of the harness: no model, no container.

  python -m unittest discover -s dev     (from the repository root)

A fake session stands in for the evaluator (commands run in a local temporary
directory) and dev/fake_claude.py for the CLI, so the usage-limit pause, the
resume of the same session, the active-time cap and the MCP server are
exercised without spending any quota.
"""

from __future__ import annotations

import asyncio
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import claude_cli  # noqa: E402
import serve  # noqa: E402
from mcp_server import TaskMCPServer  # noqa: E402
from tools import Toolbox  # noqa: E402


class FakeSession:
  """The parts of taskbridge.Session the harness uses; commands run locally."""

  def __init__(self, workdir: str, timeout: float | None):
    self.instruction, self.workdir, self.mcp_servers = "Do the task.", workdir, []
    self.limits = {"exec_timeout_sec": 600}
    self.deadline = None if timeout is None else time.monotonic() + timeout
    self.final_message, self.logs, self.usages = "", [], []

  def time_left(self):
    return None if self.deadline is None else self.deadline - time.monotonic()

  async def log(self, text):
    self.logs.append(text)

  async def usage(self, model, input_tokens=0, output_tokens=0, cache_read_tokens=0):
    self.usages.append((model, input_tokens, output_tokens, cache_read_tokens))

  async def exec(self, command, timeout_sec=120):
    p = await asyncio.create_subprocess_shell(
        command, cwd=self.workdir, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    out, _ = await p.communicate()
    return {"exit_code": p.returncode, "output": out.decode(), "truncated": False, "timed_out": False}

  async def read_file(self, path):
    return pathlib.Path(path).read_bytes()

  async def write_file(self, path, data, append=False):
    p = pathlib.Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("ab" if append else "wb") as f:
      f.write(data.encode() if isinstance(data, str) else data)
    return p.stat().st_size


class SolveTest(unittest.TestCase):
  """serve.solve with the fake CLI."""

  def setUp(self):
    self.tmp = tempfile.TemporaryDirectory()
    self.log = os.path.join(self.tmp.name, "calls.jsonl")
    self.saved = {k: getattr(serve, k) for k in ("RESET_MARGIN_SEC", "POLL_SEC", "ERROR_WAIT_SEC", "HEARTBEAT_SEC")}
    serve.RESET_MARGIN_SEC, serve.POLL_SEC, serve.ERROR_WAIT_SEC, serve.HEARTBEAT_SEC = 1, 2, 0, 1
    self.cli = claude_cli.CLAUDE
    claude_cli.CLAUDE = str(ROOT / "dev" / "fake_claude.py")
    os.environ["FAKE_CLAUDE_LOG"] = self.log
    os.environ["HOME"] = self.tmp.name

  def tearDown(self):
    claude_cli.CLAUDE = self.cli
    for k, v in self.saved.items():
      setattr(serve, k, v)
    os.environ.pop("MAX_TASK_SEC", None)
    self.tmp.cleanup()

  def solve(self, plan, timeout=3600.0):
    os.environ["FAKE_CLAUDE_PLAN"] = json.dumps(plan)
    session = FakeSession(self.tmp.name, timeout)
    answer = asyncio.run(serve.solve(session))
    calls = [json.loads(line) for line in pathlib.Path(self.log).read_text().splitlines()]
    return session, answer, calls

  def test_answer_first_run(self):
    session, answer, calls = self.solve(["answer"])
    self.assertEqual(answer, "FINAL after 1 calls")
    self.assertEqual(calls[0]["stdin"], "Do the task.")
    self.assertIn("--session-id", calls[0]["argv"])
    self.assertEqual(session.usages, [("claude-opus-5-5", 115, 7, 100)])
    argv = calls[0]["argv"]
    self.assertEqual(argv[argv.index("--effort") + 1], "medium")
    self.assertEqual(argv[argv.index("--tools") + 1], "")

  def test_pause_until_reset_then_resume_same_session(self):
    os.environ["MAX_TASK_SEC"] = "2.5"  # less than the run plus the pause: the pause must not count
    start = time.monotonic()
    session, answer, calls = self.solve(["limit", "answer"])
    self.assertEqual(answer, "FINAL after 2 calls")
    self.assertGreaterEqual(time.monotonic() - start, 1.5)  # waited for the reset
    sid = calls[0]["argv"][calls[0]["argv"].index("--session-id") + 1]
    self.assertEqual(calls[1]["argv"][calls[1]["argv"].index("--resume") + 1], sid)
    self.assertIn("usage limit", calls[1]["argv"][-1])
    self.assertTrue(any(t.startswith("paused for the usage limit until") for t in session.logs))
    self.assertTrue(any(t.startswith("pause over") for t in session.logs))

  def test_poll_without_reset_time(self):
    session, answer, calls = self.solve(["limit_no_reset", "limit_no_reset", "answer"])
    self.assertEqual(answer, "FINAL after 3 calls")
    self.assertTrue(any("polling" in t for t in session.logs))
    self.assertEqual(len(calls), 3)

  def test_reset_after_deadline_ends_cleanly(self):
    session, answer, calls = self.solve(["limit_late", "answer"])
    self.assertEqual(len(calls), 1)
    self.assertIn("The work stopped before a final summary was written", answer)
    self.assertIn("working, call 0", answer)
    self.assertTrue(session.final_message)

  def test_errors_resume_then_give_up(self):
    session, answer, calls = self.solve(["error"] * 10)
    self.assertEqual(len(calls), 1 + serve.MAX_ERROR_RESUMES)
    self.assertIn("The work stopped before a final summary was written", answer)


class RunTest(unittest.TestCase):
  """claude_cli.Run on real event shapes."""

  def test_rejected_window_reset_time(self):
    run = claude_cli.Run(FakeSession("/", None), {}, lambda notes: notes)
    asyncio.run(run.on_event({"type": "rate_limit_event", "rate_limit_info": {
        "status": "rejected", "resetsAt": 100, "unifiedWindows": {
            "five_hour": {"status": "rejected", "resetsAt": 200},
            "seven_day": {"status": "allowed", "resetsAt": 900}}}}))
    self.assertTrue(run.limited)
    self.assertEqual(run.resets_at, 200)

  def test_usage_reconciled_with_run_totals(self):
    session = FakeSession("/", None)
    run = claude_cli.Run(session, {}, lambda notes: notes)
    usage = {"input_tokens": 3, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 50, "output_tokens": 2}
    asyncio.run(run.on_event({"type": "assistant", "message": {"id": "a", "usage": usage, "content": []}}))
    asyncio.run(run.on_event({"type": "result", "subtype": "success", "is_error": False, "result": "x",
                              "modelUsage": {"claude-opus-5-5": {"inputTokens": 3, "outputTokens": 40,
                                                                 "cacheReadInputTokens": 0,
                                                                 "cacheCreationInputTokens": 50}}}))
    self.assertEqual(session.usages, [("claude-opus-5-5", 53, 2, 0), ("claude-opus-5-5", 0, 38, 0)])
    self.assertEqual(run.answer, "x")

  def test_allowed_is_no_limit(self):
    run = claude_cli.Run(FakeSession("/", None), {}, lambda notes: notes)
    asyncio.run(run.on_event({"type": "rate_limit_event", "rate_limit_info": {"status": "allowed", "resetsAt": 1}}))
    self.assertFalse(run.limited)


class MCPServerTest(unittest.TestCase):
  """The local MCP server over HTTP, as the CLI calls it."""

  def test_handshake_tools_and_guard(self):
    async def main():
      with tempfile.TemporaryDirectory() as tmp:
        session = FakeSession(tmp, 600)
        async with TaskMCPServer(Toolbox(session), lambda: "[note]") as server:
          def post(body):
            req = urllib.request.Request(server.endpoint, json.dumps(body).encode(), {
                "Content-Type": "application/json", "Accept": "application/json, text/event-stream"})
            with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(req) as r:
              return r.status, r.read()
          call = lambda body: asyncio.to_thread(post, body)
          init = json.loads((await call({"jsonrpc": "2.0", "id": 1, "method": "initialize",
                                         "params": {"protocolVersion": "2025-06-18"}}))[1])
          self.assertEqual(init["result"]["protocolVersion"], "2025-06-18")
          self.assertEqual((await call({"jsonrpc": "2.0", "method": "notifications/initialized"}))[0], 202)
          tools = json.loads((await call({"jsonrpc": "2.0", "id": 2, "method": "tools/list"}))[1])
          names = [t["name"] for t in tools["result"]["tools"]]
          self.assertEqual(names, ["bash", "read_file", "write_file", "edit_file"])
          ok = json.loads((await call({"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {
              "name": "bash", "arguments": {"command": "echo hi"}}}))[1])["result"]
          self.assertFalse(ok["isError"])
          self.assertIn("hi", ok["content"][0]["text"])
          self.assertEqual(ok["content"][-1]["text"], "[note]")
          refused = json.loads((await call({"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": {
              "name": "read_file", "arguments": {"path": "/app/tests/test_outputs.py"}}}))[1])["result"]
          self.assertTrue(refused["isError"])
          self.assertIn("refused", refused["content"][0]["text"])
          png = pathlib.Path(tmp, "a.png")
          from PIL import Image
          Image.new("RGB", (40, 30), "red").save(png)
          img = json.loads((await call({"jsonrpc": "2.0", "id": 5, "method": "tools/call", "params": {
              "name": "read_file", "arguments": {"path": str(png)}}}))[1])["result"]
          self.assertEqual(img["content"][0]["type"], "image")
          self.assertEqual(img["content"][0]["mimeType"], "image/png")
    asyncio.run(main())


if __name__ == "__main__":
  unittest.main()
