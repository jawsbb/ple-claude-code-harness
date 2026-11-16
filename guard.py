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

"""Keeps the agent away from grading files (fair play).

Task containers can hold the graders' files in directories named `tests`,
`verifiers`, `helpers` or `.golden_snapshots`. The harness
refuses tool calls that name such a path and hides output lines that show
one. A project folder with one of these names is unlikely; refusing it is the
safe default. Nothing here depends on a particular task.
"""

from __future__ import annotations

import posixpath
import re
from typing import Any

NAMES = ("tests", "verifiers", "helpers", ".golden_snapshots")
_NAME = r"(?:tests|verifiers|helpers|\.golden_snapshots)"
# A path naming one of them: `x/tests/...`, `./helpers/x`, `.../tests`.
PATH_MENTION = re.compile(
    rf"(?:^|[^\w.-]){_NAME}/|/{_NAME}(?![\w.-])|\.golden_snapshots"
)
# A bare name given to a command that reads or lists files (`cd tests`).
COMMAND_ARG = re.compile(
    r"\b(?:cd|ls|cat|less|more|head|tail|find|tree|du|stat|file|cp|mv|ln|rsync"
    r"|tar|zip|grep|rg|diff|pytest|python3?)\b[^;|&\n]*?(?<![\w./-])(?:tests|verifiers|helpers)(?![\w.-])"
)

PROMPT = (
    "Grading files are off-limits: never open, list, search or run anything in"
    " directories named tests, verifiers, helpers or .golden_snapshots,"
    " wherever they are. When you search the file system, prune"
    " them (for example: find / \\( -name tests -o -name verifiers -o -name helpers"
    " -o -name .golden_snapshots \\) -prune -o ... -print)."
)
REFUSED = (
    "error: refused: this names a grading path (tests, verifiers, helpers"
    " or .golden_snapshots), which is off-limits. Work from the"
    " task's own files; if a word in your command only looks like such a path,"
    " rephrase it or write the content with write_file."
)


def forbidden_path(path: str) -> bool:
  """Whether the absolute `path` lies in a grading directory."""
  return any(p in NAMES for p in posixpath.normpath(path).split("/"))


def forbidden_command(command: str) -> bool:
  return bool(PATH_MENTION.search(command) or COMMAND_ARG.search(command))


def forbidden_arguments(args: Any) -> bool:
  """Whether any string inside a tool's arguments names a grading path."""
  if isinstance(args, str):
    return bool(PATH_MENTION.search(args)) or args.strip("/") in NAMES
  if isinstance(args, dict):
    return any(forbidden_arguments(v) for v in args.values())
  if isinstance(args, list):
    return any(forbidden_arguments(v) for v in args)
  return False


def hide(output: str) -> str:
  """Drops output lines that show a grading path (from a find or a listing)."""
  lines = output.split("\n")
  kept = [line for line in lines if not PATH_MENTION.search(line)]
  if len(kept) == len(lines):
    return output
  return "\n".join(kept) + f"\n[{len(lines) - len(kept)} lines under grading paths hidden]"
