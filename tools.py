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

"""Tools that act in the task container: bash, files, and the task's MCP tools.

Ported from the kit's `custom-openai` sample (bash timeout, edit_file, output
clipping) with image viewing from `agy-gemini`/`pi-opus`: `read_file` and MCP
tools return pictures as image blocks, downscaled in the serve container so
Claude accepts them. Calls naming a grading path are refused (`guard.py`).
"""

from __future__ import annotations

import asyncio
import base64
import io
import json
import posixpath
from typing import Any

from PIL import Image

import guard
import taskbridge
from task_mcp import MCPTools

RESULT_CHARS = 30_000  # a longer tool result loses its middle
READ_LINES = 2000
# Claude limits images to 8000 px a side (2000 px once a request holds more
# than 20) and about 5 MB each; larger ones are scaled down here.
MAX_IMAGE_SIDE = 2000
MAX_IMAGE_BYTES = 3_500_000
# Pillow refuses images over twice this many pixels (about 240 MB decoded);
# decoding runs one image at a time (Toolbox.decoding) in the 4 GB container.
Image.MAX_IMAGE_PIXELS = 40_000_000
MEDIA = {"PNG": "image/png", "JPEG": "image/jpeg", "GIF": "image/gif", "WEBP": "image/webp"}


def tool(name: str, description: str, required: list[str], **props: Any) -> dict:
  return {
      "name": name,
      "description": description,
      "input_schema": {"type": "object", "properties": props, "required": required},
  }


BUILTIN = [
    tool(
        "bash",
        "Run a bash command in the task container and return its exit code and"
        " output (stdout and stderr). Each call starts a new shell in the"
        " working directory: only files persist between calls. Long output"
        " loses its middle.",
        ["command"],
        command={"type": "string"},
        timeout_sec={
            "type": "integer",
            "description": "Stop the command after this many seconds (default 120, at most 600).",
        },
    ),
    tool(
        "read_file",
        "Read a file from the task container. Text comes back as lines; an image"
        " (PNG, JPEG, GIF, WEBP, BMP, TIFF, ...) comes back as a picture you can"
        " look at. Other binary files (PDF, office documents, archives) must be"
        " inspected or converted with bash.",
        ["path"],
        path={"type": "string"},
        offset={"type": "integer", "description": "First line to show, from 1 (text only)."},
        limit={"type": "integer", "description": f"Number of lines to show (default {READ_LINES})."},
    ),
    tool(
        "write_file",
        "Create or overwrite a text file in the task container; parent"
        " directories are created.",
        ["path", "content"],
        path={"type": "string"},
        content={"type": "string"},
        append={
            "type": "boolean",
            "description": "Add to the end of the file instead (write a large file in parts).",
        },
    ),
    tool(
        "edit_file",
        "Replace exact text in a text file. old_text must occur exactly once"
        " unless replace_all is true.",
        ["path", "old_text", "new_text"],
        path={"type": "string"},
        old_text={"type": "string"},
        new_text={"type": "string"},
        replace_all={"type": "boolean"},
    ),
]
READ_ONLY = ("bash", "read_file")


def clip(text: str, limit: int = RESULT_CHARS) -> str:
  """Cuts the middle out of `text` beyond `limit` characters (2/3 head, 1/3 tail)."""
  if len(text) <= limit:
    return text
  head = limit * 2 // 3
  return (
      f"{text[:head]}\n[... {len(text) - limit} characters cut ...]\n"
      f"{text[-(limit - head):]}"
  )


def picture(data: bytes) -> tuple[str, bytes, str] | None:
  """Returns `(media_type, bytes, note)` Claude accepts, or None if `data` is no viewable image."""
  try:
    return _picture(data)
  # bytes from the task: any decoder failure means "not a viewable image"
  except Exception:  # pylint: disable=broad-exception-caught
    return None


