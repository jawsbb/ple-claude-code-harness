#!/usr/bin/env python3
# Copyright 2026 ple-harness authors
# Licensed under the Apache License, Version 2.0 (see LICENSE).
"""Stands in for the Claude Code CLI in dev/test_serve.py: replays stream-json events.

FAKE_CLAUDE_PLAN is a JSON list with one scenario per call ("limit", "limit_no_reset",
"limit_late", "error", "answer"); FAKE_CLAUDE_LOG gets one JSON line per call (argv, stdin).
"""
import json
import os
import sys
import time

log = os.environ["FAKE_CLAUDE_LOG"]
calls = sum(1 for _ in open(log)) if os.path.exists(log) else 0
plan = json.loads(os.environ["FAKE_CLAUDE_PLAN"])
step = plan[min(calls, len(plan) - 1)]
stdin = "" if "--resume" in sys.argv else sys.stdin.read()
with open(log, "a") as f:
  f.write(json.dumps({"argv": sys.argv[1:], "stdin": stdin}) + "\n")
sid = sys.argv[sys.argv.index("--resume" if "--resume" in sys.argv else "--session-id") + 1]


def emit(event):
  print(json.dumps({**event, "session_id": sid}), flush=True)


emit({"type": "system", "subtype": "init", "model": "claude-opus-5-5", "tools": [], "apiKeySource": "none"})
usage = {"input_tokens": 10, "cache_read_input_tokens": 100, "cache_creation_input_tokens": 5, "output_tokens": 7}
emit({"type": "assistant", "message": {"id": f"m{calls}", "model": "claude-opus-5-5", "usage": usage,
                                        "content": [{"type": "text", "text": f"working, call {calls}"}]}})
if step.startswith("limit"):
  reset = {"limit": time.time() + 2, "limit_late": time.time() + 10 * 86400, "limit_no_reset": None}[step]
  info = {"status": "rejected", "rateLimitType": "five_hour"}
  if reset:
    info["resetsAt"] = int(reset)
  emit({"type": "rate_limit_event", "rate_limit_info": info})
  emit({"type": "assistant", "error": "rate_limit",
        "message": {"id": "x", "model": "<synthetic>", "content": [{"type": "text", "text": "You've hit your session limit · resets 3:45pm"}]}})
  emit({"type": "result", "subtype": "success", "is_error": True, "result": "You've hit your session limit · resets 3:45pm"})
elif step == "error":
  emit({"type": "result", "subtype": "error_during_execution", "is_error": True, "errors": ["boom"]})
else:
  emit({"type": "result", "subtype": "success", "is_error": False, "result": f"FINAL after {calls + 1} calls"})
