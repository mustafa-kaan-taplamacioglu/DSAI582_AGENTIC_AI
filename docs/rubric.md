# Rubric map (PA-3)

Each line of the final-project rubric and each course topic the project uses, with the code
that does it, the test that proves it, and where the paper reports it. Paths are from the repo
root. Paper sections are named, since their numbers move as sections are added.

## The rubric (30%: three parts of 10%)

### 1. Agent system development

| Rubric line | Code | Test | Paper |
|---|---|---|---|
| **Reasoning and planning pipeline.** An Orchestrator LLM emits a task graph per case; the dispatcher runs it, with guards. | `src/medivade/agents/orchestrator.py`, `agents/graph.py`, `agents/system.py` (`MultiAgent.run`, `CaseRun.plan`) | `tests/agents/test_orchestrator.py`: `test_a_case_without_a_health_note_skips_clinical`, `test_an_invalid_graph_gets_one_retry_with_its_error`, `test_two_invalid_graphs_end_the_run` | Method, "Task graph and dispatcher"; Results, Table "Distinct task graphs" |
| **Tool integration.** Nine typed tools; numbers in a plan come only from tools. | `src/medivade/tools/toolbox.py`; the solver in `src/medivade/solver/model.py` (CP-SAT) | `tests/tools/test_toolbox.py`: `test_a_scripted_case_runs_every_tool_and_the_plan_names_its_call`, `test_a_bad_call_returns_its_typed_error` | Method, "Tools"; Problem Formulation; Results, P against P − solver and NoTools |
| **Execution and feedback loop.** Violations, the solver's core and the patient's counter each start a revision, within four rounds. | `agents/system.py` (`CaseRun.comply`), `agents/memory.py` (revision log) | `tests/agents/test_system.py`: `test_a_counter_starts_a_revision_that_is_logged`, `test_violations_start_a_revision_before_any_offer`, `test_the_loop_stops_after_four_rounds`, `test_the_same_violations_twice_stop_the_loop` | Method, "The feedback loop"; Results, Figs. "rounds" and "signals", P against P − feedback |

### 2. Experimental evaluation

| Rubric line | Code | Test | Paper |
|---|---|---|---|
| **Quantitative, task-based.** 200 seeded test tasks with an oracle and an independent checker. | `src/medivade/groundtruth/generate.py`, `groundtruth/oracle.py`, `evaluation/checker.py`, `evaluation/scoring.py` | `tests/groundtruth/test_generate.py`, `test_oracle.py`, `test_brute_force.py`; `tests/evaluation/test_checker.py`, `test_scoring.py` | Experimental Setup, "Tasks", "Scoring and statistics" |
| **Comparison against baselines.** Eight rows: P, S (ReAct), three ablations, NoTools, R and R-gold, on the same tasks. | `src/medivade/baselines/react.py`, `notools.py`, `rules.py`; the ablations are flags of `agents/system.py` | `tests/baselines/test_notools.py`, `test_rules.py`; `tests/test_cli.py`: `test_every_row_of_the_spec_runs_its_own_arm` | Experimental Setup, "Rows"; Results, Table "Success on the 200 test tasks" |
| **Statistics fixed in advance.** Exact McNemar, Holm, Wilson and Newcombe, pre-registered in `prereg.md` (tag `eval-v1`). | `src/medivade/stats/inference.py`, `evaluation/report.py`, `evaluation/taxonomy.py` | `tests/stats/test_inference.py`, `tests/evaluation/test_report.py`, `test_taxonomy.py` | Experimental Setup, "Scoring and statistics"; Results |

**The results** are in `runs/results/test-v1/report.md` (and `report.json`). P solved 185 of 200
tasks, S 188 (McNemar p = 0.69). P beats P − feedback, P − solver, NoTools and R at Holm
p < 0.001; P against P − plan is not significant.

### 3. Research paper (IEEE style)

