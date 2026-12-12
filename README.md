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

## Setup

- **Python:** 3.12 and [uv](https://docs.astral.sh/uv/). Run `uv sync` to install the
  dependencies from `uv.lock`.
- **Live runs only:** a `.env` file at the repo root with `ANTHROPIC_API_KEY=…` (see
  `.env.example`). Never commit it. The model study also reads `OPENAI_API_KEY` and
  `OPENROUTER_API_KEY`, and its local model needs [Ollama](https://ollama.com) with
  `qwen3.5:4b` pulled, served with `OLLAMA_CONTEXT_LENGTH=16384`.
- **Building the paper only:** [tectonic](https://tectonic-typesetting.github.io/), e.g.
  `brew install tectonic`.

## Commands

| What | Command |
|---|---|
| Tests, types, lint | `uv run pytest -q` · `uv run mypy --strict src tests` · `uv run ruff check .` · `uv run ruff format --check .` |
| The app | `uv run --env-file .env medivade app` → http://localhost:8501 |
| Generate the tasks | `uv run medivade tasks generate` |
| Run a row on dev | `uv run --env-file .env medivade run --row P --split dev --budget budget.approved.toml --out runs/<name>` |
| Score a run | `uv run medivade score runs/<name>` |
| Rebuild the results | `uv run medivade report --prefix test --out runs/results/test-v2` (needs the traces, below) |
| Rebuild the paper's tables and figures | `uv run medivade paper` |
| Build the paper | `cd paper && tectonic -X compile main.tex` |
| Build the proposal | `cd paper && tectonic -X compile proposal.tex` |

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
| Stop a queue so that its runs are recorded | `kill -INT -$(cat runs/models/queues/<queue>.pgid)` |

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

Run `uv run --env-file .env medivade app` in the repo root: `uv` finds the project there, and
`--env-file .env` is read from the current folder. The app itself then runs in the repo root, so
it finds `data/` and `runs/`. It listens on localhost only and sends no usage statistics. It has
six pages:

- **Overview:** what Medivade is, its architecture and the headline results.
- **New case:** write a request and the applicant's form, then talk to P as the patient. P asks
  what it needs and offers plans; you accept, counter or reject. The run is not scored, since
  there is no hidden truth.
- **Sample cases:** run P on a dev or pilot task, with the simulated patient (scored) or
  yourself.
- **Results:** the evaluation, read from `runs/results/test-v2/report.json`.
- **Replay:** any run, step by step: the task graph, every model reply and tool call, the
  feedback loop and the decision.
- **Review queue:** approve or override each case a run escalated, with a note.

A live run costs about half a cent from `budget.live.toml`. The New case and Sample cases
pages show how much of the budget is spent.

## A video in five minutes

What to show, and what to say. The app's Results page shows the main evaluation; the model
study is shown from the paper's tables (`paper/main.pdf`, Section VI, "Seven models").

1. **The problem and the system** (0:00–0:40). Show the Overview page and the architecture
   diagram. *"A clinic must turn a patient's request into an instalment plan that meets the
   patient's wishes and the credit rules, and health data must never reach the credit decision.
   Medivade's Orchestrator plans each case; LLM agents read the request and talk to the
   patient; a CP-SAT solver makes every plan; a feedback loop revises it."*
2. **A new case, live** (0:40–2:00). On New case:
   - press **Fill in an example**, a rehabilitation request whose budgets conflict, then
     **Send to P**;
   - when P asks which budget matters less, answer, e.g. *"What matters most to me is that the
     down payment stays under 8,500 TL."*;
   - show the counter-offer, the explanation and the instalment table, then turn on **Show how
     P worked on it** for the task graph and the loop.

   *"Every amount comes from a tool; the explanation's numbers are checked against them."*
3. **The feedback loop on a test case** (2:00–2:40). On Replay, run `test-p-r0`, case
   `test-005-r0`, and open the Feedback loop tab. *"The patient hides two budgets and names each
   only in a counter; P revises twice and the third plan is accepted, at the oracle's cost."*
4. **The evaluation** (2:40–3:30). On Results: success with intervals and the table of P
   against each row. *"On 200 pre-registered test tasks, P and the single ReAct agent do not
   differ significantly; removing the feedback loop or the solver costs P significantly; a fixed
   pipeline does not."*
5. **Seven models, and self-improvement** (3:30–4:30). Show the paper's model table and loop
   table. *"On six more models, untuned, P was significantly better than the single agent on none,
   and the single agent was significantly better on two. An Improver on the same model edited the agents' instructions
   and kept an edit only if it helped on held-out tasks; three models kept edits, but none
   raised test success significantly. A keep needs four more held-out successes, so loops that
   start at 47 of 50 cannot keep anything."*
6. **A person in the loop** (4:30–5:00). On Review queue, open a red-flag case from `test-p-r0`
   and approve it, or override it with a note. *"Escalated cases wait for a person; the decision
   is recorded beside the run."*

**Before recording:**
- Start the app once and run one sample case, so the caches are warm and the key works.
- Open `paper/main.pdf` at the model study's tables.
- Keep a second terminal open in case the first one is closed.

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
