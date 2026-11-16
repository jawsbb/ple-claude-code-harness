# Copyright 2026 ple-harness authors
# Licensed under the Apache License, Version 2.0 (see LICENSE).
"""A tiny task run through serve.solve with the real CLI, on this machine.

  CLAUDE_CODE_OAUTH_TOKEN=... EFFORT=low python dev/smoke_local.py

The fake session from dev/test_serve.py plays the evaluator, running commands
in a temporary directory here instead of a task container. It checks the
CLI's tools (bash, write_file, read_file of a picture), the final message and
the usage report with one cheap task. Not used by the harness.
"""

from __future__ import annotations

import asyncio
import pathlib
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from PIL import Image  # noqa: E402

import serve  # noqa: E402
from test_serve import FakeSession  # noqa: E402

TASK = """Work in {dir}. 1. Create the file {dir}/hello.txt whose entire content is the single line HELLO \
(use write_file). 2. Look at the picture {dir}/shape.png with read_file and say in your final message what \
colour the shape is. 3. Report the output of the command `python3 -c "print(6*7)"` run with bash. Then stop."""


async def main() -> int:
  with tempfile.TemporaryDirectory() as tmp:
    Image.new("RGB", (64, 64), "blue").save(pathlib.Path(tmp, "shape.png"))
    session = FakeSession(tmp, 900)
    session.instruction = TASK.format(dir=tmp)
    answer = await serve.solve(session)
    hello = pathlib.Path(tmp, "hello.txt")
    print("\n=== final message ===\n" + answer)
    print("=== hello.txt ===", repr(hello.read_text()) if hello.exists() else "(missing)")
    print("=== usage reports ===", session.usages)
    ok = hello.exists() and hello.read_text().strip() == "HELLO" and "42" in answer and "blue" in answer.lower()
    print("SMOKE", "OK" if ok else "FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
  sys.exit(asyncio.run(main()))
