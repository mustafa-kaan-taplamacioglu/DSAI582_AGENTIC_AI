# Updates — DSAI 582 Agentic AI (final project: Medivade)
_Where this project stands. CLAUDE.md holds how it works._

## Now
- **The paper's Results section is written and compiles** (`431062a`).
  - Build: `uv run medivade paper` writes `paper/generated/` from `report.json`; then
    `cd paper && tectonic -X compile main.tex`. tectonic 0.17.0 was installed via Homebrew,
    with Kaan's yes.
  - Every result number in the prose is a `\res{key}` macro; `test_latex.py` checks this and
    that regeneration is byte-identical.
  - The author block stays empty for now (Kaan, 2026-10-19).
  - A second verifier pass on the fixes (`44e042d..431062a`) was running at the time of
    writing.
- **The evaluation is frozen:** `prereg.md`, approved by Kaan on 2026-10-19, at the commit
  tagged `eval-v1` (`8ee93e2`). The test budget is $18 (`budget.test.toml`, ledger
  `runs/spend/test-v1.jsonl`).
- **The test results are in** (`0030d72`, `runs/results/test-v1/report.md`; all runs of
  prereg.md on 2026-10-19; $11.24 of $18).
  - **Primary:** P 185/200 against S 188/200, a difference of -1.5% (95% CI -6.7% to +3.6%),
    McNemar p = 0.69. Runs 1–2 agree: P 92.0% and 90.5%, S 91.0% and 91.0%.
  - **Ablations and baselines (Holm):** P beats P − feedback (+23.0%), P − solver (+56.5%),
    NoTools (+73.0%) and R (+41.5%), all at Holm p < 0.001. P against P − plan: +4.0%
    (-0.1% to +8.4%), Holm p = 0.15. R-gold, given the true slots, scores 200/200.
  - **By kind:** P leads on negotiation (15/15 against S's 10/15). S leads on bundles (15 to
    12) and compounds (14 to 11).
  - **Failure stages:** P's 15 misses are mostly pathway (8) and gave up (5). S's 12 are
    mostly action labels (10).
  - **Unseen phrasings:** P 93/92, S 96/92, R 65/37 (seen/unseen).
  - **Faithfulness:** P 1.00 against S 0.85.
  - **Cost of 200 tasks:** P $0.97, S $1.20.
  - **Health-blind:** P and S keep action and terms on 20/20 with the note, and the envelope
    never moves. NoTools gets 8/20 with the note against a noise floor of 10/20.
  - **Deviations in prereg.md:** R's crash and fix; the HTTP 429 resume; the commit the
    health-blind runs ran from.
- **Analysis code, written before any test result was read:**
  - `stats/inference.py` (EV-6);
  - `evaluation/taxonomy.py` (EV-7);
  - `groundtruth/healthblind.py` (EV-8);
  - `evaluation/report.py` with `medivade report` (writes report.json and report.md).
- **Medivade v2, rubric-first since 2026-10-18.** `intent/` (A2), `spec/` v2 and `plan/` v2 are
  the source of truth. W1 = 2026-10-19; W10 ends 2026-12-27. Work is weeks ahead of the plan.
- **All eight rows of spec §2.7 run, the replay viewer works, and the task set has two new hard
  kinds** (492 tests, mypy strict and ruff green). Nothing is
  half-done.
- **Tasks (2026-10-19):**
  - **Test:** 40 easy, 70 medium, 90 hard. The six hard kinds are conflict, decline, red flag,
    bundle, compound and negotiation, 15 of each.
  - **Dev:** 22 tasks.
  - **Pilot:** 20 tasks.
  - **The kinds** are defined in `plan/difficulty-pilot.md` and spec §2.6.
- **Dev results at the frozen code** (22 tasks, single runs, 2026-10-19; the `dev-*` runs
  committed in `2424148`):

  | Row | Success | Run |
  |---|---|---|
  | P − plan | 21/22 | `dev-pplan-4` |
  | R-gold | 21/22 | `dev-r-gold-3` |
  | S | 20/22 | `dev-s-3` |
  | P | 19/22 | `dev-p-7` |
  | R | 18/22 | `dev-r-3` |
  | P − feedback | 15/22 | `dev-pfeedback-4` |
  | P − solver | 10/22 | `dev-psolver-3` |
  | NoTools | 6/22 | `dev-notools-2` |

