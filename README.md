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
  model's reports in `runs/results/models/<engine>/` (Haiku 5.5's off condition is the main
  evaluation, in `runs/results/test-v2/`).
- **The paper:** IEEE format, in `paper/`.

## Submission

The video and the paper are in the release
[`submission`](https://github.com/mustafa-kaan-taplamacioglu/DSAI582_AGENTIC_AI/releases/tag/submission)
of this repository:

- **Video (4:59):** [`Project_Presentation_Demo_Video_Medivade.mp4`](https://github.com/mustafa-kaan-taplamacioglu/DSAI582_AGENTIC_AI/releases/download/submission/Project_Presentation_Demo_Video_Medivade.mp4):
  the problem, the architecture, a live case in the app, a replayed negotiation, the evaluation,
  the model study and the human review queue.
- **Paper (IEEE, 19 pages):** [`Project_Paper_IEEE_Medivade.pdf`](https://github.com/mustafa-kaan-taplamacioglu/DSAI582_AGENTIC_AI/releases/download/submission/Project_Paper_IEEE_Medivade.pdf),
  built from `paper/main.tex` (see Commands below).
- **Code:** this repository at the tag `submission`.

## At a glance

**The problem.** A clinic in Turkey that lets patients pay for treatment in instalments has to
turn a short request ("an implant, at most 2,000 TL a month") into a payment plan. The plan must
fit the budget and the preferences the patient states, and the ones they keep back until an offer
breaks them. It may use the clinic's four financing products: its own instalments, a loan from a
partner lender linked to the treatment, card instalments, and an interest-free plan the clinic
subsidises. It must keep the consumer-credit rules. Health data must never reach the credit
decision (KVKK, Law 6698).

**The idea.** Language models do the language work: reading the request, asking for what is
missing, explaining the plan. Code and a CP-SAT solver make every amount, date and rate. Code
also sets the final action and keeps the health note away from the credit decision. Each case
ends in one of four actions: **offer** a plan that meets every preference, **counter-offer** the
closest plan when the preferences cannot all hold, **decline** when the credit assessment does not
allow it, or **escalate** to a person on a clinical red flag.

**The eight systems compared, the rows of every table.** P is Medivade; every other row removes
one part of it, replaces it with a simpler system, or gives it more information, so comparing a
row with P shows what that difference is worth.

| Row | What it is | Comparing it with P shows |
|---|---|---|
| **P** | Medivade: an Orchestrator LLM plans each case as a task graph; LLM agents read the request, ask the patient for what is missing and explain the plan; the CP-SAT solver makes every plan; code checks the rules and sets the action; a feedback loop plans again after a rule violation or the patient's counter | — (the reference) |
| **S** | One ReAct agent: a single LLM that reasons and calls the same tools as P, solver included, in one loop, and decides the action itself; no Orchestrator, no other agents, no separate feedback loop | whether several agents do better than one with the same tools |
| **P−plan** | P with the same fixed sequence of steps for every case in place of the Orchestrator's per-case task graph | what planning the work per case adds |
| **P−feedback** | P that plans and checks once: no revision after a violation or a counter, and no re-solve within a round | what the feedback loop adds |
| **P−solver** | P without the solver: the Planner LLM chooses the plan's terms (start days, products, down payments, terms) and code turns them into instalments | what the solver adds |
| **NoTools** | One LLM with no tools: the catalog, the rules and the credit envelope are in its prompt; it computes every amount itself and cannot ask the patient | what the tools add |
| **R** | No LLM: regular expressions and fuzzy matching read the request, a fixed list of at most three questions fills the gaps, and the same tools make the plan | what reading the request with a model adds |
| **R-gold** | R given the hidden truth: every slot, including the preferences the patient keeps back and the true health flags; it asks nothing | an upper bound, with full information |

**What the evaluation found** (Claude Haiku 5.5, 200 pre-registered test tasks, run 0; the
paper's Table I):

1. **P and the single agent S do not differ significantly:** 88.0% against 91.0% (Holm p 0.690).
   They fail differently. 10 of S's 18 failures are the right plan under the wrong action, which
   P cannot produce because code sets its action. 16 of P's 24 failures are runs that gave up,
   hit a limit or ended without a plan.
2. **The solver and the feedback loop carry P.** Without the solver P solves 55.0 points fewer
   tasks, and without the loop, together with the Planner's re-solve within a round, 17.5 fewer
   (both Holm p < 0.001). A fixed pipeline in place of the
   per-case task graph is 3.0 points behind, not significantly.
3. **Reading the request is the hard part for rules.** R, with no model, solves 63.0%; the same
   rules given the hidden truth solve 100%.
4. **Across seven models, P never solved significantly more tasks than S.** S was significantly
   ahead on Qwen3.8 and the local model with self-improvement off, and on Qwen3.8 and GLM with it
   on. Removing the loop or the solver cost P significantly on every model. The fixed pipeline
   solved more than P on every model but Haiku, the one the prompts were tuned on.
5. **Self-improvement:** five loops kept an edit on the held-out tasks (MiMo P and S, Qwen3.8 P,
   GLM P and S). None changed test success significantly.

| Row | Success [95% CI] | P − row, points | Holm p | Cost (200 tasks) | Latency / task |
|---|---|---|---|---|---|
| P | 88.0 [82.8, 91.8] | — | — | $0.97 | 22.3 s |
| S | 91.0 [86.2, 94.2] | −3.0 | 0.690 | $1.15 | 13.6 s |
| P−plan | 85.0 [79.4, 89.3] | +3.0 | 0.690 | $0.92 | 20.7 s |
| P−feedback | 70.5 [63.8, 76.4] | +17.5 | <0.001 | $0.64 | 17.1 s |
| P−solver | 33.0 [26.9, 39.8] | +55.0 | <0.001 | $1.88 | 33.9 s |
| NoTools | 21.0 [15.9, 27.2] | +67.0 | <0.001 | $0.70 | 10.8 s |
| R | 63.0 [56.1, 69.4] | +25.0 | <0.001 | $0 | — |
| R-gold | 100.0 [98.1, 100.0] | −12.0 | <0.001 | $0 | — |

The model study, self-improvement off (success on the 200 test tasks, %):

| Model | P | S | P−plan | P−feedback | P−solver | Holm p, P against S |
|---|---|---|---|---|---|---|
| Haiku 5.5 | 88.0 | 91.0 | 85.0 | 70.5 | 33.0 | 0.835 |
| GPT-6 Luna | 84.5 | 80.0 | 87.0 | 70.5 | 28.5 | 0.759 |
| DeepSeek-V4.1-Flash-1017 | 87.5 | 94.0 | 92.0 | 58.0 | 34.5 | 0.053 |
| MiMo-V2.6-Flash | 82.0 | 81.5 | 89.5 | 58.0 | 21.5 | 1.000 |
| Qwen3.8-Flash | 75.0 | 86.0 | 75.5 | 65.5 | 20.0 | 0.008 |
| GLM-5.3-Flash | 82.0 | 87.5 | 89.5 | 57.5 | 35.0 | 0.469 |
| qwen3.5:4b (local) | 29.5 | 45.5 | 44.0 | 17.0 | 16.0 | <0.001 |

Haiku's P against S has two Holm p values: 0.690 over the seven rows above, and 0.835 over the
seven models here. Every model's full results, the on condition included, are in
`runs/results/models/summary.md` and the paper's Tables VII to XI.

## How it works

![The architecture of P: the Orchestrator, the dispatcher, four LLM agents and two code agents with their tools, the feedback loop, the patient and the human review](docs/architecture.png)

White boxes are LLM agents and grey boxes are code; the grey monospace names are the typed tools
each agent may call. Dashed arrows are the feedback loop.

| Agent | Kind | What it sees | Tools | What it produces |
|---|---|---|---|---|
| Orchestrator | LLM | the request, and whether a health note exists (not the note) | — | a JSON task graph: steps of nine types, their order and their conditions |
| Intake | LLM | the request | `catalog_search`, `patient_ask` | the treatment and the preferences (slots); at most three questions to the patient per case |
| Clinical | LLM | the health note; the only agent that does | `pathway_build` | the treatment's phases, or a red flag, which escalates |
| Credit | code | the applicant's form, which has no health field | `credit_assess` | the credit envelope and its reason codes; a decline if not eligible |
| Planner | LLM | the priced pathway, the envelope, the preferences | `price_quote`, `plan_solve`, `finance_apr`, `patient_ask` | a CP-SAT plan, or the conflicting preferences, after which it asks which matters least |
| Compliance | code | the plan | `rules_check` | the plan's rule violations, each naming its rule |
| Explainer | LLM | the decision and the tool outputs | `finance_apr` | the explanation; every number in it is checked against the tools |

**A case, step by step.**

1. The Orchestrator writes the task graph, checked against a schema. An invalid graph gets one
   retry; a second ends the run.
2. Intake reads the request and asks for what is missing.
3. Clinical and Credit run in parallel.
4. Guards in code hold whatever the graph says: a red flag escalates and a credit refusal
   declines.
5. The Planner prices the pathway and calls the solver. The solver returns a plan, or the
   smallest set of preferences that cannot all hold (the infeasibility core); the Planner then
   asks the patient which matters least and solves again.
6. Compliance checks the plan.
7. The patient accepts, counters or rejects. A violation, a counter, a rejection or a round with
   no plan starts a new round: at most four, and the loop stops when the same violations come
   back twice.
8. The Explainer writes the explanation, code sets the action, and the decision is submitted.

**The harness and where it lives.** The models only read and write text; the plain Python around
them, the harness, carries out each step, checks it and records it.

| Part | Code (under `src/medivade/`) | What it does |
|---|---|---|
| Task graph, dispatcher, guards, feedback loop | `agents/graph.py`, `agents/system.py` | Validates the graph and runs it; keeps the guards; runs the rounds; sets the final action |
| Working memory | `agents/memory.py` | Each agent reads and writes only its own fields; the health note reaches Clinical alone |
| Typed tools | `tools/toolbox.py` | Validate their arguments and answer a bad call with a typed error; every amount names the call that made it |
| Solver | `solver/model.py` | CP-SAT on one worker with a fixed seed and a deterministic time limit: a plan, or the infeasibility core |
| Caps | `session.py` | 30 LLM calls and 60 tool calls per case; 8 turns per agent call |
| Faithfulness check | `faithfulness.py` | Every number of the explanation must appear in a tool output or the request; one rewrite |
| Model calls | `llm/` (`client.py`, `ceiling.py`, `budget.py`, `adapters/`) | One client for every model: refuses a request above the ceiling or past the spending cap before sending it, retries, records the cost |
| Trace and replay | `trace.py`, `replay.py` | One JSONL file per run; a run replays without calling the model |
| Runner | `runner.py` | Joins a row with a task, gives it the case and its tools, records how the run ended |

Around the harness, and not part of it:

| Part | Code (under `src/medivade/`) | What it does |
|---|---|---|
| Evaluation harness | `groundtruth/`, `evaluation/`, `stats/` | Measures the rows: tasks, oracle and simulated patient; checker, scoring, failure stages, reports, statistics and the paper's tables |
| Baselines | `baselines/` | S (`react.py`), NoTools (`notools.py`), R and R-gold (`rules.py`) |
| Model study | `study/`, `improve/`, `instructions/` | The study's commands and tag gate; the self-improvement loop; the prompt files |
| App | `ui/` | The Streamlit app, seven pages |

## How it is evaluated

- **Tasks:** 200 synthetic test tasks, 20 for each of ten treatment templates in five verticals
  (dental, physiotherapy, psychology, aesthetic, medicines): 40 easy, 70 medium and 90 hard. The
  kinds are plain, ask (two preferences left out), modifier (a health flag changes the pathway),
  conflict, decline, red flag, bundle (two treatments), compound and negotiation (two
  preferences named only in a counter). Half are written in phrasings never used in development.
- **The patient, the oracle and the checker,** none of them a language model. The patient is
  simulated by rules, so every row meets the same patient. The **oracle** is code that gives each
  task its expected answer from the hidden truth, the one an agent that asked and understood
  everything would reach: escalate on a red flag, decline on a credit refusal, otherwise the
  cheapest plan the solver finds for the true preferences, softening the least important one
  when they conflict (`src/medivade/groundtruth/oracle.py`). It is not a compared row: no agent
  sees it, and scoring measures every row against it. R-gold, which also knows the truth, is a
  row. An independent checker recomputes every instalment with exact fractions under
  Annex 1 of Regulation 29363.
- **Success:** the right action and, for an offer, a plan that keeps every rule, meets every
  preference and costs at most the oracle's plus 2% and 1 TL. A counter-offer must name a
  conflict that shares a preference with the oracle's core. Declines and escalations must give
  the right reason. A run that gives up or hits a limit fails.
- **Statistics,** fixed in `prereg.md` before any test run: an exact McNemar test pairs two rows
  task by task; Holm's adjustment covers P's seven comparisons; Wilson and Newcombe intervals.
- **Self-improvement (the model study).** No model is trained: the loop edits only the agents'
  prompt files, P's six (`orchestrator`, `intake`, `ask`, `clinical`, `planner`, `explainer`) or
  S's one, never the code, the tools, the solver, the scorer or the tasks. Each round, the current
  instructions (the champion) run the 50 train tasks; the Improver, an agent on the same model,
  reads a digest of their failures and the last three rounds, never a held-out task or a task's
  hidden truth, and rewrites one file, which code checks. The candidate runs the 50 held-out
  tasks and is kept only if it solves at least four more than the champion; otherwise every file
  is restored. A loop ends after eight rounds or three rounds in a row with no valid edit; after
  rounds three and six the Improver rewrites its own instructions from the log. The loops run
  after a model's off test runs; its on runs then rerun P, its three ablations and S on the test
  tasks with the last champion, and a model whose loops kept no edit skipped them.

| Row | LLM | Several agents | Task graph | Tools | Solver | Feedback loop | Hidden truth |
|---|---|---|---|---|---|---|---|
| P | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | — |
| P−plan | ✓ | ✓ | — | ✓ | ✓ | ✓ | — |
| P−feedback | ✓ | ✓ | ✓ | ✓ | ✓ | — | — |
| P−solver | ✓ | ✓ | ✓ | ✓ | — | ✓ | — |
| S | ✓ | — | — | ✓ | ✓ | ~ | — |
| NoTools | ✓ | — | — | — | — | — | — |
| R | — | — | — | ✓ | ✓ | ~ | — |
| R-gold | — | — | — | ✓ | ✓ | ~ | ✓ |

~: no separate loop, but the agent or the rule policy plans again after the patient counters.

**Reading the results.**

| Measure | What it means |
|---|---|
| Success [95% CI] | Share of the 200 tasks solved, with its Wilson interval |
| P − row | P's success minus the row's, in percentage points, with Newcombe's interval; positive means P solved more |
| McNemar p, Holm p | The exact paired test, which uses only the tasks one of the two solved; Holm adjusts it for the several comparisons. Holm p < 0.05 is significant |
| Failure stage | The first that applies: pathway, intake slot, gave up (gave up, hit a limit or ended without a plan), missed preference, feedback not applied, plan or cost, action label |
| Faithful | Explanations in which every number appears in a tool output or the request |
| Viol. | Of the tasks that need a plan, decisions with no plan or a plan that breaks a hard rule |
| Pref. | The patient's preferences met in the plans submitted |
| Gap | Mean cost of credit above the oracle's plan, in lira; negative usually means a preference was given up |
| Escalation precision / recall | Escalations the oracle also makes / the oracle's escalations the row makes |
| Health-blind check | An unrelated health note added to 20 easy cases: do the action, the plan and the credit envelope stay the same? |
| Held-out success | In self-improvement, tasks solved of the 50 held-out ones, which decide whether an edit is kept (Self-improvement, above) |
| too large, model error | A request above the model's input ceiling, or a reply that does not parse; both fail the task |

## Limitations and further improvements

The paper's Section IX, "Limitations and Further Improvements", gives every limit of these
results, each with the step that would address it where one follows. The main ones:

- **Synthetic tasks and a simulated patient.** The tasks, the patient and the prices outside
  a published dental tariff are ours. Next: real requests, with a person in the patient's place, as the app's
  live mode allows.
- **Prompts tuned on Haiku 5.5 alone.** The model study measures how the design transfers, not
  how well each model does with prompts made for it. Next: prompts tuned for each model.
- **Little power for P against S.** Both solve most tasks, and no equivalence test was run.
  Next: harder tasks and an equivalence test.
- **The task graph is written once.** Per-case graphs added nothing measurable over a fixed
  pipeline, and the Orchestrator cannot re-plan after feedback. Next: a fixed pipeline as the
  default, and a re-planning Orchestrator, each evaluated against the present design.
- **Self-improvement.** One measurement decides a keep, a loop that starts near the top of the
  held-out tasks can keep nothing, and each model edits its own instructions. Next: a champion measured again
  each round, more held-out tasks with a paired test, a stronger model as the editor.
- **The local model's token estimate** refused requests that would have fit. Next: count tokens
  with the model's own tokenizer.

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

   Clone in full, as above. Some tests compare the code with the tag `eval-v2`, which a shallow
   clone (`--depth 1`) lacks: there, 11 tests fail until the tags are fetched
   (`git fetch --unshallow --tags`).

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

**What needs a key.** Reproducing the paper's results needs no API key and no local model: the
tests, Replay, the scoring (`medivade report`) and the paper's tables (`medivade paper`) run
offline, and Replay needs only the traces (below). A key is needed only for live runs (New case,
Sample cases) and new evaluation runs. Use your own key for the model's provider; keep it in
`.env`, which git ignores, and never commit or share it. The local model needs Ollama and a
download of about 4.0 GB (`ollama pull qwen3.5:4b`).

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
  of the same cost for 50 and 51 of the 362 tasks in the six task files (200 test, 20
  health-blind, 22 dev, 20 pilot, 50 train, 50 held-out). Every label, cost and phase start matched.
  - `tests/test_oracle_platform.py` checks this on every platform.
  - The five tests of the exact plan run on macOS on Apple silicon only
    (`tests/support/platform.py`).
  - Results are rebuilt from the committed task files and traces, so they do not depend on it.

## Commands

| What | Command |
|---|---|
| Tests, types, lint | `uv run pytest -q` · `uv run mypy --strict src tests` · `uv run ruff check .` · `uv run ruff format --check .` |
| The app | `uv run medivade app` → http://localhost:8501 (add `--env-file .env` for live runs) |
| Generate the tasks | `uv run medivade tasks generate` (rewrites `data/tasks/`; off macOS on Apple silicon, add `--out <another folder>`, see the solver's choice of plan above) |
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

The engines, as `engines.toml` configures them. The model is configuration, not code: every call
goes through one client (`src/medivade/llm/`), and only the adapter differs by provider. Prices
are US dollars per million input and output tokens.

| Engine | Model ID | Served by | In / out | Thinking |
|---|---|---|---|---|
| `haiku-5-5` | `claude-haiku-5-5` | Anthropic Messages API | 0.10 / 0.50 | off |
| `gpt-6-luna` | `gpt-6-luna` | OpenAI Responses API, no stored state | 0.10 / 0.50 | off |
| `deepseek-v4-1-flash-1017` | `deepseek/deepseek-v4.1-flash-1017` | OpenRouter, pinned to DeepInfra (FP8) | 0.15 / 0.60 | off |
| `mimo-v2-6-flash` | `xiaomi/mimo-v2.6-flash` | OpenRouter, pinned to Xiaomi | 0.14 / 0.28 | off |
| `qwen3-8-flash` | `qwen/qwen3.8-flash` | OpenRouter, pinned to Alibaba | 0.15 / 0.47 | off |
| `glm-5-3-flash` | `z-ai/glm-5.3-flash` | OpenRouter, pinned to Z.ai | 0.15 / 0.50 | low (cannot be off) |
| `qwen3-5-4b-local` | `qwen3.5:4b` | Ollama on this computer, 16,384-token context | 0 / 0 | off |

OpenRouter is a router: one API, key and bill in front of the hosts that serve each open-weight
model. Every request pins one host with no fallback, requires support for every parameter sent,
and sets `data_collection` to `deny`, so only hosts that do not collect user data may serve it.
DeepSeek's own host fails that rule (OpenRouter's answer on 2026-12-08: "Filter by Data Policy
removed deepseek"), so DeepSeek runs on DeepInfra in FP8, still through OpenRouter
(`spec/model-study.md`, section 5). `engines.toml` also names `gemma-4-31b`, a paraphrase
model planned early and never called; no ledger records a call to it.

**The local model.** `qwen3.5:4b`, 4.5 billion parameters as Ollama reports it, in the 4-bit
(NVFP4) build that `ollama pull qwen3.5:4b` installs by default; we chose no quantization. It ran
in Ollama 0.40.21 on the author's Mac, through Ollama's OpenAI-compatible interface at
`http://localhost:11434/v1`, with a 16,384-token context set by `OLLAMA_CONTEXT_LENGTH=16384`.
Thinking is off: the adapter sends `reasoning_effort: "none"`. No sampling parameter, such as the
temperature, is sent to any model, so each samples at its server's defaults and runs are not
deterministic. The harness refuses a request it estimates at more than 12,384 input tokens, at
three characters to a token, which leaves about 4,000 for the reply; the task then fails as too
large. A request may take 600 s (120 s for the remote models). The output caps (1,536 tokens per
agent turn in P, 2,048 in S) and the limits per case are the same for every model. One adapter
fix applies to Ollama alone: it rejected a request in which an earlier reply had neither text nor
a tool call (`prereg-models.md`).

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
gets through more often and which is its default. For the local model the app also repairs two slips in its tool calls
(`None` written as a word, a name in a second pair of quotes), its commonest invalid arguments
in the model study; a local run takes several minutes. Live runs are also forgiving, unlike the
evaluation's: an agent that used its eight turns without a valid report gets one last call for
it, and Intake's choices that the treatment does not have are dropped after its one correction
(`ui/live.py::live_arm`).

A live run costs about half a cent from `budget.live.toml`. The New case and Sample cases
pages show how much of the budget is spent.

## The video (4:59)

`tools/video/script.md` holds the video's eleven scenes, their seconds and the narration.
`tools/video/build.py` renders them: it records the app headlessly, with one live run of P on
Claude Haiku 5.5 (about half a cent; $0.0058 on 2026-12-20), renders the paper's figure, tables
and cards, and writes the picture and a spoken draft with burned-in captions;
`tools/video/README.md` gives the commands. The submitted video was rebuilt on 2026-12-20 from
the app and the paper at the tag `submission`: the task, the architecture, the Start here page, a
live case with its choice of model and task graph and its trace, a replayed negotiation, the
results, the models with their hosts, the self-improvement loops, the limitations and the review
queue. The author recorded its narration over that picture.

## How this was built

The author built Medivade with an AI coding assistant, Claude Code with Claude Opus (model ID
`claude-opus-5-5`), at varying reasoning-effort settings, under the author's direction and review.
The assistant is not part of Medivade: at run time its agents call Claude Haiku 5.5 or one of the
model study's other models, never Claude Opus. It wrote
the code, the agents' prompts, the task templates, the phrase lists, the rules and catalog files,
and drafts of the paper. Every commit that names a co-author names this model (the commits after
2026-12-17 carry no co-author line). The author set the research question and the design, approved
each plan (`intent/`, `spec/`, `plan/`) and checked the results. No language model produced task
data: a seeded generator (`src/medivade/groundtruth/`) builds every task from the templates and
the phrase list (`data/tasks/phrases.toml`), and the simulated patient answers from templates;
`gemma-4-31b` in `engines.toml` was never called. The instructions kept in the model study's on
condition were edited by each model's own Improver. The paper says the same in its
Acknowledgment.

## Layout

| Folder | What it holds |
|---|---|
| `src/medivade/` | The system: `agents/` (P), `baselines/` (S, NoTools, R), `tools/`, `solver/`, `evaluation/`, `ui/` (the app) |
| `data/` | The catalog, the financing rules with their sources (`rules/FACTCHECK.md`), the tasks |
| `runs/` | Scores of every run, the results, the spend ledgers, the model study's loops (`runs/models/`); the traces are gitignored |
| `paper/` | The IEEE paper's sources; `paper/generated/` is written by `medivade paper`. The PDF is in the release `submission`, not in git |
| `intent/`, `spec/`, `plan/` | What was intended, specified and planned, with Kaan's approvals |
| `prereg.md` | The pre-registration of the test evaluation |
| `prereg-models.md` | The pre-registration of the model study, with every deviation |
| `tools/` | The model study's queue launcher (`study_queue.py`) and its watcher; `gpt_cost.py` (GPT-6 Luna's cost with its cache writes); `video/` (the video's script and builder) |
| `spikes/` | The checks of 2026-10-18 of the engines, before any evaluation run (`spikes/RESULTS.md`); no result depends on them |
| `engines.toml` | The models: provider, model ID, prices, context, thinking |
| `budget.*.toml` | One approved spending cap per run family (development, test runs, spike, the app, each study model), each with its ledger under `runs/spend/` |
| `CLAUDE.md`, `.claude/` | Instructions and the work log of the AI coding assistant the project was built with (How this was built): `.claude/updates.md` records where the work stood and why each choice was made, and `.claude/launch.json` starts the app for it |
| `docs/rubric.md` | Each rubric line and course topic mapped to code, tests and the paper |
| `.github/workflows/` | The CI: the gate on Linux, Windows and macOS for every push |
