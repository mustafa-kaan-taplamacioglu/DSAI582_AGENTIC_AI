# Medivade

A multi-agent planner that turns a patient's request into a payment plan for treatment
in instalments. The plan keeps the consumer-credit rules, and health data never reaches the
credit decision. Medivade is the final project of DSAI 582 Agentic AI (Boğaziçi University).
All cases are synthetic. It is a course project, not financial advice.

- **The system:** an Orchestrator plans each case as a task graph. Four LLM agents and two code
  agents carry it out through typed tools. A CP-SAT solver makes every plan, and a feedback loop
  revises it after rule violations and the patient's counters.
- **The evaluation:**
  - **Tasks and rows:** 200 synthetic test tasks, pre-registered in `prereg.md` and frozen at
    the git tag `eval-v2`, run against seven other rows: a single ReAct agent, three
    ablations, a model without tools, and a rule-based reader with and without the hidden
    truth.
  - **Results:** `runs/results/test-v2/report.md`.
  - **What each rubric line maps to:** `docs/rubric.md`.
- **The model study:** the same evaluation on seven models, with a loop that edits the agents'
  instructions (self-improvement) off and on. It is pre-registered in `prereg-models.md` and
  frozen at the git tag `eval-models`. Results: `runs/results/models/summary.md`, with each
  model's reports in `runs/results/models/<engine>/`.
- **The paper:** IEEE format, in `paper/`.

## Submission

