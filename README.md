# ple-harness (branch `claude-code`): the Claude Code CLI on the task container

A harness for the PLE benchmark that runs the official, unmodified Claude Code
CLI (`@anthropic-ai/claude-code` 2.1.325, pinned in `package.json` and
`package-lock.json`) headless on each task. The CLI runs in the serve
container; every tool it has acts in the task container.

| File | Purpose |
|---|---|
| `serve.py` | Per task: guidance appended to the system prompt, time budget, CLI runs and resumes (usage-limit pause, error resume, final-message run) |
| `claude_cli.py` | CLI command line and environment (auth, no network extras), stream-json reader: final message, usage, usage-limit detection |
| `mcp_server.py` | Local MCP server (streamable HTTP on 127.0.0.1) serving the task-container tools to the CLI |
| `tools.py` | `bash`, `read_file` (images as image content), `write_file`, `edit_file` |
| `task_mcp.py` | The task's own MCP tools: direct tools or `mcp_find`/`mcp_call` |
| `guard.py` | Fair play: refuses tool calls on grading paths, hides them in listings |
| `taskbridge.py` | The kit's protocol library, unchanged |
| `dev/` | Offline tests (`test_serve.py`, fake CLI), a cheap local smoke run (`smoke_local.py`) and a one-task fake evaluator for a hand-started server (`fake_evaluator.py`); not used by the harness |

## How the CLI runs

`claude -p --output-format stream-json --verbose --model $MODEL_NAME --effort $EFFORT
--autocompact 250k --tools "" --mcp-config <local server> --strict-mcp-config
--allowedTools mcp__task --permission-mode dontAsk --setting-sources ""
--disable-slash-commands --append-system-prompt <guidance> --session-id <uuid>`,
with the task on stdin; later runs use `--resume <uuid>` and a short prompt.

- **Tools**: `--tools ""` removes every built-in tool (Bash, Read, Write,
  Edit, Glob, Grep, WebSearch, WebFetch, Agent, ...): they would act on the
  serve container or the internet. The only tools are `mcp__task__*` from
  `mcp_server.py`, run through `tools.Toolbox`, which applies `guard.py` to
  every call (commands, file paths, task MCP arguments) and hides grading
  paths in command output. Each result ends with the time left.
- **Network**: `CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC`, `DISABLE_AUTOUPDATER`,
  `DISABLE_TELEMETRY`, `DISABLE_ERROR_REPORTING`, `CLAUDE_CODE_DISABLE_FEATURE_FLAGS`;
  `CLAUDE_CODE_DISABLE_EXPERIMENTAL_BETAS` and `ENABLE_TOOL_SEARCH=false` (no
  tool search or other pre-release fields), `CLAUDE_CODE_DISABLE_ADVISOR_TOOL`,
  `CLAUDE_CODE_DISABLE_FAST_MODE`. Every model alias and background call is
  pinned to `MODEL_NAME`. The MCP server is reached past the egress proxy
  (`NO_PROXY=127.0.0.1,localhost`).
- **Timeouts**: `API_FORCE_IDLE_TIMEOUT=0` (docs/models.md),
  `CLAUDE_STREAM_IDLE_TIMEOUT_MS=900000`, MCP tool calls up to 900 s and never
  moved to the background.
- **Config**: `CLAUDE_CONFIG_DIR` in a per-task temporary directory under
  `$HOME` (the rootfs is read-only); no CLAUDE.md, auto memory or settings files.
- **Auth**: with `CLAUDE_CODE_OAUTH_TOKEN` in the environment the CLI gets that
  token and none of `ANTHROPIC_API_KEY`, `ANTHROPIC_BASE_URL`,
  `ANTHROPIC_AUTH_TOKEN` (they would take precedence); otherwise it gets the
  evaluator's `ANTHROPIC_BASE_URL` and `ANTHROPIC_API_KEY`. No other
  `ANTHROPIC_*`, `MODEL_*`, `OPENAI_*` or `CLAUDE_*` variable reaches it.

## Time, resumes and the final message