- **P's three dev misses are known failure modes, left untuned** (equal tuning was spent):
  - Intake writes an unknown choice twice and gives up (dev-007);
  - the Planner uses its 8 turns without a report (dev-020);
  - the Planner never adds an in-house refusal the patient repeats (dev-021).
- **Spend:** $2.93 of the $15 dev budget (`runs/spend/dev-w3-w5.jsonl`). Test: $0 of $18.
- **Difficulty pilot (20 tasks), with equal tuning (one action-label step each):**
  - **P:** 20/20 (`pilot-p-2`).
  - **S:** 15/20 (`pilot-s-2`; compound 8, negotiation 7).
  - **R-gold:** 18/20.
  - **S's misses:** three submit a plan the patient just countered; two label an accepted
    plan as a counter-offer.
- **On dev, the ablations separate and P against S does not.** The pilot kinds separate P from
  S. P − feedback fails exactly the conflict
  and counter tasks, P − solver fails on cost, NoTools on arithmetic. P against S is one task
  apart, which may be noise.
- **Waiting on Kaan:**
  - the clinical and Turkish wording review (`data/catalog/*.toml`, `data/tasks/phrases.toml`);
  - `/security-review` on `8e827fc` and `fcd33f2`, to confirm they fix what the commit reviews
    flagged (only the titles reached the session);
  - a look at the replay viewer (`uv run medivade app`): the look is his to judge;

## Next (W7)
- **Stopped at (2026-10-19, Kaan paused):**
  - §III–V and Fig. 1 are in the working tree, not committed:
    - `paper/sections/problem.tex`, `method.tex`, `setup.tex`;
    - `paper/figures/architecture.tex`, `paper/refs.bib`, the `paper/main.tex` edits.
  - They compile with BibTeX, and `test_latex.py` passes.
  - Two fresh verifiers were running, so their reports may be lost with the session:
    1. on `44e042d..431062a`;
    2. on §III–V, against the claims list (`$CLAUDE_JOB_DIR/tmp/claims.md`).
  - If they are lost, re-run the §III–V check, then commit.
  - **Verifier 1 reported** (on `44e042d..431062a`). To fix on resume:
    1. **"Viol."** (`results.tex` caption and prose) is still worded wrongly. Runs that stopped
       without submitting are **not** counted (`scoring.py:152`, `report.py:129`). Planned
       tasks with no outcome are P 4, P−plan 9, P−solver 20, R 20. Correct wording: "the share
       whose submitted decision had no plan or a plan breaking a hard constraint; runs that
       stopped without a decision are not counted". The earlier log entry describes this the
       same wrong way.
    2. **"Of P−feedback's 61, 24 gave up" is false.** 23 of the 24 submitted an escalation.
       That stage also covers "declined or escalated a case that needed a plan"
       (`taxonomy.py:14-15`), so the stage's name in the caption must say so too.
    3. **The `loop.py` docstring's equality with `memory.revisions` fails** on four more
       scripted graph paths (`tmp/verifier2/scripts/mismatch.py`):
       - a no-plan report followed by a second plan step;
       - a comply step skipped by `unless infeasible`;
       - an offer made by Intake's ask agent, which has no refuse hook;
       - two no-plan rounds.

       No reported number changes: the 1,200-trace replay still shows 0 mismatches. Narrow
       the docstring claim, or define the reading without reference to the log.
    4. **Minor:**
       - "Faithful" also accepts numbers from the request;
       - "Pref." pools preferences rather than counting per task;
       - two result claims are in words with no `\res` key;
       - the NoTools noise-floor sentence and "about as many" interpret;
       - the `TYPED` scan does not catch numbers such as "85 times" or "0.690".
- [ ] **The paper's remaining sections:**
  - abstract, introduction;
  - related work (re-open each citation in `paper/litsearch.md`);
  - discussion:
    - error stages;
    - P's action label is set by code (`system.py:569-574`), S's by the model, which fits S's
      10 action-label failures;
    - a translated case-study trace;
    - threats to validity;
    - ethics;
  - reproducibility, conclusion;
  - the PA-1 checklist script.
- [ ] **AS-7, second half:** live mode and the human review queue.
- [ ] **For Kaan to decide:** whether to build graph re-planning by the Orchestrator after
  feedback. Plan v2 lists it; it is not built, and the paper says so.