The video and the paper are in the release
[`submission`](https://github.com/mustafa-kaan-taplamacioglu/DSAI582_AGENTIC_AI/releases/tag/submission)
of this repository:

- **Video (4:59):** [`Project_Presentation_Demo_Video_Medivade.mp4`](https://github.com/mustafa-kaan-taplamacioglu/DSAI582_AGENTIC_AI/releases/download/submission/Project_Presentation_Demo_Video_Medivade.mp4):
  the problem, the architecture, a live case in the app, a replayed negotiation, the evaluation,
  the model study and the human review queue.
- **Paper (IEEE, 15 pages):** [`Project_Paper_IEEE_Medivade.pdf`](https://github.com/mustafa-kaan-taplamacioglu/DSAI582_AGENTIC_AI/releases/download/submission/Project_Paper_IEEE_Medivade.pdf),
  built from `paper/main.tex` (see Commands below).
- **Code:** this repository at the tag `submission`.

## Quick start

[![gate](https://github.com/mustafa-kaan-taplamacioglu/DSAI582_AGENTIC_AI/actions/workflows/gate.yml/badge.svg)](https://github.com/mustafa-kaan-taplamacioglu/DSAI582_AGENTIC_AI/actions/workflows/gate.yml)

The code runs on macOS, Linux and Windows (x64). On every push, GitHub Actions runs the
four-command gate below on all three, from a fresh checkout with no key and no traces
(`.github/workflows/gate.yml`).

1. **Install [uv](https://docs.astral.sh/uv/getting-started/installation/).** It installs
   Python 3.12 itself.
   - macOS or Linux: `curl -LsSf https://astral.sh/uv/install.sh | sh`
   - Windows (PowerShell): `powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"`
2. **Get the submitted code and install its locked dependencies** (the same commands on every
   OS):

   ```
   git clone --branch submission https://github.com/mustafa-kaan-taplamacioglu/DSAI582_AGENTIC_AI.git
   cd DSAI582_AGENTIC_AI
   uv sync --locked
   ```

3. **Open the app:** `uv run medivade app`, then http://localhost:8501. It needs no key. Its page
   **Start here** checks what this computer has (each provider's key, Ollama, traces), says how
   to add what is missing, and walks through a first case.
   - Overview, Start here and Results work at once.
   - Replay and Review queue need traces (below).
   - New case and Sample cases need a model's key, or Ollama for the local model.
4. **Run the tests, types and lint:** `uv run pytest -q`, `uv run mypy --strict src tests`,
   `uv run ruff check .`, `uv run ruff format --check .`.
5. **Rebuild the paper's tables and numbers** from the committed results with
   `uv run medivade paper`. Then build the PDF in `paper/` with `tectonic -X compile main.tex`.
   Tectonic: `brew install tectonic` on macOS; for Windows and Linux, see
   [its installation page](https://tectonic-typesetting.github.io/book/latest/installation/).

**Live runs (optional).** Copy `.env.example` to `.env`, write your key after its `=`, then
start the app with the key file. Git ignores `.env`; never commit it. A live run spends from
`budget.live.toml`, about half a cent.

| | macOS or Linux | Windows (PowerShell) |
|---|---|---|
| The key file | `cp .env.example .env` | `Copy-Item .env.example .env` |
| The app with the key | `uv run --env-file .env medivade app` | `uv run --env-file .env medivade app` |
| The local model | `ollama pull qwen3.5:4b`, then `OLLAMA_CONTEXT_LENGTH=16384 ollama serve` | `ollama pull qwen3.5:4b`, then `$env:OLLAMA_CONTEXT_LENGTH = "16384"; ollama serve` |

`ANTHROPIC_API_KEY` is for Haiku 5.5, the default model. `OPENAI_API_KEY` is for GPT-6 Luna, and
`OPENROUTER_API_KEY` is for the four OpenRouter models. The local model needs
[Ollama](https://ollama.com).

**Traces (optional, for Replay and Review queue).** Download
[`medivade-traces-v2-2026-10-19.tar.gz`](https://github.com/mustafa-kaan-taplamacioglu/DSAI582_AGENTIC_AI/releases/download/traces-v2-2026-10-19/medivade-traces-v2-2026-10-19.tar.gz)
(22 MB, release `traces-v2-2026-10-19`) into the repo folder. Unpack it there with
`tar xzf medivade-traces-v2-2026-10-19.tar.gz`; `tar` comes with macOS, Linux and Windows 10 or
later.

**Platform notes.**
- **Windows-on-ARM:** not supported. OR-Tools 9.15 ships no wheel for it, so Windows runs on x64
  only.
- **The model study's run commands** and its queue launcher run on macOS or Linux. Their account
  locks use `fcntl` and the launcher uses POSIX process groups, which Windows lacks. Everything
  else runs on Windows.
- **Line endings:** `.gitattributes` checks every text file out with LF line endings, so the
  hash checks hold under Git for Windows too.
- **The solver's choice of plan:** the task files and the oracle's plans were made on macOS on
  Apple silicon. On CI on 2026-12-20, CP-SAT on Linux x86-64 and Windows x64 picked another plan
  of the same cost for 50 and 51 of the 362 tasks. Every label, cost and phase start matched.
  - `tests/test_oracle_platform.py` checks this on every platform.
  - The five tests of the exact plan run on macOS on Apple silicon only
    (`tests/support/platform.py`).
  - Results are rebuilt from the committed task files and traces, so they do not depend on it.

## Commands

| What | Command |
|---|---|
| Tests, types, lint | `uv run pytest -q` · `uv run mypy --strict src tests` · `uv run ruff check .` · `uv run ruff format --check .` |
| The app | `uv run medivade app` → http://localhost:8501 (add `--env-file .env` for live runs) |
| Generate the tasks | `uv run medivade tasks generate` |
| Run a row on dev | `uv run --env-file .env medivade run --row P --split dev --budget budget.approved.toml --out runs/<name>` |
| Score a run | `uv run medivade score runs/<name>` |
| Rebuild the results | `uv run medivade report --prefix test --out runs/results/test-v2` (needs the traces, below) |
| Rebuild the paper's tables and figures | `uv run medivade paper` |
| Build the paper | in `paper/`: `tectonic -X compile main.tex` |
| Build the proposal | in `paper/`: `tectonic -X compile proposal.tex` |

**The model study's commands.** Each command that starts a run refuses unless the code equals
the tag `eval-models` (apart from the fixes `prereg-models.md` lists), and one model per
provider account runs at a time. The paper's code was merged after the runs, so a rerun starts
from the tag with the fix `93d93d7`, not from `main`; `study report` and `study compare` run
from any commit.

| What | Command |
|---|---|
| Check a model before its runs | `uv run --env-file .env medivade study spike --engine <engine>` |
| Run one stage of a condition | `uv run --env-file .env medivade study run --engine <engine> --condition off\|on --stage dev\|run0\|repeats\|blind` |
| Run or resume a self-improvement loop | `uv run --env-file .env medivade study improve --engine <engine> --system p\|s` |
| A model's report | `uv run medivade study report --engine <engine> --condition off\|on` (add `--prefix dev` for dev) |
| Both test families, all models | `uv run medivade study compare` (`--cut-off` at the cut-off) |
| Run one provider account's models in the registered order | `uv run --env-file .env python tools/study_queue.py start local\|anthropic\|openai\|openrouter` |
| Stop a queue so that its runs are recorded (macOS or Linux) | `kill -INT -$(cat runs/models/queues/<queue>.pgid)` |

The engines are `haiku-5-5`, `gpt-6-luna`, `deepseek-v4-1-flash-1017`, `mimo-v2-6-flash`,
`qwen3-8-flash`, `glm-5-3-flash` and `qwen3-5-4b-local` (`engines.toml`).

**Traces.** The run traces are not in git, because they are too large. The traces of every
test, health-blind and English dev run of the evaluation are the release asset
`traces-v2-2026-10-19` of this repository; live runs made in the app since then stay on the
machine that ran them. Extract the asset at the repo root with
`tar xzf medivade-traces-v2-2026-10-19.tar.gz`. The model study's traces (about 3.3 GB) are
kept on the machine that ran them; its loop logs, the instruction files of every candidate the logs
record, the reports and the comparison are committed. An earlier, non-English version of the project
and its withdrawn evaluation are kept in a separate private repository, `Medivade-v1-archive`.

**Spending.** Every paid call goes through a budget file: `budget.approved.toml` for dev runs,
`budget.test-v2.toml` for the eval-v2 test runs (`budget.test.toml` was the withdrawn
v1's), `budget.live.toml` for the app, and `budget.models-<engine>.toml` for each model of the
study. Each budget has a ledger
under `runs/spend/`, and its guard refuses a call past the cap.

## The app

Run `uv run medivade app` in the repo root, or `uv run --env-file .env medivade app` for live
runs: `uv` finds the project there, and `--env-file .env` is read from the current folder. `uv`
stops if that file does not exist. The app itself then runs in the repo root, so
it finds `data/` and `runs/`. It listens on localhost only and sends no usage statistics. It has
seven pages:

- **Overview:** what Medivade is, its architecture and the headline results.
- **Start here:** a guide for a first visit. It shows what this computer has (each provider's
  key, set or not; Ollama; the runs with traces) and how to add what is missing. Then it covers
  what each page does and needs, a first case in five steps, what happens inside a case, and the
  words the other pages use.
- **New case:** write a request and the applicant's form, then talk to P as the patient. P asks
  what it needs and offers plans; you accept, counter or reject. The run is not scored, since
  there is no hidden truth.
- **Sample cases:** run P on a dev or pilot task, with the simulated patient (scored) or
  yourself.
- **Results:** the evaluation, read from `runs/results/test-v2/report.json`, with a key of its
  table's rows and columns.
- **Replay:** any run, step by step: the task graph, every model reply and tool call, the
  feedback loop and the decision.
- **Review queue:** approve or override each case a run escalated, with a note.

Both live pages let you pick the model, one of the model study's seven (Haiku 5.5 by default;
each needs its provider's key in `.env`, the local one Ollama), and the task graph: P's,
planned per case by the Orchestrator, or the fixed pipeline of P-plan, which the local model
gets through more often. For the local model the app also repairs two slips in its tool calls
(`None` written as a word, a name in a second pair of quotes), its commonest invalid arguments
in the model study; a local run takes several minutes.

A live run costs about half a cent from `budget.live.toml`. The New case and Sample cases
pages show how much of the budget is spent.

## The video (4:59)

`tools/video/script.md` holds the video's nine scenes, their seconds and the narration.
`tools/video/build.py` renders them into `~/Desktop/Medivade-video-4m59s.mp4`, with burned-in
captions. It records the app headlessly, with one live run of P (about half a cent), and renders
the paper's figure and tables. `tools/video/README.md` gives the commands.

## Layout

| Folder | What it holds |
|---|---|
| `src/medivade/` | The system: `agents/` (P), `baselines/` (S, NoTools, R), `tools/`, `solver/`, `evaluation/`, `ui/` (the app) |
| `data/` | The catalog, the financing rules with their sources (`rules/FACTCHECK.md`), the tasks |
| `runs/` | Scores of every run, the results, the spend ledgers, the model study's loops (`runs/models/`); the traces are gitignored |
| `paper/` | The IEEE paper; `paper/generated/` is written by `medivade paper` |
| `intent/`, `spec/`, `plan/` | What was intended, specified and planned, with Kaan's approvals |
| `prereg.md` | The pre-registration of the test evaluation |
| `prereg-models.md` | The pre-registration of the model study, with every deviation |
| `tools/` | The model study's queue launcher (`study_queue.py`) and its watcher |
| `docs/rubric.md` | Each rubric line and course topic mapped to code, tests and the paper |
| `.github/workflows/` | The CI: the gate on Linux, Windows and macOS for every push |