- Tool results tell the time left; from `WRAP_UP_SEC` (15 min) before the
  stop they say to finish. The CLI is stopped `STOP_SEC` (5 min) before the
  deadline; if it has not answered by then, it is resumed once with tools
  forbidden by the prompt to write the final message.
- The final message is the CLI's `result` text, or else a summary of the files
  written and the latest notes (also kept in `session.final_message`, so a
  cancel or a crash still sends `done` with it).
- A run that ends in an error is resumed up to 3 times.
- **Usage limit (subscription runs)**: a `rate_limit_event` with status
  `rejected` (or a result `You've hit your ... limit`) ends the run. The
  harness waits until `resetsAt` (epoch seconds, latest rejected window) plus
  60 s, logging every 10 min, then resumes the same session with a "continue"
  prompt. Without a reset time it retries every 15 min. If the reset comes
  later than the deadline minus the stop margin and 10 min of work, it ends
  with `done` and the summary. With an API key the CLI retries 429s itself.
- `MAX_TASK_SEC` (`submission.yaml`, 3600) caps active time; pauses do not
  count. The task deadline always applies to wall-clock time. Without the cap
  the CLI works until near the 6 h deadline: about three times the cost for
  no better score on the dev tasks measured.
- Usage: every model reply's tokens go to `serve.log` and to the evaluator
  (`usage`), completed from the run's `modelUsage` totals; tool calls are
  logged as `tool #n: <name> <args>`.

## Development on a Claude subscription

The kit passes only model settings to the serve container, so
`CLAUDE_CODE_OAUTH_TOKEN` (from `claude setup-token`, kept in `../local.env`)
cannot go through `kit check` or `eval/run.py <entry>`. Run the built image
yourself and point `eval/run.py --url` at it:

```bash
cd ~/ple-work/ple
uv run python -m kit build ../harness          # prints "serve image <tag>"
docker run -d --rm --name ple-cc --user 1000:1000 --read-only \
  --tmpfs /tmp:rw,exec,nosuid,size=1g,mode=1777 \
  --tmpfs /home/harness:rw,exec,nosuid,size=1g,uid=1000,gid=1000 \
  --cpus 2 --memory 4g --pids-limit 512 --cap-drop ALL --security-opt no-new-privileges \
  -e PORT=8765 -e HOME=/home/harness -e USER=harness \
  -e MODEL_NAME=claude-opus-5-5 -e EFFORT=medium -e MAX_TASK_SEC=3600 \
  --env-file <(grep '^CLAUDE_CODE_OAUTH_TOKEN=' ../local.env) \
  -p 127.0.0.1:8765:8765 <tag> /opt/harness/venv/bin/python /opt/harness/src/serve.py
uv run python eval/run.py --url ws://127.0.0.1:8765 --name ple-harness-cc \
  --model anthropic/claude-opus-5-5 --tasks <id> --env-file ../judge.env
docker logs -f ple-cc                          # serve.log: tool calls, usage, pauses
```

To check such a server without a dev task: `python dev/fake_evaluator.py ws://127.0.0.1:8765`
(one small task, run in a temporary directory on the host).

Keep `EFFORT` and `MAX_TASK_SEC` equal to `submission.yaml`. This container is not behind the
kit's egress proxy; the CLI settings above keep it to the model host. A
`--url` run records no harness digest: the submitted artifacts must come from
`eval/run.py <entry>` with `google-cloud/claude-opus-5-5`.

Checks without a model: `python -m unittest discover -s dev` (needs
`pillow` and `websockets`). A cheap real run on this machine:
`CLAUDE_CODE_OAUTH_TOKEN=... EFFORT=low python dev/smoke_local.py` after
`npm ci`.

## Attribution

Derived from the PLE kit's sample submissions (Apache-2.0, Copyright 2026
Google LLC): subprocess pattern from `pi-opus` and `hermes-opus`; MCP
discovery, tool clipping and bash timeout from `custom-openai`; image viewing
from `agy-gemini` and `pi-opus`; `taskbridge.py` unchanged.

## License

Apache-2.0, see `LICENSE`.
