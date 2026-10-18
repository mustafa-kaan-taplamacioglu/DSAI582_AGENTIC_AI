# Updates — DSAI 582 Agentic AI (final project: Medivade)
_Where this project stands. CLAUDE.md holds how it works._

## Now
- **Medivade v2, rubric-first since 2026-10-18.** `intent/` (A2), `spec/` v2 and `plan/` v2 are
  the source of truth. W1 = 2026-10-19; W10 ends 2026-12-27. Work is ahead of the calendar.
- **W1, W2 and the W3 core are built** (last commit `4dd1058`; 378 tests, mypy strict and ruff
  green). W3 added:
  - the plan builder (`plans.py`) and fail-closed date checks in `rules.check`;
  - the 8 typed tools + `submit` (`tools/toolbox.py`) with provenance IDs;
  - JSONL traces, offline replay, the runner;
  - rows S (ReAct, Haiku), R and R-gold (rules, no LLM);
  - the independent checker (EV-3) and the scoring rule (EV-5);
  - `medivade run` / `medivade score`.
- **W4 core is built:**
  - row P-plan is P's fixed pipeline;
  - row P adds the orchestrator, which emits a graph per case. Its dev runs gave 8–9 distinct
    final graphs; invalid graphs get one retry.
  - Guards in code: a health note is always read by Clinical; credit is always assessed; a red
    flag or a decline ends the case; every other case gets planned; offer versus counter-offer
    follows the plan.
- **Dev results** (harder tasks, 2026-10-18):

  | Row | Success | Faithful | Dev cost |
  |---|---|---|---|
  | **P** | **20/20** | **20/20** | $0.0777 |
  | P-plan | 20/20 | 20/20 | $0.0719 |
  | S | 19/20 | 16/20 | $0.0994 |
  | R | 18/20 | 20/20 | $0 |
  | R-gold | 20/20 | 20/20 | $0 |

  - **Spend:** $0.66 of the $15 dev budget.
  - **Noise:** 20 dev tasks are few, so P against S is one task apart. Difficulty is revisited
    at W5 (Kaan).
- **Waiting on Kaan:**
  - the clinical and Turkish wording review (`data/catalog/*.toml`, `data/tasks/phrases.toml`);
  - `/security-review` on `8e827fc` and `fcd33f2`. Each fixes what a commit review flagged
    (a MONTHLY_CAP bypass; an unbounded feedback loop). Only the titles reached the session.

## Next
- [x] **W4, P's fixed pipeline** (P-plan), with the feedback triggers and the explainer.
- [x] **W4, P's orchestrator** (AS-1): a per-case graph, one retry, then gave_up.
- [ ] **Re-planning after feedback** (the spec says "may"): not built. It needs continuation
  graphs that do not start from intake.
- [ ] **W5:**
  - NoTools, P − feedback and P − solver;
  - the Streamlit replay;
  - the difficulty decision;
  - `prereg.md` and the `eval-v1` tag;
  - the test-run budget.
- [ ] **NoTools and the ablations** (W5), Streamlit replay (W5).
- [ ] **W5: difficulty again.** If P and S still tie near the ceiling, the strongest lever
  offered is multi-round negotiation: the patient reveals hidden flexibility only in a counter.

## Open questions
- **For the instructor (Kaan asks):** the demo date; the IEEE page limit; is a self-built
  synthetic task set acceptable?
- **Spec v2 §2.10:** a plain-Python dispatcher instead of LangGraph. Kaan may overrule.
- **Test-run budget:** about $18 estimated; dev cost so far suggests less ($0.005 per S task).
  Kaan approves it at W5.
- **Repo backup:** there is no remote. Options are an external disk, or a private remote, which
  needs Kaan's yes.
- **FACTCHECK:** whether the TDB 2026 tariff is a binding minimum stays open; no rubric line
  depends on it.

## Maybe for CLAUDE.md
- **Rubric line:** "Every planned item names its rubric line and its evidence; anything else is
  stretch." This needs Kaan's yes.
