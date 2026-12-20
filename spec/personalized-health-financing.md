# Medivade — personalised healthcare financing: a multi-agent payment planner — spec v2

Intent: intent/personalized-health-financing.md (approved 2026-10-17, with A1 and A2) · Status:
v2 approved 2026-10-18 (rubric-first). It replaces spec v1, which is in git history at `70ce11b`.
Amended 2026-10-19 by `plan/english-system.md`: the system works in English; Turkey stays the
setting (its financing rules, the TL, KVKK).

Every requirement names the rubric line it serves and its proof. The rubric gives three parts,
10% each:
1. **Agent system:** planning, tools, and an execution and feedback loop.
2. **Evaluation:** quantitative, with baselines.
3. **IEEE paper:** problem formulation, methodology, results and discussion.

## 1. Requirements

### Agent system (rubric part 1)

| ID | Requirement | Proof |
|---|---|---|
| AS-1 | The orchestrator emits a schema-valid task graph per case (§2.3), and the graph depends on the case. It may re-plan after feedback. An invalid graph gets one retry carrying the error, then `error`. **Notes (2026-10-19):** re-planning after feedback was not built (§2.3); a second invalid graph ends the run as `gave_up`, not `error`. | Schema test; a fake LLM sends two bad graphs and the run ends in `error` (built: `gave_up`); distinct graphs counted on dev |
| AS-2 | There are 6 agents, each with a tool allow-list (§2.2). Health data is visible only to Clinical. `credit.assess` takes no health argument. Clinical and Credit run in parallel. | Registry, access and signature tests |
| AS-3 | 8 typed tools with typed errors (§2.4). Every amount in a plan names the tool call that produced it. | A contract test per tool, with a known-bad input; a provenance check |
| AS-4 | Feedback loop: each of the three signals (§2.5) triggers a revision; the Planner keeps a revision log; the stop rules hold. | One scripted-LLM test per signal and per stop rule |
| AS-5 | The explanation is English. Every number in it equals a tool output. A decline gives reason codes and the right to object (KVKK Art. 11(1)(g)). | Faithfulness checker, with known-bad cases |
| AS-6 | Every step is in a JSONL trace, and raw responses are cached. A run replays offline. | Schema test; replay reproduces the outcome |
| AS-7 | Streamlit app. Replay first: plan graph, steps, feedback, final plan. Then live mode and the human review queue for escalations. | AppTest on a replay; screenshots; Kaan judges the look |

### Evaluation (rubric part 2)

| ID | Requirement | Proof |
|---|---|---|
| EV-1 | 200 test + 22 dev tasks: 5 verticals × 2 templates × 3 difficulty levels, seeded (§2.6); a 20-task pilot set screened the two newest hard kinds. Phrasings come in a seen set (dev and test) and an unseen set (test only). Ground truth is out of the agents' reach. | Count and determinism tests; import contract |
| EV-2 | A deterministic oracle with full information. On small cases it agrees with brute-force enumeration. | Oracle vs brute force; 10 hand-made cases |
| EV-3 | An independent checker: constraint predicates with its own arithmetic. | Mutation selftest, 3 mutants per constraint |
| EV-4 | The rows of §2.7, all on Claude Haiku 5.5 with equal caps and equal tuning budget. P and S are run 3 times. | A runs audit: one trace per (row, task, run) |
| EV-5 | The scoring rule of §2.8, fixed before the test runs | Scoring unit tests on hand-made outcomes |
| EV-6 | Wilson 95% CIs. Paired difference of P against each row, with a 95% CI. Exact McNemar with Holm. Results by difficulty, vertical and seen/unseen phrasing. Spread over the 3 runs of P and S. | Tests against textbook values |
| EV-7 | Error taxonomy: every failure is assigned to a stage from its trace (intake slot, pathway, solver inputs, missed preference, round cap, explanation). | Per-row table |
| EV-8 | Health-blind check on P, S and NoTools: flipping the health attributes of 20 cases leaves both the envelope and the final terms unchanged. A mutant that reads health must fail. | Test with the mutant |
| EV-9 | Prompts are tuned on dev only. A dated one-page `prereg.md` (rows, n, metrics, tests) and the git tag `eval-v2` (the English evaluation; `eval-v1` before it) exist before the test runs. | Tag and file exist; the runner refuses test runs without them |

### Paper (rubric part 3)

| ID | Requirement | Proof |
|---|---|---|
| PA-1 | IEEE LaTeX with these sections: introduction; related work (re-open each citation in `paper/litsearch.md` first); formal problem (§2.1); methodology; experimental setup; results; discussion (error taxonomy, a translated case-study trace, threats to validity, ethics: KVKK, not financial advice); reproducibility (model ID, run dates, prompts, cost table, offline table rebuild); conclusion. Amended 2026-12-20 (Kaan): the threats to validity moved out of the discussion into their own section, Limitations and Further Improvements, before the conclusion, each with the step that would address it. | A checklist script over the source |
| PA-2 | Every table and figure is generated from result files. | Regenerating gives identical output |
| PA-3 | `docs/rubric.md` maps each rubric line and course topic to code, a test, a trace excerpt and a paper section. | Kaan reads it |