- [ ] **W9–W10:** rehearse 3 live cases; a final fresh verifier against plan v2 and
  `docs/rubric.md`.
- [x] `docs/rubric.md` (PA-3), `28c017b`.

## Open questions
- **For the instructor (Kaan asks):** the demo date; the IEEE page limit; is a self-built
  synthetic task set acceptable?
- **Spec v2 §2.10:** a plain-Python dispatcher instead of LangGraph (built that way). Kaan may
  overrule.
- **Test-run budget:** about $0.004–0.005 per task-run on dev. The earlier $18 estimate is high.
- **Repo backup:** there is no remote. An external disk, or a private remote with Kaan's yes.
- **FACTCHECK:** whether the TDB 2026 tariff is a binding minimum stays open. No rubric line
  depends on it.

## Maybe for CLAUDE.md
- **Rubric line:** "Every planned item names its rubric line and its evidence; anything else is
  stretch." This needs Kaan's yes.
- **Checks:** `uv run pytest`, `uv run mypy --strict src tests`, `uv run ruff check .`.
- **Tasks:** `uv run medivade tasks generate` (writes `data/tasks/`).
- **Runs:**
  - `uv run --env-file .env medivade run --row P|P-plan|P-feedback|P-solver|S|NoTools --split dev --budget budget.approved.toml --out runs/<name>`;
  - `--row R` and `--row R-gold` need no budget or key;
  - then `uv run medivade score runs/<name>`.
- **Rules:** `uv run medivade rules validate`.
- **Replay viewer:** `uv run medivade app` (localhost only, no usage statistics, from any
  folder); `streamlit run` from the repo root reads the same settings from `.streamlit/`.

---

## Log

### 2026-10-19 — The paper's Results section
**Did**
- **Loop statistics from the traces** (`evaluation/loop.py`), now in `report.json`: rounds,
  revisions by trigger, signals at a stop, and distinct emitted graphs. These are descriptive
  and not in `prereg.md`.
- **`medivade paper`** writes the tables, figures (pgfplots) and number macros.
- **`paper/main.tex` and `sections/results.tex`.**
- **Checks:**
  - every value already in `report.json` is unchanged;
  - mutants are killed;
  - all 1,200 P-row test traces were replayed through the dispatcher: the reading equals its
    revision log, less the entries for round 0 and second entries for a round.

**Didn't work**
- **My first reading of the loop** claimed plain equality with `memory.revisions`. A verifier
  found five real traces where it fails (graphs that run comply before plan), plus two
  reading bugs: a plan made and reported in one reply, and a graph that plans twice, which
  crashed the report. Fixed in `44e042d`.
- **"Viol."** (pre-registered) counts a task with no submitted plan as a violation. The prose
  first said "plan breaks a constraint". Fixed in the wording; the numbers are unchanged.

**Follow-up (not fixed: frozen code)**
- `scoring.py:129` counts any `patient_ask` with an `offer_plan_id` key as an offer, even when
  it is null.
- One such call exists, in `test-p-r2/test-144`, and none in any run 0, so no reported number
  is affected.

### 2026-10-19 — Test results
**Did** Ran every run of prereg.md and wrote the results with `medivade report` (`0030d72`).
- **Primary:** P and S do not differ (p = 0.69).
- **Ablations:** each one P beats is a large margin: feedback +23%, solver +56.5%, tools +73%.
- **Elsewhere:** see Now.
- **Cleanup:** the frozen worktrees were removed after the runs.

### 2026-10-19 — Test runs started; the analysis code written first
**Did**
- **Runs:** the prereg test runs from frozen worktrees; R and R-gold finished.
- **Analysis code**, all checked on dev and pilot before any test result was read:
  - the statistics (Newcombe checked by coverage simulation; its 1998 worked example is
    unchecked);
  - the error-stage rule: 18 of 18 hand diagnoses agree, three of my labels corrected from
    the traces;
  - the health-blind cases (each template's first two easy test tasks, plus a note the
    treatment does not depend on);
  - `medivade report`: it reproduces the dev counts.

**Didn't work**
- **Six LLM rows in parallel** hit the provider's 500k input-tokens-a-minute limit (HTTP 429).
  At most three rows at once, one of them S, stays under it.
