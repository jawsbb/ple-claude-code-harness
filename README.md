# ple-harness

An agent harness for
[Physical-Engineering's Last Exam](https://www.kaggle.com/competitions/physical-engineerings-last-exam) (PLE).
In each PLE task, an agent does the work of a licensed engineer: it checks a
design, sizes equipment or answers a permit question. It works in a container
holding the task's files, tools and date, and it is graded on the files it
leaves behind.

This harness runs the official Claude Code CLI headless on each task. All of
the CLI's built-in tools are removed. Its only tools act inside the task
container, behind a fair-play guard.

**Dev set: 0.439 mean score on the 29 public tasks, at 1.90 $ per task** (Claude Opus 5.5, one run per task).

## Architecture

```mermaid
flowchart LR
  subgraph serve["serve container (this repo)"]
    S["serve.py<br/>time budget · resumes · final message"]
    C["Claude Code CLI<br/>built-in tools: none"]
    M["local MCP server<br/>127.0.0.1"]
    G{{"guard.py<br/>fair play"}}
    S -- "spawns / resumes" --> C
    C -- "mcp__task__*" --> M
    M --> G
  end
  subgraph task["task container"]
    B["bash · read_file · write_file · edit_file"]
    T["the task's own MCP tools<br/>(wiki, mail, drawings, ...)"]
  end
  E(["evaluator"]) <-- "taskbridge protocol" --> S
  G --> B
  G --> T
  C <-- "model API" --> L(["Claude Opus 5.5"])
```

- **No built-in tools.** `--tools ""` removes the CLI's own tools (Bash, Read,
  Write, Edit, WebFetch, ...), because they would act on the serve container
  or reach the internet. The agent's only tools are `mcp__task__*`, served by
  `mcp_server.py` and run in the task container.
- **Fair play.** `guard.py` refuses any command, path or task-tool argument
  that touches grading material (`tests/`, verifiers, golden snapshots,
  helpers). It also hides those paths in listings and command output. The
  harness has no task-specific code and no stored answers.
- **Pinned and quiet.** The CLI version is pinned in `package-lock.json`.
  Telemetry, auto-update, feature flags and experimental features are off, and
  every request goes to the configured model.
- **Time.** Every tool result tells the agent how much time is left. Near the
  end the agent is told to finish. If it has not answered by then, it is
  resumed once without tools to write its final message. A run that fails is
  resumed in the same session. `EFFORT` (reasoning effort) and `MAX_TASK_SEC`
  (active time per task) are set in `submission.yaml`.

## Setup used for `artifacts/`

- **Model:** Claude Opus 5.5, called through the Anthropic API.
- **Settings:** `EFFORT=medium`, `MAX_TASK_SEC=3600`.
- **Judge:** `claude-opus-5-5`, called through the Anthropic API.
- **Generation:** the kit's `eval/run.py` produced the artifacts. `model_api`
  was then set to `google-cloud/claude-opus-5-5`.

To verify the entry with the PLE kit:

```bash
uv run python -m kit check <this repo> --env-file <MODEL_PROXY_URL / MODEL_PROXY_KEY>
uv run python -m kit artifacts <this repo>
uv run python eval/run.py --artifacts <this repo>     # regrade the committed artifacts
```

## Files

| File | Purpose |
|---|---|
| `submission.yaml` | Build, serve command and settings |
| `serve.py` | Task loop: prompt, time budget, runs and resumes, final message |
| `claude_cli.py` | CLI command line, environment and output reader |
| `mcp_server.py` | Local MCP server that gives the task tools to the CLI |
| `tools.py`, `task_mcp.py` | Container tools and the task's own MCP tools |
| `guard.py` | Fair-play guard |
| `taskbridge.py` | The kit's protocol library, unchanged |
| `artifacts/` | Dev-set outputs, exported by `eval/run.py` |
| `dev/` | Offline tests (`python -m unittest discover -s dev`) |

## License and attribution

Apache-2.0, see `LICENSE`.

Derived from the PLE kit's sample submissions (Apache-2.0, Copyright 2026
Google LLC). `taskbridge.py` is unchanged.

```bibtex
@misc{han2026ple,
  title         = {{PLE}: Physical-Engineering's Last Exam},
  author        = {Rujun Han and Yufan Zhuang and Arijit Ray and Han Yu and
                   Zhongying CuiZhu and George Lee and Yifei Ming and Binz Roy and
                   Varun Sakalkar and Vishy Tirumalashetty and Burak Gokturk and
                   Tomas Pfister and Chen-Yu Lee},
  year          = {2026},
  eprint        = {2610.30537},
  archivePrefix = {arXiv},
  primaryClass  = {cs.AI},
  url           = {https://arxiv.org/abs/2610.30537}
}
```