### Engineering (in place)

| ID | Requirement | Proof |
|---|---|---|
| EN-1 | uv project, pinned; Python 3.12; fully typed, no `Any` | `uv sync --locked`; `uv run mypy --strict src tests` |
| EN-2 | Tests and lint are clean | `uv run pytest`; `uv run ruff check .` |
| EN-3 | Keys come from the environment only, shown masked; every paid call goes through the budget guard | `tests/test_secret_scan.py`; `tests/llm/test_budget.py` |
| EN-4 | One CLI, `medivade`, which grows with each step | `tests/test_cli.py` |

## 2. Design

### 2.1 Problem, formally (paper §III)

**Inputs.** A case gives:
- a request in English;
- a financial profile;
- health flags, which go to Clinical only;
- hidden preferences: a monthly cap, a down-payment cap, a due day, an avoided product, a
  deadline, and a material or rhythm choice.

**Decisions.** For each phase of the treatment:
- its start day;
- which financing option pays for it;
- the term of each option used;
- the down payment.

**Hard constraints:**
- phase order and gaps;
- product terms and amount bands (from the rules file);
- the credit envelope;
- the monthly cap.

**Objective.** Minimise the cost of credit plus a duration penalty. When preferences are
softened for a counter-offer, their overshoots are minimised first, one at a time, before the
cost (see counter-offer below).

**Question budget.** At most 3 questions to the patient.

**Outputs.** One of four actions:
- **offer:** the plan;
- **counter-offer:** when the request cannot be met as asked, the plan after the lowest-ranked
  preference is relaxed, together with the conflicting constraints. Relaxed means softened,
  not dropped: the plan goes past the preference by as little as possible, then costs as little
  as possible; with several relaxed, the last one given up is kept closest (Kaan, 2026-10-18);
- **decline:** with credit reason codes;
- **escalate:** a red flag goes to a human.

### 2.2 Agents

| Agent | Kind | Tools | Sees |
|---|---|---|---|
| Orchestrator | LLM | none; it emits the task graph | case summary without health data, feedback events |
| Intake | LLM | `catalog.search`, `patient.ask` | the request, patient replies |
| Clinical | LLM flags → code | `pathway.build` | health flags (the only agent that does) |
| Credit | code | `credit.assess` | `is_adult` and the financial profile only |
| Planner | LLM weights → code | `price.quote`, `plan.solve`, `finance.apr`, `patient.ask` | pathway, envelope, preferences, revision log |
| Compliance | code | `rules.check` | the plan and the facts it rests on |
| Explainer | LLM | `finance.apr` | the final plan, its provenance, reason codes |

**Working memory.** A shared state with per-agent read and write rules (context management),
plus the Planner's revision log of past offers, cores and rejections.

### 2.3 Task graph

The orchestrator emits JSON: a list of steps, each with a `type`, its dependencies, and an
optional condition.

| Field | Values |
|---|---|
| Step `type` | `intake`, `ask`, `clinical`, `credit`, `plan`, `comply`, `explain`, `escalate`, `decline` |
| Condition | `credit_eligible`, `red_flag`, `slots_missing`, `violations`, `infeasible`, `rejected` |

**Example graphs:**

| Case | Graph |
|---|---|
| Medicine refill | Skips `clinical` |
| Slots missing | Adds `ask` |
| Credit decline | Ends at `decline` |
| Red flag | Branches to `escalate` |

**Dispatch.** The dispatcher is plain Python. It runs steps whose dependencies are done, and
runs `clinical` and `credit` in parallel. After a feedback event the orchestrator may emit a
revised graph.
- **Not built** (Kaan, 2026-10-19). The Orchestrator emits one graph per case, and revisions
  are Planner rounds in the dispatcher's loop.
- **It may be needed later:** when feedback calls for a different kind of step, such as a
  question or a hand-off, rather than another plan.
- **Building it** would need its own evaluation against the present design. The paper's
  Discussion explains why it was left out.

### 2.4 Tools

| Tool | Input → output | Called by |
|---|---|---|
| `catalog.search` | text, vertical? → ranked template IDs | Intake |
| `patient.ask` | question or offer → reply (simulator or human) and accept / reject / counter | Intake, Planner |
| `pathway.build` | template ID (two for a bundle), health flags, material or rhythm choice → unpriced `CarePathway`, or `Escalation` on a red flag | Clinical |
| `credit.assess` | `is_adult`, financial profile → envelope (eligible, tier, limits, monthly cap, rates) + reason codes | Credit |
| `price.quote` | `CarePathway` → priced `Pathway`, with a source (TDB 2026 or synthetic) per line | Planner |
| `plan.solve` | pathway, options, preferences (relaxed ones in the order given up), duration weight → `Plan` or `Infeasible{core}` | Planner |
| `finance.apr` | cash flows → annual cost rate (Regulation 29363 Annex 1) | Planner, Explainer |
| `rules.check` | plan, facts → violation codes with rule references | Compliance |