- **R crashed on an unseen-phrasing bundle:** a refused tool call it read as a pathway. Fixed
  as a deviation.

### 2026-10-19 — Pre-registration and the `eval-v1` freeze
**Did**
- **A final dev sweep** of all eight rows on the 22 dev tasks at the frozen code
  (`2424148`).
- **The test cost estimate:** $11.86 from per-task, per-difficulty costs on dev and the
  pilot; $18 approved with about 50% margin.
- **`prereg.md`, approved:**
  - the frozen code, model and task hash;
  - P and S run 3 times;
  - the primary test: exact McNemar of P against S on run 0, plus a Holm family of 7;
  - Wilson and Newcombe intervals;
  - the error stages and the health-blind check;
  - disclosure of the tuning on dev and the pilot, and of the amended pilot rule.
- **Tagged `eval-v1`.**

### 2026-10-19 — Difficulty pilot: compound and negotiation kept
**Did**
- **Two hard kinds** (`plan/difficulty-pilot.md`, approved):
  - **compound:** a bundle, a modifier, a budget conflict and an unstated preference in one
    request;
  - **negotiation:** two payment preferences the patient keeps back
    (`Truth.reactive`: asked, it says "I'll tell you once I see a plan"; each surfaces in one
    counter).
- **A 20-task pilot split.** P, S and R-gold ran on it.
- **Kaan kept both kinds.** The test composition and two dev tasks follow (`8181f7f`); dev's
  first 20 tasks are byte-identical.

**Why** Dev sat at the ceiling for P, P − plan and S.
- **Negotiation was first thought weak against S:** on dev-016, S asked early and needed one
  counter.
- **The pilot showed otherwise:** S negotiates well but labels the result as a counter-offer.

**Bugs found**
- **P's action label ignored preferences learned after Intake.** 4 pilot compound cases had
  the oracle's plan but were submitted as offers. Fixed in `eea2a70`.
- **`medivade score` did not know pilot tasks.** Fixed in `580ec95`.

**Decisions**
- **Kaan amended the pre-set keep rule after the results** (S 4–8 of 10). Negotiation (S
  1/10) is kept. This must be stated in prereg and the paper.
- **Equal tuning (Kaan):** S got one prompt line on offer against counter-offer (`27169fb`),
  matching P's label fix. S went from 9/20 to 15/20 on the pilot; negotiation went from 1 to
  7, which the pre-set rule would also keep.
- **Negotiation never hides a treatment choice:** a late choice would need the pathway
  rebuilt, which P cannot do (re-planning is optional, not built).

### 2026-10-18 — W5: step records in the trace (Kaan's choice A)
**Did**
- **The trace records each graph step:** the dispatcher writes `{"kind": "step", "id",
  "type", "ran"}` when it reaches a step. A step that runs gets its line before it runs.
  Older traces still read; the viewer then labels its colours as an inference.
- **The four P rows ran again on dev** (`dev-p-6`, `dev-pplan-3`, `dev-pfeedback-3`,
  `dev-psolver-2`, $0.36). All 80 traces hold step records.

**Why** The inference painted an ask step that ran grey (3 dev cases). It could also paint a
skipped step green: an escalation after no plan, or a repeated step type. Kaan chose the fix
that removes the class over a patch.

**Didn't work** A scan for unconditional decline or escalate steps first seemed to find one.
The print had shown `when` but not `unless`; all orchestrator graphs on disk carry the
condition.

### 2026-10-18 — W5: the replay viewer (AS-7, first half)
**Did**
- **`replay.py`** turns a trace into a view: who made each step, the graph, the steps that ran,
  the feedback loop and the plans made.
- **`ui/app.py`** shows it in four tabs: plan graph, steps, feedback loop, decision.
- **Tests:** AppTest covers the page; scripted runs cover the model; all 320 traces on disk read
  without error.

**Decisions**
- **Kaan accepted the three readings of the new rows (2026-10-18):**
  - P − feedback cuts all three signals;
  - P − solver uses `plan_propose`;
  - NoTools has no tool at all and gets the whole catalog; the harness rebuilds its pathway
    object.
- **No usage statistics:** Streamlit sends them by default. `.streamlit/config.toml` turns them
  off, keeps the server on localhost and hides "Deploy".
  - A headless Chrome check (DevTools protocol, `websockets` already installed) saw all
    ~138 requests of the page go to localhost.
  - The Claude-in-Chrome extension was not connected.