- **Checks:** `uv run pytest`, `uv run mypy --strict src tests`, `uv run ruff check .`.
- **Tasks:** `uv run medivade tasks generate` (writes `data/tasks/`).
- **Runs:**
  - `uv run --env-file .env medivade run --row S --split dev --budget budget.approved.toml --out runs/<name>`;
  - `--row R` and `--row R-gold` need no budget;
  - then `uv run medivade score runs/<name>`.
- **Rules:** `uv run medivade rules validate`.
- **Deck builders:**
  - `python3 proposals/build_pdf.py`;
  - `build_quant_pdf.py`;
  - `build_medivade_report.py`.

---

## Log

### 2026-10-18 — W4: P's orchestrator; guards from live dev runs; a second security fix
**Did**
- **The orchestrator** (`agents/orchestrator.py`):
  - it sees the request and whether a note exists, never the note;
  - the `emit_graph` schema lists the allowed step types and conditions;
  - an invalid graph gets one retry carrying the error, then the run ends as gave_up.
- **Each dev run of P showed one new failure, each fixed in code (harness), not by prompt
  tuning:**
  - a pathway the code could not build crashed the batch: it now ends as gave_up;
  - a graph without decline kept planning for a declined applicant;
  - a graph without plan escalated an eligible case;
  - the Explainer invented a credit reason for an escalation;
  - Intake invented a "choice": it now gets one correction against the catalog;
  - the action label followed the Planner's word instead of the plan.

**Security**
- **The commit review flagged a DoS in `agents/system.py`.** `comply()` looped forever when a
  guard ended the case and the graph had comply without plan. Fixed in `fcd33f2`: the loop is
  bounded, it exits when the case has an action, and the schema refuses comply without plan. The
  tests hung before the fix.

**Stopped at** W4 core done; re-planning after feedback is not built; W5 is next.

### 2026-10-18 — W4 started: P's fixed pipeline (P-plan)
**Did**
- **Memory:** `agents/memory.py`, with per-agent read and write rules (AS-2). Only Clinical
  reads the health note; Credit reads nothing.
- **Graph:** `agents/graph.py`, a schema-checked task graph (AS-1), plus `FIXED`.
- **System:** `agents/system.py`:
  - LLM agents (Intake, Clinical, Planner, Explainer), each with a tool allow-list and a report
    tool;
  - code agents (Credit, Compliance);
  - Clinical and Credit run in parallel;
  - the feedback loop is code, with a revision log, 4 rounds and a futility stop;
  - the Explainer's numbers are checked and rewritten once (AS-5);
  - an agent that gives up ends its run as `gave_up` instead of crashing the batch.
- **Moved out of groundtruth/evaluation so arms can import them:** `patient.py`, `world.py`,
  `case.py`, `faithfulness.py`.

**Bug seen live** dev-014: the Planner offered its plan itself, before Compliance, and ran out
of turns. Fixed by refusing Planner offers (the dispatcher offers after `rules.check`) and
raising agent turns to 8.

**Stopped at** P's orchestrator is next.

### 2026-10-18 — W3 core: tools, runner, S/R/R-gold, checker, scoring; bundles kept
**Did**
- **Bundles stay** (Kaan): two treatments of one vertical, 15 per kind in test.
- **The plan builder:** due days, in-house instalments starting with their phase, up-front
  segments with term 0.
- **The tool layer:** IDs give every amount its provenance; typed errors; `credit_assess` reads
  the form and takes no arguments.
- **Traces:** every LLM and tool call, raw responses kept. Replay reproduces the outcome and
  stops on divergence.
- **The checker** has its own fraction arithmetic and agrees with the system on all 187 oracle
  plans; 39 mutants.
- **Scoring:** 12 hand-made outcomes.
- **R-gold solves all dev tasks:** an end-to-end consistency test with no LLM.

**Found and fixed**
- **The commit security review flagged a bypass in `023e895`.** A plan could defer segments to
  later months and slip under MONTHLY_CAP. `8e827fc` fails closed on deferred and relabelled
  instalments.
- **A zero YMO printed as -0.00** (`e82de24`).

