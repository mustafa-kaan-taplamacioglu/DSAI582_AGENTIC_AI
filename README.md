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
- **The paper:** IEEE format, in `paper/`.

## Setup

- **Python:** 3.12 and [uv](https://docs.astral.sh/uv/). Run `uv sync` to install the
  dependencies from `uv.lock`.
- **Live runs only:** a `.env` file at the repo root with `ANTHROPIC_API_KEY=…` (see
  `.env.example`). Never commit it.
- **Building the paper only:** [tectonic](https://tectonic-typesetting.github.io/), e.g.
  `brew install tectonic`.

## Commands

| What | Command |
|---|---|
| Tests, types, lint | `uv run pytest -q` · `uv run mypy --strict src tests` · `uv run ruff check .` |
| The app | `uv run --env-file .env medivade app` → http://localhost:8501 |
| Generate the tasks | `uv run medivade tasks generate` |
| Run a row on dev | `uv run --env-file .env medivade run --row P --split dev --budget budget.approved.toml --out runs/<name>` |
| Score a run | `uv run medivade score runs/<name>` |
| Rebuild the results | `uv run medivade report --prefix test --out runs/results/test-v2` (needs the traces, below) |
| Rebuild the paper's tables and figures | `uv run medivade paper` |
| Build the paper | `cd paper && tectonic -X compile main.tex` |
| Build the two-page proposal | `cd paper && tectonic -X compile proposal.tex` |

**Traces.** The run traces are not in git, because they are too large. The traces of every
test, health-blind and English dev run of the evaluation are the release asset
`traces-v2-2026-10-19` of this repository; live runs made in the app since then stay on the
machine that ran them. Extract the asset at the repo root with
`tar xzf medivade-traces-v2-2026-10-19.tar.gz`. An earlier, non-English version of the project
and its withdrawn evaluation are kept in a separate private repository, `Medivade-v1-archive`.

**Spending.** Every paid call goes through a budget file: `budget.approved.toml` for dev runs,
`budget.test-v2.toml` for the eval-v2 test runs (`budget.test.toml` was the withdrawn
v1's), `budget.live.toml` for the app. Each budget has a ledger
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

## A demo in seven minutes (Week 14)

1. **Overview** (1 min): the problem, the architecture diagram, and the result in one line: P
   and S do not differ detectably in success, and removing the loop or the solver costs P a great deal.
2. **New case** (2 min):
   - press **Fill in an example**, a rehabilitation request whose budgets conflict, then
     **Send to P**;
   - when P asks which budget matters less, answer, e.g. *"What matters most to me is that the
     down payment stays under 8,500 TL."*;
   - when P offers a plan, accept or counter;
   - show the counter-offer, the explanation and the instalment table;
   - turn on **Show how P worked on it** for the task graph and the loop.
3. **Replay** (1.5 min): run `test-p-r0`, case `test-005-r0`. It is the paper's case study,
   with two counters and two revisions before acceptance. Show the Feedback loop tab.
4. **Results** (1.5 min): success with intervals; the table of P against each row; the loop
   figures; failures by stage, where P fails mostly in runs that end without a plan or at the
   pathway, and S at the action label.
5. **Review queue** (1 min): a red-flag case from `test-p-r0`. Approve it, or override it with
   a note.

**Before the demo:**
- Start the app once and run one sample case, so the caches are warm and the key works.
- Keep a second terminal open in case the first one is closed.

## Layout

| Folder | What it holds |
|---|---|
| `src/medivade/` | The system: `agents/` (P), `baselines/` (S, NoTools, R), `tools/`, `solver/`, `evaluation/`, `ui/` (the app) |
| `data/` | The catalog, the financing rules with their sources (`rules/FACTCHECK.md`), the tasks |
| `runs/` | Scores of every run, the results, the spend ledgers; the traces are gitignored |
| `paper/` | The IEEE paper; `paper/generated/` is written by `medivade paper` |
| `intent/`, `spec/`, `plan/` | What was intended, specified and planned, with Kaan's approvals |
| `prereg.md` | The pre-registration of the test evaluation |
| `docs/rubric.md` | Each rubric line and course topic mapped to code, tests and the paper |