**The verifier's findings, fixed in `2d88b48`:**
- the NoTools feedback tab said "no plan" when there was one;
- model markdown could load an outside image;
- a DOT string could break;
- the settings held only from the repo root.

**Didn't work**
- **Chrome's `--screenshot` flag** captured only the loading skeleton: virtual time does not
  wait for the websocket. The DevTools protocol works.
- **Streamlit 1.66's DOM:** a tab is `[data-testid="stTab"]`; JS `.click()` does not switch it,
  but a real mouse event does.
- **Restarts:** the server keeps imported modules, so a change to `replay.py` needs one.

### 2026-10-18 — W5: the rows NoTools, P − feedback and P − solver
**Did**
- **New rows:**
  - **NoTools** (`baselines/notools.py`): one LLM call with the catalog, rule values and
    envelope in the prompt (`tables.py`), no tool;
  - **P − feedback** and **P − solver** (`MultiAgent(feedback=False | solver=False)`);
  - the tool `plan_propose`.
- **Wiring:**
  - `medivade run --row` takes all eight rows;
  - each arm declares its tools, and the runner builds its toolbox with them.
- **Every row is on dev**, with P rerun under the current code.

**Bugs found and fixed:**
- **`Toolbox.specs(())` returned every tool** (`d9b3e24`). Every P run before it showed the
  orchestrator the nine tool schemas. The old P traces `dev-p-1` to `dev-p-4` no longer
  replay at HEAD; `dev-p-5` is current.
- **The checker crashed on a choice the treatment lacks** (`f698042`), which NoTools'
  first smoke run hit.
- **Scoring counted two different `plan_propose` offers as a repeat** (`ffac9ad`).
- **The fresh-context verifier's findings:**
  - P − feedback re-planned when the graph repeated a plan step (`c64e7cf`). It also had a
    self-contradicting prompt: on dev it asked about priority after a core.
  - `plan_propose` had unbounded months: an Overflow stopped the batch, or the schedule
    loop hung (`002b013`).
  - Row S could call `plan_propose`, which it was never shown (`157fc7b`).

**Didn't work** A mutant test with 10⁹ months hung pytest instead of failing. The test now
proposes the bound + 1.

**Follow-ups, not done:**
- The import contract scans packages only. Top-level modules that arms import (`session`,
  `plans`, `products`, `tables`) are not scanned.
- `PlanReport.conflict` still says "the core plan_solve reported", which P − solver also sees.
- The core → relax step inside the Planner is not logged as a `Revision`. The W6 figure
  "revisions by trigger" needs it.
- The plan step's round limit now also caps P at 4 rounds when a graph repeats plan steps.
  This only changes behaviour beyond round 4.

**Stopped at** All rows done and on dev; the Streamlit replay is next.

### 2026-10-18 — W4: P (fixed pipeline, then orchestrator), hardened by live dev runs
**Did**
- **`agents/memory.py`:** per-agent read and write rules (AS-2). Only Clinical reads the health
  note; Credit reads nothing.
- **`agents/graph.py`:** a schema-checked task graph (AS-1) and `FIXED`.
- **`agents/system.py`:**
  - LLM agents (Intake, Clinical, Planner, Explainer), each with a tool allow-list and a report
    tool; Credit and Compliance are code;
  - Clinical and Credit run in parallel;
  - the feedback loop is code, with a revision log, 4 rounds and a futility stop;
  - the Explainer's numbers are checked and rewritten once (AS-5).
- **`agents/orchestrator.py`:** sees the request and whether a note exists, never the note. An
  invalid graph gets one retry carrying the error, then the run ends as `gave_up`.

**Why the code guards exist.** Each dev run showed one failure; each was fixed in the harness,
not by prompt tuning:
- the Planner offered before Compliance (now refused);
- a graph without decline kept planning a declined applicant;
- a graph without plan escalated an eligible case;
- a graph skipping Clinical would miss a red flag;
- the Explainer invented a credit reason;
- Intake invented a "choice" (now corrected once against the catalog);
- the action label followed the Planner's word, not the plan.