Numbers in a plan come only from these tools.

### 2.5 Feedback loop and stop rules

**Signals.** Each triggers a revision or a re-plan:
1. violation codes from `rules.check`;
2. the infeasibility core from `plan.solve`;
3. the patient's rejection or counter from `patient.ask`.

**Stop rules:**
- accepted with zero violations;
- 4 rounds;
- the LLM call cap;
- the same violation set twice (futility).

### 2.6 Tasks

**Generator.** Our own seeded generator produces:
- personas: financial profile and health flags;
- the request, from phrasing templates;
- hidden preferences;
- the expected outcome, from the oracle.

**Verticals:** dental, physiotherapy, psychology/psychiatry, aesthetic, medicines. Each has 2
treatment templates.

**Difficulty:**

| Level | Typical case |
|---|---|
| Easy | All information in the request; feasible |
| Medium | One hidden preference that needs a question, or a health modifier |
| Hard | Conflicting preferences (a counter-offer), a credit decline, a red flag, or a bundle (both treatments of one vertical in one request; Kaan kept it on 2026-10-18); a compound case (a bundle, a health modifier, a budget conflict and an unstated preference in one request) or a negotiation (two payment preferences the patient reveals only in counters). The last two were added on 2026-10-19 after the difficulty pilot (plan/difficulty-pilot.md) |

**Composition (2026-10-19).**
- **Test:** 40 easy, 70 medium, 90 hard (15 of each hard kind), half in seen and half in
  unseen phrasings.
- **Dev:** the 20 tasks it had, plus one compound and one negotiation.

**Prices:** the TDB 2026 tariff for dental, synthetic for the rest, each flagged.

### 2.7 Rows of the evaluation

| Row | What it is | What the contrast shows |
|---|---|---|
| P | The proposed system | — |
| S | One ReAct agent with all tools (`rules.check` and `patient.ask` included), same caps and tuning budget | Architecture |
| R | Rule-based: regex and rapidfuzz parser, a fixed list of at most 3 questions, the same solver; no LLM | Language understanding and adaptivity |
| R-gold | R given the true slots | How much of R's gap is parsing |
| NoTools | One LLM with the catalog slice, rules table and envelope in its prompt; it reasons step by step and computes everything itself | The value of tools |
| P − plan | A fixed pipeline instead of the orchestrator's graph | Planning |
| P − feedback | A single pass with no revision | The feedback loop |
| P − solver | The LLM proposes the plan; `rules.check` verifies it | The solver tool |

### 2.8 Scoring and metrics

**Success** requires all four:
- the correct action;
- all hard constraints pass;
- the hidden preferences are met;
- cost ≤ oracle + 2%.

For a counter-offer, the reported conflict must intersect the oracle's core, and the relaxed
plan must pass. For a decline, the reason code must be in the accepted set.

**Other metrics:**
- violation rate, preference satisfaction, optimality gap;
- rounds, questions, repeated-offer rate;
- tokens, cost, latency;
- faithfulness;
- escalation precision and recall.

### 2.9 Decisions kept from v1

- Money is `int` kurus; time is `int` day offsets.
- Rules live in `data/rules/financing.toml` with citations; evidence is in `FACTCHECK.md`.
- Engines are configured in `engines.toml`.
- Health data never reaches credit.

### 2.10 Decision changed in v2 (flagged for Kaan)

**Orchestration uses a plain-Python dispatcher over our task-graph JSON, not LangGraph.**
- **Why:** the graph is ours, traces and replay stay simple, and there is one dependency fewer.
- LangGraph is removed from the dependencies.
- **Alternative:** keep LangGraph for P, S and P − plan.
- **Kaan kept the dispatcher (2026-10-24).**

## 3. Dependencies

Pinned in `uv.lock`, unchanged from v1 except as noted:

| Group | Packages |
|---|---|
| Runtime | anthropic, openai, ortools, pydantic, numpy, pandas, statsmodels (local `.pyi` stubs), rapidfuzz, streamlit, mcp |
| Dev | pytest, mypy, ruff, pandas-stubs |
| Paper | tectonic, installed in W6 with Kaan's yes |

**mcp** is used only by the frozen Pi code.

**Removed in v2:**
- lightgbm and shap (the scorecard replaces them);
- z3-solver (the Hao baseline is dropped);
- langgraph (see §2.10).