def _picture(data: bytes) -> tuple[str, bytes, str]:
  img = Image.open(io.BytesIO(data))
  size = img.size
  if (
      img.format in MEDIA
      and img.mode in ("RGB", "RGBA", "L", "LA", "P")
      and max(size) <= MAX_IMAGE_SIDE
      and len(data) <= MAX_IMAGE_BYTES
      and not getattr(img, "is_animated", False)
  ):
    img.load()  # a corrupt image would make Claude refuse the request
    return MEDIA[img.format], data, f"{size[0]}x{size[1]} px"
  # JPEG decodes directly at a reduced scale
  img.draft("L" if img.mode == "L" else "RGB", (MAX_IMAGE_SIDE, MAX_IMAGE_SIDE))
  img.load()
  # bilevel and palette images are resampled in grey or colour, so thin lines
  # of a drawing survive the downscale
  if img.mode not in ("RGB", "RGBA", "L", "LA"):
    alpha = "A" in img.getbands() or "transparency" in img.info
    img = img.convert("L" if img.mode == "1" else "RGBA" if alpha else "RGB")
  if max(img.size) > MAX_IMAGE_SIDE:
    img.thumbnail((MAX_IMAGE_SIDE, MAX_IMAGE_SIDE), Image.LANCZOS)
  out = io.BytesIO()
  img.save(out, "PNG", optimize=True)
  media = "image/png"
  if out.tell() > MAX_IMAGE_BYTES:
    out = io.BytesIO()
    img.convert("RGB").save(out, "JPEG", quality=85)
    media = "image/jpeg"
  return media, out.getvalue(), f"{size[0]}x{size[1]} px, shown at {img.size[0]}x{img.size[1]}"


def image_block(media: str, data: bytes) -> dict[str, Any]:
  return {
      "type": "image",
      "source": {"type": "base64", "media_type": media, "data": base64.b64encode(data).decode()},
  }


def text_block(text: str) -> dict[str, Any]:
  # Claude refuses an empty text block
  return {"type": "text", "text": text or "(empty result)"}