**Security** The commit review flagged a DoS in `agents/system.py`. `comply()` spun forever when
a guard ended the case under a graph with comply but no plan. Fixed in `fcd33f2`: a bounded
loop, an exit on action, and a schema check. The tests hung before the fix.

**Stopped at** W4 core done; W5 next.

### Earlier (W1–W3, 2026-10-18)
- **Built:**
  - finance, with Regulation 29363 Ek-1 reproduced to the kuruş;
  - the CP-SAT solver: assumption literals, a minimal core by deletion, softened relaxation;
  - the catalog (10 templates, 33 prices, TDB 2026 for dental);
  - the oracle and the brute-force check;
  - the rule-based simulator and the seeded generator (20 dev + 200 test);
  - the plan builder and the 8 tools + `submit`;
  - traces with offline replay;
  - the checker with its own fraction arithmetic (39 mutants);
  - the scoring rule.
- **Kaan's decisions:**
  - rubric-first v2 (2026-10-18);
  - a relaxed preference is softened, not dropped;
  - the simulator is rule-based;
  - bundles stay;
  - harder tasks A+B: hidden priority, two missing slots, varied amounts, distractors. These
    did not move dev scores.
- **Claude's decisions (flag if wrong):**
  - medicines are paid by card only;
  - the oracle's order is red flag, then decline, then the solver;
  - `pathway.build` is unpriced and `price.quote` prices it;
  - `credit_assess` takes no arguments;
  - `catalog_search` was not tuned on the test's unseen phrasings (leakage). It finds 59/100
    unseen against 115/120 seen: a threat to validity for the paper.
- **Bugs worth remembering:**
  - linked loans were once priced without KKDF and BSMV;
  - the last instalment carries kuruş rounding, hence `rounding_margin_kurus`;
  - CP-SAT's assumption core is not minimal;
  - the MONTHLY_CAP bypass through deferred months, fixed in `8e827fc`.
- **Security fixes,** each from a review whose title alone reached the session: `c3ada57` (Pi
  proxy), `d2a7307` (`rules.check` fail-open), `8e827fc`, `fcd33f2`.
- **Working habits:**
  - **The gate** is `$CLAUDE_JOB_DIR/tmp/check.sh` (pytest, mypy, ruff check, ruff format);
    recreate it if it is gone.
  - **Check a test before trusting it:** see every new check fail on a mutant.
  - **Mutant tooling:**
    - rerun mutants after `ruff format`, which shifts anchors;
    - delete `__pycache__` after each restore (a stale `.pyc` gave a false red);
    - mutate the source, not a line the variable's domain already bounds (equivalent mutant).
  - **Measure numbers with the solver;** hand computations were wrong twice.
  - **Shell and test tooling:**
    - macOS `sed` has no `\b`;
    - tests cannot import each other, so shared helpers live in `tests/support/`;
    - a test thread that may spin must be a daemon.
  - **Read a file again before writing it** after a scripted edit.
- **Environment:**
  - under `uv run --env-file .env`, the shell's variables win; the shell exports
    `OPENAI_API_KEY`, but not `ANTHROPIC_API_KEY`;
  - Haiku 5.5 rejects temperature, top_p and top_k, and runs with thinking disabled;
  - use a workspace-scoped Anthropic key.

### Earlier (2026-10-12 to 2026-10-18, v1 era)
- **Artifacts:**
  - v1 intent A1, spec v1 (`70ce11b`) and plan v1 (`398c82e`), superseded by v2;
  - the proposal decks and the feasibility report, which stay untouched.
- **Fact-check** (`data/rules/FACTCHECK.md`):
  - BDDK 11152 bands bind finance companies;
  - the card health cap is 9 months (BDDK 8198);
  - after RG 33401 the in-house maximum stays 12 months, by Kaan's choice;
  - medicines count as health products;
  - KKDF and BSMV come from secondary sources only.
- **bddk.org.tr** omits its intermediate certificate: fetch GlobalSign's intermediate and verify
  it. Never `-k`.
- **Dropped:** Ollama Cloud, Kimi, Mistral Small 4, a local 9B model, pyyaml. Pi 1.3.0 is frozen;
  run it with `PI_TELEMETRY=0` and `PI_OFFLINE=1`.
- **Literature** (`paper/litsearch.md`): the gap is PARTLY CONFIRMED. Do not cite Kim et al.'s
  "17.2×".
