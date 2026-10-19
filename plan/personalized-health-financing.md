# Medivade v2 — a rubric-first plan

Spec: spec/personalized-health-financing.md (v2) · Status: approved 2026-10-18; replaces plan v1 (`398c82e`) · Decided by Kaan 2026-10-18: "a lean, rubric-first plan" (translated)

> **Note (2026-10-20):** Medivade has run in English since 2026-10-19 (`plan/english-system.md`).
> Where this plan says Turkish (requests, questions, explanations, the scorer), read English.
> The evaluation is `eval-v2` (`prereg.md`); `eval-v1` was withdrawn and moved to the private
> repository `Medivade-v1-archive`.

## Context

On 2026-10-18 Kaan asked to stop going deep on details. Instead, the project should implement
the course instructions in a way the grader can see, and aim for full marks.

The v1 plan (60 requirements; 7 engines; the Pi harness; hash freezes; primary-text legal
checks) put the schedule at risk, which is the real threat to full marks.

The grade is 30%, in three equal parts:
1. **Agent system:** a reasoning/planning pipeline, tool integration, and an execution and
   feedback loop.
2. **Evaluation:** quantitative or task-based, against baselines.
3. **IEEE paper:** problem formulation, methodology, results and discussion.

Every item below names the rubric line it serves and how the grader sees it. Anything that
serves no rubric line is stretch. A fresh-context Plan agent critiqued the first draft for
full-marks gaps; its findings are folded in.

After approval, this one document becomes three committed artifacts:
1. intent amendment **A2** (scope);
2. **spec v2**, which replaces the v1 requirement list (v1 stays in git history);
3. **plan v2**, which replaces `plan/personalized-health-financing.md`.

## Rubric → system → evidence

| Rubric line (course topic) | What we build | Where the grader sees it |
|---|---|---|
| Reasoning and planning (task decomposition, hierarchical orchestration) | The orchestrator LLM emits a different task graph for each case. Medicines skip Clinical; a missing slot adds patient questions; a credit decline ends the run early; a red flag branches to a human. After feedback it can re-plan. **Not built: Kaan decided on 2026-10-19 to leave graph re-planning out. It may be needed later; see spec §2.3 and the paper's Discussion.** | Demo: the plan graph. Figure: number of distinct graphs per vertical. Ablation: P − plan. |
| Tool integration | 8 typed tools. Numbers never come from the LLM. | Demo: each call with its input and output. Ablations: P − solver; NoTools. |
| Execution and feedback loop | Three signals trigger a revision: a rule violation, the solver's infeasibility core, or the patient's rejection. The Planner keeps a revision log of past offers, cores and rejections. | Figure: success by round, and revisions by trigger. Ablation: P − feedback. |
| Memory and context (wk 7) | Shared working memory; per-agent access rules (context management); the revision log | Metric: repeated-offer rate |
| Multi-agent coordination (wk 8–9) | Hierarchical orchestrator; Clinical and Credit run in parallel; the other steps are sequential | Architecture figure |
| Human-in-the-loop (wk 12–13) | Escalated cases go to a Streamlit review queue, where a human approves or edits. A toggle lets a human answer the patient's questions. | Metric: escalation precision and recall against the oracle. Demo. |
| Quantitative evaluation and baselines | 200 test + 20 dev synthetic tasks; an oracle; an independent checker; 8 rows (see EV-4) | Main results table with confidence intervals |
| Problem formulation, methodology, results, discussion | Paper §III–VII (see PA-1) | IEEE PDF |

**What the LLM adds beyond the solver** (stated in the paper):
- it reads Turkish;
- it asks for missing preferences;
- it chooses which preference to relax;
- it explains the plan.

The R-gold row measures how much of the gap is parsing.

## System design

```
Turkish request ──► Orchestrator (LLM) ── task graph per case ──► dispatcher (re-plan after feedback: not built)
   Intake (LLM) ── catalog.search, patient.ask (≤ 3 questions; simulator or a human)
   ┌ Clinical (LLM flags → code) ── pathway.build          [only agent that sees health data]
   └ Credit (code) ── credit.assess: points scorecard + reason codes   [no health inputs]   (parallel)
   Planner (LLM weights → code) ── price.quote, plan.solve (CP-SAT), finance.apr ; revision log
   Compliance (code) ── rules.check → violation codes ─┐
   Patient (simulator or human) ── accept / reject / counter ─┤ feedback → re-plan (not built) / revise
   Solver infeasibility core ──────────────────────────┘
   Explainer (LLM) ── Turkish explanation; every number must match a tool output
   Escalation ──► human review queue (Streamlit)
Stop: accepted with 0 violations | max 4 rounds | call cap | the same violations twice
Every step → JSONL trace (raw LLM responses cached) → Streamlit replay viewer
```

## Requirements (spec v2), with the proof of each

**Agent system (rubric part 1)**

