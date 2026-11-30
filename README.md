<div align="center">

# ple-harness

**The official Claude Code CLI, sandboxed into the task container, for [Physical-Engineering's Last Exam](https://www.kaggle.com/competitions/physical-engineerings-last-exam).**

![model](https://img.shields.io/badge/model-claude--opus--5--5-6b4fbb)
![dev score](https://img.shields.io/badge/dev%20score-0.439%20%2F%2029%20tasks-2e7d32)
![cost](https://img.shields.io/badge/cost-1.90%20%24%20%2F%20task-1565c0)
![infra failures](https://img.shields.io/badge/infra%20failures-0%20%2F%2029-555)
![license](https://img.shields.io/badge/license-Apache--2.0-informational)

</div>

PLE asks an agent to do the work of a licensed engineer: size cables, check a
spillway, answer a utility's capacity question, mark up a drawing set. Each
task lives in a container with its own files, tools and date, and is graded
on the files the agent leaves behind.

This harness does not write its own agent loop. It runs the **unmodified
Claude Code CLI** headless, strips every built-in tool, and gives it a single
set of tools that act *inside the task container*, behind a fair-play guard.
What we tune is what an engineer would tune: how the agent reads the record,
how it decides, how it spends its time.

## Results at a glance

Full dev set, one run per task, `eval/run.py` with Claude Opus 5.5 at
`EFFORT=medium` (harness `v1.0`):

| | Score | Cost per task | Output tokens | Wall time |
|---|---|---|---|---|
| **This harness, 29 dev tasks** | **0.439** | **1.90 $** | 1.22 M total | 3.6 h total |
| Official template (Pi agent, `THINKING=max`) | 0.491 | not published | | |
| This harness, 6-task tuning subset | 0.584 | 2.41 $ | | |
| Official template, same subset | 0.435 | | | |

The honest headline: tuned on six tasks, the harness beats the template there
by 0.15, then **trails it by 0.05 on the full set**. The loss sits on long
memo and report tasks that the tuning subset does not contain; we are
measuring whether the cheaper `medium` effort, chosen on the subset, is the
cause. Costs are API-equivalent dollars (`total_cost_usd` reported by the CLI).

<details>
<summary><b>Per-task scores (29 dev tasks)</b></summary>

| Task | This harness | Template | Cost |
|---|---|---|---|
| data-center-site-model | 1.000 | 1.000 | 1.36 $ |
| solar-witness-test-package | 0.955 | 0.000¹ | 1.53 $ |
| landscape-sheet-revision | 0.935 | 0.857 | 1.14 $ |
| lv-cable-sizing | 0.786 | 0.907 | 2.37 $ |
| fill-compaction-acceptance | 0.676 | 0.676 | 1.25 $ |
| fire-test-validation-memo | 0.673 | 0.808 | 1.05 $ |
| engineers-estimate-check | 0.565 | 0.543 | 1.33 $ |
| backfeed-energization-reply | 0.541 | 1.000 | 0.65 $ |
| les-mesh-resolution | 0.537 | 0.537 | 1.13 $ |
| fire-solve-convergence | 0.535 | 0.636 | 1.32 $ |
| footing-settlement-verification | 0.532 | 0.532 | 2.28 $ |
| permission-to-operate-memo | 0.523 | 0.909 | 1.76 $ |
| heat-rejection-life-cycle-cost | 0.379 | 0.692 | 2.27 $ |
| frame-extension-method | 0.360 | 0.806 | 1.27 $ |
| emergency-spillway-check | 0.351 | 0.622 | 1.46 $ |
| foundation-strategy | 0.347 | 0.000 | 1.98 $ |
| shoring-design-verification | 0.328 | 0.516 | 2.61 $ |
| mv-conveyance-study | 0.309 | 0.353 | 3.33 $ |
| eor-review-corrections | 0.309 | 0.302 | 2.48 $ |
| cooling-water-flush-plan | 0.308 | 0.461 | 2.76 $ |
| seismic-diaphragm-shear | 0.294 | 0.316 | 2.29 $ |
| solar-supplemental-review | 0.273 | 0.208 | 0.91 $ |
| roof-deck-design | 0.271 | 0.286 | 2.24 $ |
| wind-diaphragm-shear | 0.263 | 0.316 | 2.28 $ |
| data-hall-device-takeoff | 0.243 | 0.383 | 3.52 $ |
| pre-application-capacity-response | 0.231 | 0.231 | 2.95 $ |
| division-26-specifications | 0.192 | 0.349 | 2.28 $ |
| data-hall-mep-routing | 0.000 | 0.000 | 1.09 $ |
| data-hall-mep-routing-offset | 0.000 | 0.000 | 2.07 $ |
| **Mean** | **0.439** | **0.491** | **1.90 $** |

¹ The template's 0 on solar-witness is a grader failure, not an agent failure.
Template scores come from the `manifest.json` of the official template artifacts.

</details>

## Architecture

```mermaid
flowchart LR
  subgraph serve["serve container (this repo)"]
    S["serve.py<br/>time budget · resumes · final message"]
    C["Claude Code CLI<br/>(official, pinned)<br/>built-in tools: none"]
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
  C <-- "model API (via gateway)" --> L(["Claude Opus 5.5"])
```

- **No built-in tools.** `--tools ""` removes Bash, Read, Write, Edit, Grep,
  WebFetch, Agent and the rest: they would act on the serve container or the
  internet. The only tools are `mcp__task__*`, served by `mcp_server.py` and
  executed in the task container.
- **Fair play by construction.** `guard.py` refuses any command, path or task
  MCP argument that touches grading material (`tests/`, verifiers, golden
  snapshots, helpers) and hides those paths from listings and command output.
  The harness never reads `artifacts/`, never detects which task it is on and
  hard-codes no answer.
- **Pinned and quiet.** CLI version pinned in `package-lock.json`; telemetry,
  auto-update, feature flags, experimental betas, tool search and background
  model aliases are all off, so every request goes to the one configured model.

## What the agent is told

The CLI keeps its own system prompt; `serve.py` appends a short engineering
brief (`NOTE` in `serve.py`). Two rules in it come from measured ablations:

- **Read the whole record.** Inventory every source, including comments,
  replies, revision history and attachments, and mark each one as read in
  full; a `grep` hit or a `head` is not a read. Reconcile conflicting values and
  report the discrepancy.
- **Answer as the record stands on the task's date.** If a precondition is not
  met, the answer is "no / not yet / hold", followed by what must happen first,
  never "yes, if ...". State the rule and source behind every derived value.

The rest is craft an engineer would recognise: write a complete first draft
early and improve it, compute in Python rather than by hand, follow format
rules to the letter, decide and state assumptions since nobody answers
questions, reopen every deliverable before finishing.

## What we tried

Every idea was tested on the same 6-task subset with the same judge. Run-to-run
variance of the agent is about **±0.09 on the subset mean**, so each change was
judged on the rubric items it targeted, not only on the mean.

| Change | Subset score | Verdict |
|---|---|---|
| Baseline: Claude Code CLI, `EFFORT=max` | 0.474 | starting point |
| + answer as the record stands on the task date | 0.490 | **kept**: the targeted items pass |
| + independent verification pass that re-applies the rules | 0.453 | dropped: real effects, no score |
| + source inventory and full reading (comments, history) | 0.577 | **kept**: +9 items on one task, -21 % cost |
| + requirement register extracted up front | 0.598 | dropped: gain is noise, targeted recall fell |
| Same harness, run again | 0.487 | variance measurement |

**Compute sweep** (same harness, one run per level unless noted):

| `EFFORT` | Subset score | Cost per task |
|---|---|---|
| low | 0.500 | 1.25 $ |
| **medium** (2 runs) | **0.563** | **2.26 $** |
| high | 0.549 | 2.54 $ |
| max (2 runs) | 0.532 | 4.03 $ |

The score plateaus from `medium`; `low` stops reading comment threads and loses
exactly the items hidden there. An active-time cap of one hour
(`MAX_TASK_SEC=3600`) matters as much: without it the CLI spreads over the
full 6 h deadline at about three times the cost for no better score.

## Time, resumes and the final message

- Every tool result ends with the time left. From 15 min before the stop it
  tells the agent to finish; the CLI is stopped 5 min before the deadline and,
  if it has not answered, resumed once without tools to write its final message.
- The final message is the CLI's own answer, or else a summary of the files
  written, so a cancel or a crash still ends with `done` and a message.
- A run that ends in an error is resumed up to 3 times (same session).
- On a subscription, a usage limit pauses the task until the reset and then
  resumes the same session; pauses do not count against `MAX_TASK_SEC`.
- Every model reply's tokens go to `serve.log` and to the evaluator; tool calls
  are logged by name.

## Repository

| File | Purpose |
|---|---|
| `submission.yaml` | Entry: model, install, serve command, `EFFORT` and `MAX_TASK_SEC` |
| `serve.py` | Per task: engineering brief, time budget, CLI runs and resumes |
| `claude_cli.py` | CLI command line and environment, stream-json reader (final message, usage, usage limits) |
| `mcp_server.py` | Local MCP server (streamable HTTP on 127.0.0.1) exposing the task tools to the CLI |
| `tools.py` | `bash`, `read_file` (images shown to the model), `write_file`, `edit_file` |
| `task_mcp.py` | The task's own MCP tools, direct or through `mcp_find` / `mcp_call` |
| `guard.py` | Fair play: refuses grading paths, hides them in listings and output |
| `taskbridge.py` | The kit's protocol library, unchanged |
| `artifacts/` | Dev-set outputs, exported by the kit's `eval/run.py` from this harness |
| `dev/` | Offline tests, fake CLI and fake evaluator, cheap local smoke run |

<details>
<summary><b>How the CLI is invoked</b></summary>

```
claude -p --output-format stream-json --verbose --model $MODEL_NAME --effort $EFFORT
  --autocompact 250k --tools "" --mcp-config <local server> --strict-mcp-config
  --allowedTools mcp__task --permission-mode dontAsk --setting-sources ""
  --disable-slash-commands --append-system-prompt <brief> --session-id <uuid>
```

The task arrives on stdin; later runs use `--resume <uuid>` and a short prompt.

- **Network**: `CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC`, `DISABLE_AUTOUPDATER`,
  `DISABLE_TELEMETRY`, `DISABLE_ERROR_REPORTING`, `CLAUDE_CODE_DISABLE_FEATURE_FLAGS`,
  `CLAUDE_CODE_DISABLE_EXPERIMENTAL_BETAS`, `ENABLE_TOOL_SEARCH=false`,
  `CLAUDE_CODE_DISABLE_ADVISOR_TOOL`, `CLAUDE_CODE_DISABLE_FAST_MODE`. Every
  model alias is pinned to `MODEL_NAME`; the MCP server is reached past the
  egress proxy (`NO_PROXY=127.0.0.1,localhost`).
- **Timeouts**: `API_FORCE_IDLE_TIMEOUT=0`, `CLAUDE_STREAM_IDLE_TIMEOUT_MS=900000`,
  MCP tool calls up to 900 s and never moved to the background.
- **Config**: `CLAUDE_CONFIG_DIR` in a per-task temporary directory (the rootfs
  is read-only); no CLAUDE.md, memory or settings files.
- **Auth**: the evaluator's `ANTHROPIC_BASE_URL` and `ANTHROPIC_API_KEY`, or
  `CLAUDE_CODE_OAUTH_TOKEN` for subscription dev runs (then none of the
  `ANTHROPIC_*` variables). No other `ANTHROPIC_*`, `MODEL_*`, `OPENAI_*` or
  `CLAUDE_*` variable reaches the CLI.

</details>

## Reproduce

With the [PLE kit](https://www.kaggle.com/competitions/physical-engineerings-last-exam)
checked out next to this repo:

```bash
cd ple
uv run python -m kit check ../ple-harness --env-file proxy.env   # build, smoke, MCP: "ready to submit"
uv run python -m kit artifacts ../ple-harness                    # 29 of 29 dev tasks usable
uv run python eval/run.py --artifacts ../ple-harness             # regrade the committed artifacts
uv run python eval/run.py ../ple-harness --tasks <id>            # rerun a dev task live
```

`proxy.env` holds `MODEL_PROXY_URL` and `MODEL_PROXY_KEY` for a model gateway
(a local LiteLLM proxy in front of the Anthropic API stands in for the
evaluation gateway); judge settings go in the same `--env-file`.

**Local setup used for the committed artifacts:** Claude Opus 5.5 through the
Anthropic API inside the Claude Code CLI, `EFFORT=medium`, `MAX_TASK_SEC=3600`;
judge `claude-opus-5-5` through the Anthropic API. `model_api` was then set to
`google-cloud/claude-opus-5-5` as the rules require. Ablations and sweeps ran
the same image on a Claude subscription (`CLAUDE_CODE_OAUTH_TOKEN`) through
`eval/run.py --url`.

Offline checks, no model needed: `python -m unittest discover -s dev`.

## Limits

- One run per task: on rubric-graded tasks the score moves by up to 0.1
  between runs and by up to 0.09 between two regrades of the same files.
- Tuned on 6 of 29 dev tasks; the full-set gap to the template shows the
  tuning did not transfer to long memo and report tasks.
- Two routing tasks (`data-hall-mep-routing*`) score 0: the model's 3D
  routing still clashes with the hard no-clash constraint.

## Attribution and license

Derived from the PLE kit's sample submissions (Apache-2.0, Copyright 2026
Google LLC): subprocess pattern from `pi-opus` and `hermes-opus`; MCP
discovery, tool clipping and bash timeout from `custom-openai`; image viewing
from `agy-gemini` and `pi-opus`; `taskbridge.py` unchanged. Licensed under
Apache-2.0, see `LICENSE`.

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