| Rubric line | Where |
|---|---|
| **Problem formulation** | `paper/sections/problem.tex` |
| **Methodology** | `paper/sections/method.tex`, `paper/figures/architecture.tex` (Fig. 1); `paper/sections/setup.tex` |
| **Results** | `paper/sections/results.tex`. Every table, figure and result number is generated from `report.json` by `uv run medivade paper` (PA-2), and `tests/evaluation/test_latex.py` checks that regeneration is byte-identical. |
| **Discussion** | `paper/sections/discussion.tex` (with a translated case study and threats to validity); also `intro.tex`, `related.tex`, `repro.tex`, `conclusion.tex` and the abstract in `paper/main.tex`. `tests/evaluation/test_latex.py` checks that every section PA-1 names is there, in order. |

## Course topics

| Weeks | Topic | Where it shows |
|---|---|---|
| 1–3 | Agents; LLMs; prompting; reasoning | Agent prompts in `agents/system.py` and `agents/orchestrator.py`; S is a ReAct agent (`baselines/react.py`) |
| 4–7 | Tool use and external APIs | `tools/toolbox.py`: typed tools with typed errors; the LLM client in `src/medivade/llm/` |
| 4–7 | Retrieval and grounding | `catalog_search` grounds the request in the treatment catalog; the Explainer's numbers are checked against tool results (`faithfulness.py`, `tests/agents/test_system.py::test_an_explanation_with_an_invented_number_is_rewritten`) |
| 4–7 | Memory and context management | `agents/memory.py`: per-agent read and write rules; the health note reaches Clinical alone (`tests/agents/test_system.py::test_only_clinical_reads_the_health_note_and_credit_reads_nothing`) |
| 8–9 | Multi-agent architectures and coordination | Hierarchical: Orchestrator over six agents; Clinical and Credit in parallel (`test_clinical_and_credit_run_in_parallel`) |
| 10–11 | Task planning, decomposition, workflows | The task graph and the dispatcher (`agents/graph.py`); the CP-SAT planner (`solver/model.py`) |
| 12–13 | Human in the loop | `uv run medivade app`, three modes. **Review:** a person approves or overrides each escalated case, with a note (`src/medivade/review.py`, `tests/test_review.py`). **Live:** P runs now on a dev or pilot case, and a person may answer in the patient's place (`src/medivade/ui/live.py`, `src/medivade/human.py`, `tests/test_human.py`, `tests/ui/test_live.py`). **Replay:** any trace. |
| 12–13 | Evaluation of agents | The whole of `src/medivade/evaluation/` and `prereg.md` |

## A trace, in short

Task `test-000`, row P, run 0 (`runs/test-p-r0/traces/test-000-r0.jsonl`, kept locally; traces
are not in git). It is a conflict: the patient's monthly and down-payment budgets cannot both
hold.

1. **Orchestrator** emits: intake → ask (when slots missing) → credit → decline (unless credit
   eligible) → plan (when credit eligible) → comply → explain. Clinical is left out, since the
   case has no health note.
2. **Intake** asks about the avoided product. The answer (Turkish): any way of paying is fine.
3. **Credit:** eligible, tier A.
4. **Planner, round 1:**
   - `plan_solve` with 1,000 TL a month and 18,000 TL down → infeasible, core
     `[monthly_budget, down_budget]`;
   - it asks the patient which matters more → the down payment, then the monthly instalment;
   - `plan_solve` with the monthly budget relaxed → `plan-3`.
5. **Compliance:** `rules_check(plan-3)` → no violations.
6. **Dispatcher** offers `plan-3` → the patient accepts.
7. **Submit:** `counter_offer`, decided by code because the plan goes past the monthly budget.
   This is the oracle's action.

## How to re-check

- **Tests and lint:**
  - `uv run pytest -q`
  - `uv run mypy --strict src tests`
  - `uv run ruff check .`
- **Results:** `uv run medivade report --prefix test --out runs/results/test-v1` (needs the
  local traces).
- **Paper:**
  - `uv run medivade paper`
  - `cd paper && tectonic -X compile main.tex`