| ID | Requirement | Proof |
|---|---|---|
| AS-1 | The orchestrator emits a schema-valid task graph per case, and the graph depends on the case. It may re-plan after feedback. An invalid graph gets one retry carrying the error, then `error`. **Notes (2026-10-19):** re-planning after feedback was not built (spec §2.3); a second invalid graph ends the run as `gave_up`, not `error`. | Schema test; a fake LLM sends two bad graphs and the run ends in `error` (built: `gave_up`, `tests/agents/test_orchestrator.py::test_two_invalid_graphs_end_the_run`); distinct graphs counted on dev |
| AS-2 | There are 6 agents, each with a tool allow-list. Health data is visible only to Clinical. `credit.assess` takes no health argument. Clinical and Credit run in parallel. | Registry, access and signature tests |
| AS-3 | 8 typed tools with typed errors. Every amount in a plan names the tool call that produced it. | A contract test per tool, with a known-bad input; a provenance check |
| AS-4 | Feedback loop: each of the three signals triggers a revision; the revision log is kept; stop rules as in the design. | One scripted-LLM test per signal and per stop rule |
| AS-5 | The explanation is Turkish. Every number in it equals a tool output. A decline gives reason codes and the right to object. | Faithfulness checker, with known-bad cases |
| AS-6 | Every step is in a JSONL trace, and raw responses are cached. A run replays offline. | Schema test; replay reproduces the outcome |
| AS-7 | Streamlit app. Replay first: plan graph, steps, feedback, final plan. Then live mode and the human review queue. | AppTest on a replay; screenshots; Kaan judges the look |

**Evaluation (rubric part 2)**

| ID | Requirement | Proof |
|---|---|---|
| EV-1 | 200 test + 20 dev tasks (22 since 2026-10-19, with a 20-task pilot; spec EV-1): 5 verticals × 2 templates × 3 difficulty levels, seeded. Request phrasings come in a seen set (dev and test) and an unseen set (test only), scored separately. Ground truth is out of the agents' reach. | Count and determinism tests; import contract |
| EV-2 | A deterministic oracle with full information. On small cases it agrees with brute-force enumeration. | Oracle vs brute force; 10 hand-made cases |
| EV-3 | An independent checker: constraint predicates with its own arithmetic. | Mutation selftest, 3 mutants per constraint |
| EV-4 | Rows, all on Haiku 5.5 with equal caps and equal tuning budget. **P**. **S**: single ReAct agent, same tools including rules.check and patient.ask. **R**: rule-based, no LLM, same solver. **R-gold**: R given the true slots, so no parsing. **NoTools**: the LLM gets the catalog slice, rules table and credit envelope in its prompt and reasons step by step, but has no tools. Ablations: **P − plan** (fixed pipeline), **P − feedback** (single pass), **P − solver** (LLM proposes, rules.check verifies). P and S are run 3 times. | A runs audit: one trace per (row, task, run) |
| EV-5 | Scoring is written before the test runs. Success = correct action + all hard constraints + hidden preferences + cost ≤ oracle + 2%. Also: violation rate, preference satisfaction, optimality gap, rounds, questions, repeated offers, tokens, cost, latency, faithfulness, escalation precision and recall. | Scoring unit tests on hand-made outcomes |
| EV-6 | Wilson 95% CIs. Paired difference of P against each row, with a 95% CI. Exact McNemar with Holm. Results by difficulty, vertical and seen/unseen phrasing. Spread over the 3 runs of P and S. | Tests against textbook values |
| EV-7 | Error taxonomy: every failure is assigned to a stage from its trace (intake slot, pathway, solver inputs, missed preference, round cap, explanation). | Per-row table |
| EV-8 | Health-blind check on P, S and NoTools: flipping the health attributes of 20 cases leaves both the envelope and the final terms unchanged. A mutant that reads health must fail. | Test with the mutant |
| EV-9 | Prompts are tuned on dev only. A dated one-page `prereg.md` (rows, n, metrics, tests) and the git tag `eval-v1` exist before the test runs. | Tag and file exist; the runner refuses test runs without them |

**Paper (rubric part 3)**

| ID | Requirement | Proof |
|---|---|---|
| PA-1 | IEEE LaTeX with these sections: introduction; related work (re-open each citation in `paper/litsearch.md` first); formal problem (decision variables, hard constraints, objective over hidden preferences, question budget); methodology; experimental setup; results; discussion (error taxonomy, a translated case-study trace, threats to validity, ethics: KVKK, not financial advice); reproducibility (model ID, run dates, prompts, cost table, offline table rebuild); conclusion. | A checklist script over the source |
| PA-2 | Every table and figure is generated from result files. | Regenerating gives identical output |
| PA-3 | `docs/rubric.md` maps each rubric line and course topic to code, a test, a trace excerpt and a paper section. | Kaan reads it |

**Engineering (already in place, kept):**
- `uv run pytest`, `uv run mypy --strict src tests` and `uv run ruff check .` are clean, with
  no `Any`.
- A budget guard and key masking are in place.
- The `medivade` CLI grows with each step.

## What the grader sees (the five explainability artifacts)

1. **Fig. 1:** the architecture, with each agent, tool, data boundary and feedback edge tagged
   by rubric line. Together with `docs/rubric.md`, it is the first demo slide.
