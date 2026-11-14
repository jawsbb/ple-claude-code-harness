# ple-harness: plan, work, verify on Claude Opus 5.5 (Anthropic Messages API)

A Python harness for the PLE benchmark. Each task runs three roles in separate
conversations: a planner (read-only) writes a plan per deliverable, a worker
produces the deliverables and the final message, and a verifier with a fresh
context checks the files and sends gaps back to the worker (up to two rounds).

It calls Claude through the native Anthropic Messages API with the official
`anthropic` SDK. The evaluator sets `ANTHROPIC_BASE_URL`, `ANTHROPIC_API_KEY`
and `MODEL_NAME` both for local `anthropic/claude-opus-5-5` runs and for the
`google-cloud/claude-opus-5-5` gateway, so dev and submission share one code
path.

| File | Purpose |
|---|---|
| `serve.py` | Role prompts, time budget per role, entry point |
| `agent.py` | Tool loop of one conversation: deadlines, wrap-up, compaction, final message |
| `model.py` | Streamed Messages call: effort, caching, retries, token usage log |
| `tools.py` | `bash`, `read_file` (images as image blocks), `write_file`, `edit_file` |
| `task_mcp.py` | The task's MCP tools: direct tools or `mcp_find`/`mcp_call` |
| `guard.py` | Fair play: refuses tool calls on grading paths, hides them in listings |
| `taskbridge.py` | The kit's protocol library, unchanged |

## Design

- **Requests**: adaptive thinking, `output_config.effort` from `EFFORT`
  (default `max`, set in `submission.yaml`), `max_tokens` 64000 (doubled up
  to 128K if a turn spends it all on thinking), streaming, `tool_choice`
  `auto` or `none` only. No sampling parameters, strict tools, beta headers,
  mid-conversation system messages or provider-hosted tools.
- **Caching**: `cache_control` on the system prompt and on the last two user
  turns (3 of 4 breakpoints); system prompt and tools stay fixed for a
  conversation.
- **Context**: append-only conversations, so Claude's thinking blocks stay
  valid. At `COMPACT_AT_TOKENS` (default 250000) Claude writes notes and the
  conversation restarts from the role's prompt plus the notes (250000 stays far
  below Opus 5.5's 1M window and bounds the cost per turn). If the API says
  the context is full, or refuses a replayed thinking block, the notes come
  from a fresh conversation holding a text-only transcript of the work.
- **Deadlines**: each role wraps up at its share of `agent_timeout_sec` with a
  tool-less call; tool results show the minutes left; bash timeouts stop at the
  step's deadline. The final message is the worker's latest tool-free answer
  (never interim text), or the fallback summary before any answer, so a cancel
  still sends `done` with a summary.
- **Retries**: 408/409/429/5xx, connection errors, in-stream errors and streams
  without a stop reason are retried with backoff until the role's deadline
  (partial replies discarded); a 400 is never resent unchanged. A role never
  raises a model failure: it wraps up, and a worker without an answer leaves a
  fallback summary (files written, latest notes), so the task always ends with
  `done`. MCP tools whose schema the API refuses fall back to
  `mcp_find`/`mcp_call`.
- **Fair play**: paths in directories named `tests`, `verifiers`,
  `.golden_snapshots` or under `tools/helpers` are refused by every tool,
  stated off-limits in the system prompt, and hidden from command output.
- **Usage**: every call logs input, cache read/write and output tokens to
  stderr (`serve.log`) with running task totals, and reports `usage` to the
  evaluator.

Optional `env:` settings: `EFFORT`, `MAX_OUTPUT_TOKENS`, `COMPACT_AT_TOKENS`.

## Attribution

Derived from the PLE kit's sample submissions (Apache-2.0, Copyright 2026
Google LLC): role orchestration and time budget from `plan-verify`; MCP
discovery, tool clipping, bash timeout, retries and deadline handling from
`custom-openai`; image viewing from `agy-gemini` and `pi-opus`; `taskbridge.py`
unchanged.

## License

Apache-2.0, see `LICENSE`.
