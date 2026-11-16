# Copyright 2026 ple-harness authors
# Licensed under the Apache License, Version 2.0 (see LICENSE).
"""Sends one small task to a running harness server and plays the evaluator.

  python dev/fake_evaluator.py ws://127.0.0.1:8765

Commands, reads and writes run in a temporary directory on this machine (not
a task container). Use it to check a server started by hand, for example the
serve image run with `docker run` on a subscription token (README). Not used
by the harness.
"""

from __future__ import annotations

import asyncio
import base64
import json
import pathlib
import subprocess
import sys
import tempfile

import websockets

TASK = """Create the file {dir}/hello.txt whose entire content is the single line HELLO, then report the \
output of `python3 -c "print(6*7)"` run with bash, and stop."""


async def answer(request: dict, root: str) -> dict:
  kind = request["type"]
  if kind == "exec":
    p = await asyncio.create_subprocess_shell(
        request["command"], cwd=root, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    out, _ = await p.communicate()
    return {"ok": True, "exit_code": p.returncode, "output": out.decode(errors="replace"),
            "truncated": False, "timed_out": False}
  path = pathlib.Path(request["path"])
  if kind == "read_file":
    if not path.is_file():
      return {"ok": False, "error": "no such file"}
    data = path.read_bytes()
    return {"ok": True, "content_b64": base64.b64encode(data).decode(), "size": len(data), "truncated": False}
  if kind == "write_file":
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("ab" if request.get("append") else "wb") as f:
      f.write(base64.b64decode(request["content_b64"]))
    return {"ok": True, "size": path.stat().st_size}
  return {"ok": False, "error": f"unsupported request {kind}"}


async def main(url: str) -> int:
  with tempfile.TemporaryDirectory() as root:
    task = {"type": "task", "protocol": 1, "session": "fake", "instruction": TASK.format(dir=root),
            "workdir": root, "mcp_servers": [],
            "limits": {"agent_timeout_sec": 900, "exec_timeout_sec": 600, "max_output_bytes": 100000,
                       "max_write_bytes": 10000000}}
    async with websockets.connect(url, max_size=16 << 20, ping_interval=None) as ws:
      await ws.send(json.dumps(task))
      async for frame in ws:
        message = json.loads(frame)
        if message["type"] in ("done", "error"):
          print(json.dumps(message, indent=1))
          break
        if message["type"] in ("log", "usage"):
          print(message["type"], json.dumps(message)[:300])
          continue
        result = await answer(message, root)
        await ws.send(json.dumps({"type": "result", "id": message["id"], **result}))
    hello = pathlib.Path(root, "hello.txt")
    ok = hello.is_file() and hello.read_text().strip() == "HELLO" and message["type"] == "done"
    print("FAKE EVALUATOR", "OK" if ok else "FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
  sys.exit(asyncio.run(main(sys.argv[1])))