**Didn't do, on purpose**
- `catalog_search` was not tuned. It puts the right template first for 59/100 unseen test
  requests against 115/120 seen ones. Tuning it on that evidence would leak the test set.
  Report it as a threat to validity.

**Observed in the S traces**
- dev-002: S softened the wrong preference, then declined after the patient's counter instead
  of revising. This is the feedback-loop gap P should close.
- dev-001: the explanation rounded an amount ("yaklaşık 1.598 TL"), which is a faithfulness
  miss. 17/20 explanations were faithful.

**Difficulty, same day**
- **Kaan chose A+B:**
  - a hidden priority slot;
  - two missing slots in ask tasks;
  - amounts in four Turkish forms;
  - distractor sentences.
- **Measured afterwards:** no change on dev (S 19/20). Haiku reads word amounts, asks for both
  missing slots, and asks for the priority before softening.
- **Kaan's decision:** build P (W4) and revisit at W5.

**Stopped at** W3 core done; W4 (P) starts with the fixed pipeline.

### 2026-10-18 — W2 built: solver core, catalog, oracle, simulator, generator
**Did**
- Solver: preferences are assumption literals; `Infeasible.core` names the conflict.
- Catalog: 10 templates with modifiers, red flags and choices. Dental prices come from the
  TDB 2026 tariff (KDV-inclusive column, parsed from the PDF text); the rest are synthetic.
- `products.eligible`, the oracle, the simulator, and the generator with 220 committed tasks.
- Every piece was seen failing on mutants before it counted.

**Decided by Kaan**
- A relaxed preference is **softened, not dropped**. Dropping a 4,000 TL monthly budget gave a
  8,729 TL plan, and dropping a no-down-payment wish gave 63,500 TL cash. Softened, the plan is
  5,787 TL a month. Recorded in spec §2.1.
- The patient simulator is **structured and rule-based**, not an LLM: free, repeatable and the
  same for every arm. The validity threat goes in the paper.

**Decided by Claude (flag if wrong)**
- Medicines are paid by card only.
- The oracle's order: a red flag escalates, then a decline declines, then the solver.
- `pathway.build` returns an unpriced `CarePathway` and `price.quote` prices it, so health data
  and money never sit in one tool.

**Bugs found and fixed**
- **The linked loan was priced without KKDF and BSMV.** The solver saw 4,921 TL a month against
  a real 5,557 TL. Fixed in `f6e93a3`.
- **The last instalment absorbs every month's kuruş rounding:** up to 47 kuruş over the solver's
  bound (measured). A derived margin now makes `approx_peak_monthly_kurus` a true upper bound.

**Didn't work**
- **CP-SAT's `sufficient_assumptions_for_infeasibility` is not minimal.** It included a
  satisfiable finish day and an unrelated avoided product. The core is now shrunk by deletion.
- **Hand-computed expectations were wrong twice** (e.g. 6,460 TL instead of 5,787 TL). Measure
  with the solver before writing a number into a test.
- **An equivalent mutant survived:** `principal <= cap * choice` is also bounded by the
  variable's domain. Mutate the source (`_term_caps`) instead.
- **Formatting shifts mutant anchors.** Rerun the mutants after `ruff format`.

**Verifier findings (fixed in `eaed36b`)**
- 11 of 44 "ask" tasks left out only the due day, which nothing judges.
- Phrasing was tied to difficulty.
- Half the conflicts were on the finish day alone.

Now every ask task leaves out a budget. This is all-budget, not varied: the avoided product and
the choice rarely bind.

**Follow-up, not fixed** `amortisation_schedule` (W1) gives negative principal rows for
principals near 1 TL. Catalog amounts never get near that.

**Stopped at** W2 is complete apart from Kaan's review of the clinical content and wording.

### 2026-10-18 — v2 re-scope, W1 finished, first paid call
**Did**
- Kaan redirected the project to the rubric: "proje instructionlarını explainable bir şekilde
  implement edip projeden tam puan almaya odaklanmalıyız".
- Intent A2, spec v2 and plan v2 are in `1e4479b`.
- Rows: P, S, R, R-gold, NoTools, plus P − plan, P − feedback and P − solver, on Haiku 5.5.
  Tasks: 200 test + 20 dev.