class Toolbox:
  """Runs Claude's tool calls in the task container."""

  def __init__(self, session: taskbridge.Session):
    self.session = session
    self.mcp = MCPTools(session)
    self.written: list[str] = []  # files written with write_file or edit_file
    self.decoding = asyncio.Lock()  # one image decode at a time

  def report(self, notes: str) -> str:
    """A fallback summary: the files written through the tools, and the latest notes."""
    files = "\n".join(f"- {p}" for p in self.written) or "(none through write_file/edit_file)"
    text = f"The work stopped before a final summary was written.\n\nFiles written:\n{files}"
    return text + (f"\n\nLatest notes on the work:\n{notes}" if notes else "")

  def specs(self, read_only: bool) -> list[dict[str, Any]]:
    """Tool definitions for a role; fixed for the whole conversation."""
    builtin = [t for t in BUILTIN if not read_only or t["name"] in READ_ONLY]
    return builtin + self.mcp.specs

  def path(self, path: str) -> str:
    return path if path.startswith("/") else posixpath.join(self.session.workdir, path)

  async def run(
      self, name: str, args: dict[str, Any], max_sec: float | None
  ) -> tuple[list[dict[str, Any]], bool]:
    """Runs tool `name` and returns `(content blocks, is_error)` for its tool_result.

    `max_sec` caps a bash command's timeout (the time left in the step).
    Any failure goes back to Claude as an error result; only a cancel of the
    task propagates.
    """
    if (name == "bash" and guard.forbidden_command(str(args.get("command", "")))) or (
        self.mcp.handles(name) and name != "mcp_find" and guard.forbidden_arguments(args)
    ):
      return [text_block(guard.REFUSED)], True
    try:
      if self.mcp.handles(name):
        parts, error = await self.mcp.run(name, args)
        return await self.blocks(parts), error
      if name == "bash":
        return [text_block(await self.bash(max_sec, **args))], False
      if name == "read_file":
        return await self.read_file(**args), False
      if name == "write_file":
        return [text_block(await self.write_file(**args))], False
      if name == "edit_file":
        return [text_block(await self.edit_file(**args))], False
      return [text_block(f"error: there is no tool named {name}")], True
    except taskbridge.Cancelled:
      raise
    except taskbridge.TaskError as exc:
      return [text_block(f"error: {exc}")], True
    except PermissionError as exc:  # a grading path (Toolbox.file)
      return [text_block(str(exc))], True
    # a failing tool must never end the task
    except Exception as exc:  # pylint: disable=broad-exception-caught
      return [text_block(f"error: {type(exc).__name__}: {exc}")], True

  async def blocks(self, parts: list[Any]) -> list[dict[str, Any]]:
    """Turns MCP result parts (text, or `(mime, bytes)` images) into content blocks."""
    out = []
    for part in parts:
      if isinstance(part, str):
        out.append(text_block(clip(part)))
        continue
      shown = await self.picture(part[1])
      if shown:
        out += [image_block(shown[0], shown[1]), text_block(f"[image, {shown[2]}]")]
      else:
        out.append(text_block(f"[{part[0] or 'binary'} content that is not a readable image]"))
    return out

  def note_written(self, path: str) -> None:
    path = self.path(path)
    if path not in self.written:
      self.written.append(path)

  async def picture(self, data: bytes) -> tuple[str, bytes, str] | None:
    async with self.decoding:
      return await asyncio.to_thread(picture, data)

  def file(self, path: str) -> str:
    """The absolute path of a file tool's argument; refuses grading paths."""
    path = self.path(path)
    if guard.forbidden_path(path):
      raise PermissionError(guard.REFUSED)
    return path

  async def bash(self, max_sec: float | None, command: str, timeout_sec: Any = 120) -> str:
    cap = int(self.session.limits.get("exec_timeout_sec") or taskbridge.MAX_TIMEOUT_SEC)
    if max_sec is not None:
      cap = min(cap, max(1, int(max_sec)))
    result = await self.session.exec(command, taskbridge.positive_int(timeout_sec, 120, cap))
    note = " (timed out)" if result.get("timed_out") else ""
    if result.get("truncated"):
      note += " (output cut to its head and tail)"
    output = guard.hide(result["output"] or "(no output)")
    return clip(f"exit code {result['exit_code']}{note}\n{output}")

  async def read_file(self, path: str, offset: Any = 1, limit: Any = READ_LINES) -> list:
    data = await self.session.read_file(self.file(path))
    head = data[:8192]
    binary = b"\0" in head or data.startswith((b"%PDF", b"PK\x03\x04"))
    if binary or _looks_like_image(head):
      shown = await self.picture(data)
      if shown:
        return [image_block(shown[0], shown[1]), text_block(f"{path}: image, {shown[2]}")]
    if binary:
      return [text_block(
          f"{path} is a binary file ({len(data)} bytes); inspect or convert it with"
          " bash (for example python3, or command-line converters if installed)"
      )]
    lines = data.decode("utf-8", "replace").splitlines()
    if not lines:
      return [text_block(f"{path} is empty")]
    start = taskbridge.positive_int(offset, 1)
    if start > len(lines):
      return [text_block(f"{path} has {len(lines)} lines; offset {start} is past the end")]
    shown = lines[start - 1 : start - 1 + taskbridge.positive_int(limit, READ_LINES)]
    text = clip("\n".join(shown))
    if len(shown) < len(lines):
      text += f"\n[lines {start}-{start + len(shown) - 1} of {len(lines)}; use offset to read more]"
    return [text_block(text)]

  async def write_file(self, path: str, content: str, append: Any = False) -> str:
    size = await self.session.write_file(self.file(path), content, append=bool(append))
    self.note_written(path)
    return f"{path} now holds {size} bytes"

  async def edit_file(
      self, path: str, old_text: str, new_text: str, replace_all: Any = False
  ) -> str:
    text = (await self.session.read_file(self.file(path))).decode("utf-8")
    count = text.count(old_text) if old_text else 0
    if count == 0:
      return f"error: old_text was not found in {path}"
    if count > 1 and not replace_all:
      return (
          f"error: old_text occurs {count} times in {path}; add context to make"
          " it unique, or set replace_all"
      )
    await self.session.write_file(
        self.file(path), text.replace(old_text, new_text, -1 if replace_all else 1)
    )
    self.note_written(path)
    return f"replaced {count if replace_all else 1} occurrence(s) in {path}"


def _looks_like_image(head: bytes) -> bool:
  """Magic numbers of common image formats without a NUL in their first bytes."""
  return head.startswith((b"\x89PNG", b"\xff\xd8\xff", b"GIF8", b"BM", b"II*\0", b"MM\0*")) or (
      head[:4] == b"RIFF" and head[8:12] == b"WEBP"
  )


def describe(name: str, args: Any) -> str:
  """A short line describing a tool call, for the log."""
  return f"{name} {json.dumps(args, ensure_ascii=False)[:300]}"