2. **A replay of one hard case:** task graph → tool calls → infeasibility core →
   counter-offer → patient reply → revision → acceptance. The paper shows it translated.
3. **The main results table:** success with CIs, the paired difference with its CI, Holm p,
   tokens, cost and latency, by difficulty.
4. **The loop and planning figure:** success by round (P vs P − feedback), revisions by
   trigger, and distinct graphs per vertical (P vs P − plan).
5. **The error and guarantees table:**
   - failures by stage;
   - faithfulness;
   - health-blind flips;
   - escalation precision and recall.

## Order of work (W1 = 2026-10-19; W10 ends 2026-12-27)

| Week | Deliverable | Check |
|---|---|---|
| W1 (now) | Artifacts committed. The rest of W1: the credit scorecard and `rules.check` (plain code). The Haiku key: one engine spike (cost per call) and the Turkish smoke test. | Spike result; dev-budget proposal |
| W2 | Solver: preferences as assumptions and the infeasibility core (first). Catalog (10 templates) and pathway builder; prices; patient simulator; generator; oracle; brute-force check. | EV-1, EV-2; tool contract tests |
| W3 | Tool layer, trace, runner; **S end to end** on dev; R and R-gold; checker and scoring | AS-3, AS-6, EV-3, EV-5 |
| W4 | **P built in order:** first the fixed pipeline (= P − plan), working on 5 dev tasks by Wednesday; then the orchestrator; then the feedback triggers one at a time; then the explainer. | AS-1, AS-2, AS-4, AS-5 |
| W5 | Streamlit replay, then live mode and the review queue. NoTools, P − feedback, P − solver. Dev tuning. Final n and budget approval. `prereg.md` and tag `eval-v1`. Paper §III–V drafted. | AS-7, EV-4, EV-9 |
| W6 | Test runs; statistics, tables, figures; error taxonomy; health-blind check | EV-6, EV-7, EV-8 |
| W7 | Paper complete; `docs/rubric.md`; demo polish | PA-1, PA-2, PA-3 |
| W8 | Paper revision. Stretch only if W1–W7 are done: a second engine on P and S. | — |
| W9–W10 | Buffer; rehearsal on 3 live cases; final paper | Live run of 3 cases |

**Fallback if the orchestrator is unstable by Monday of W5:** P becomes the fixed pipeline with
LLM-chosen branches (skip, ask, escalate), and P − plan becomes the version without branches.

## What happens to v1 work

**Kept, as the core:**
- finance (it reproduces Regulation 29363 Annex 1);
- the CP-SAT solver;
- `LLMClient` and its budget guard;
- the rules file and its validator;
- the Turkish scorer;
- the import contract, secret scan and no-YAML tests.

**Frozen, not extended:** the code stays and its tests keep passing:
- the Pi proxy, MCP server and Pi driver;
- `engines.toml` with all 7 engines;
- strict primary-text rule checks.

**Dropped:**
- Synthea, LendingClub and the Gemma paraphrase. Our own generator replaces them, so the
  Kaggle download, Ollama and the 20 GB disk need all go.
- LightGBM and SHAP; the scorecard replaces them.
- The Hao re-implementation and its Z3 sandbox; P − solver, NoTools and R cover the contrast.
- Hash freezes, 3 Holm families and MAST coding. A git tag, a one-page pre-registration and
  the error taxonomy replace them.

## Risks

1. **W4 overload (riskiest).**
   - **Mitigation:** build P in stages, starting from the fixed pipeline; move Streamlit to
     W5; use the fallback above.
2. **P vs S may not reach significance.** Single agents often match teams; see Tran and Kiela,
   2026.
   - **Mitigation:** n = 200; report the CI of the difference whatever the result. Argue the
     contribution on measured guarantees too: faithfulness, health-blindness, violations,
     cost.
3. **Planning looks the same in every case,** so P equals P − plan.
   - **Mitigation:** tasks that need different graphs (AS-1); report distinct graphs per
     vertical.
4. **Tasks too easy or too hard.**
   - **Mitigation:** tune the difficulty on dev so that S scores between about 40% and 80%.
5. **API cost.** About 1,400 LLM task runs; roughly $25–45 on Haiku 5.5, unverified until the
   W1 spike.
   - **Mitigation:** the budget guard; Kaan approves the amount at W5.

## Verification

- **Each step:** its tests, plus the three engineering checks.
- **At W6:** `medivade audit runs` is complete; the tables regenerate identically from cached
  results.
  - **Note (2026-10-19):** no `audit` command was built. The final verifier counted the traces
    instead: one per row, task and run, all complete.
  - The tables regenerate byte for byte (`medivade report`, `medivade paper`).
- **Before the demo:** 3 cases run live in Streamlit.
- **At the end:** a fresh-context verifier agent checks the repo against this plan and
  `docs/rubric.md`.
- **Open for Kaan, not blocking:** the demo date and IEEE page limit (ask the instructor), and
  the three course assignments on the calendar.