- W1 was finished, then the Haiku spike was run (`6b972d0`) and the $15 dev budget was set
  (`646b56b`).

**Why** v1 had 60 requirements, 7 engines, Pi, hash freezes and primary-text legal checks.
That put the schedule at risk, which was the real threat to full marks. A Plan-agent critique
added:
- task graphs that differ per case;
- named memory, parallel steps and human-in-the-loop;
- fair baselines;
- n = 200;
- W4 de-risked by building P from the fixed pipeline first.

**Lessons, worth not repeating**
- **The security review fired twice:**
  - the Pi proxy was unauthenticated (CSRF / DNS rebinding); it now needs a token, a local
    Host header and JSON (`c3ada57`);
  - `rules.check` failed open on missing dates, phase order, understated instalments and
    unordered instalments (`d2a7307`).

  Only the review titles reached this session.
- **One commit went in with failing checks** (`3598d94`, amended). Since then every commit
  goes through a gate.
- **The gate** is `$CLAUDE_JOB_DIR/tmp/check.sh`, a scratch file. Recreate it if it is gone. It
  runs pytest, `mypy --strict src tests`, `ruff check .` and `ruff format --check src tests`,
  and exits non-zero on any failure.
- **A stale `.pyc` caused a false red.** A same-length mutant restored within one second left
  old bytecode in place, so a correct test failed. The mutation script now deletes
  `__pycache__` after each restore.
- **Write was rejected twice** because the file had changed since it was read; once, the
  re-scope commit went in without spec v2 and had to be amended. Read the file again before
  every Write that follows a scripted edit.
- **Under `uv run --env-file .env`, a variable already set in the shell wins over `.env`**
  (measured). Kaan's shell exports `OPENAI_API_KEY`. `ANTHROPIC_API_KEY` is not in the shell.
- **Haiku 5.5:** it rejects temperature, top_p and top_k (a 400, per its docs);
  `thinking: disabled` works, with 0 thinking tokens.
- **Anthropic keys:** use a workspace-scoped key. An organization-scoped one reaches the Admin
  API, and it needs an `anthropic-workspace-id` header that our client does not send.

**Stopped at** W1 is finished. W2 starts with the solver's preferences and infeasibility core.

### Earlier (2026-10-12 to 2026-10-18, v1 era)
- **Decks and report:** two proposal decks and the Medivade feasibility report. The old decks
  stay untouched, per Kaan.
- **v1 artifacts:** intent A1 (2026-10-17), spec v1 (`70ce11b`) and plan v1 (`398c82e`), all
  superseded by v2.
- **Fact-check** (`data/rules/FACTCHECK.md`):
  - BDDK 11152 bands bind finance companies too.
  - The card cap for health is 9 months (BDDK 8198). A "12 months, Decision 8261" claim is
    secondary-only and not in BDDK's list.
  - RG 33401 (15.10.2026) removed the retail 12-month cap. Kaan's decisions: the in-house
    maximum term stays at 12 months, and medicines count as health products (9 months on
    cards).
  - KKDF 15% and BSMV 10% are from secondary sources only.
  - Ek-1 reproduced: the unrounded root is 16.4872077%; the official 16.48698695% rounds its
    terms.
- **bddk.org.tr** omits its intermediate certificate. Fetch it with GlobalSign's intermediate
  from the leaf's AIA URL, verified against the system roots. Never `-k`.
- **Dropped options:**
  - Ollama Cloud lacked the models;
  - Kimi was too expensive;
  - Mistral Small 4 was too weak;
  - a local 9B model was too slow;
  - pyyaml was stale, so config is TOML.
- **Pi 1.3.0:**
  - install telemetry is on by default, so run it with `PI_TELEMETRY=0` and `PI_OFFLINE=1`;
  - MCP tools are named `mcp__<server>__<tool>`;
  - `--system-prompt` takes text (spec SA-8).

  Pi is frozen in v2.
- **Literature search** (`paper/litsearch.md`): the gap is PARTLY CONFIRMED. Do not cite Kim
  et al.'s "17.2×", which is not in the abstract.
