# Updates — DSAI 582 Agentic AI (final project: Medivade)
_Where this project stands. CLAUDE.md holds how it works._

## Now
- **Medivade v2, rubric-first since 2026-10-18.** `intent/` (A2), `spec/` v2 and `plan/` v2 are
  the source of truth. W1 = 2026-10-19; W10 ends 2026-12-27. Work is weeks ahead of the plan.
- **All eight rows of spec §2.7 run, the replay viewer works, and the task set has two new hard
  kinds** (last commit `b6b5795`; 492 tests, mypy strict and ruff green). Nothing is
  half-done.
- **Tasks (2026-10-19):**
  - **Test:** 40 easy, 70 medium, 90 hard. The six hard kinds are conflict, decline, red flag,
    bundle, compound and negotiation, 15 of each.
  - **Dev:** 22 tasks.
  - **Pilot:** 20 tasks.
  - **The kinds** are defined in `plan/difficulty-pilot.md` and spec §2.6.
- **Dev results** (20 dev tasks, Haiku 5.5, 2026-10-18). The four P rows ran on the latest
  code, with step records:

  | Row | Success | Faithful | Dev cost | Run |
  |---|---|---|---|---|
  | P | 19/20 | 19/19 | $0.072 | `dev-p-6` (`dev-p-5`: 20/20) |
  | P − plan | 20/20 | 20/20 | $0.073 | `dev-pplan-3` |
  | P − feedback | 16/20 | 20/20 | $0.061 | `dev-pfeedback-3` |
  | P − solver | 10/20 | 19/19 | $0.151 | `dev-psolver-2` |
  | S | 19/20 | 16/20 | $0.099 | `dev-s-2` |
  | NoTools | 7/20 | 1/20 | $0.079 | `dev-notools-1` |
  | R | 18/20 | 20/20 | $0 | `dev-r-2` |
  | R-gold | 20/20 | 20/20 | $0 | `dev-r-gold-2` |

  NoTools' faithfulness is low by construction: its numbers come from no tool. P lost dev-011
  in `dev-p-6` to Intake writing a preference into `choices` twice: run-to-run variance.
- **Spend:** $2.04 of the $15 dev budget (`runs/spend/dev-w3-w5.jsonl`).
- **Difficulty pilot (20 tasks):**
  - **S:** 9/20 (compound 8, negotiation 1).
  - **P:** 20/20 after fixing its action label (`eea2a70`).
  - **R-gold:** 18/20.
  - **Where S fails:** most of its negotiation misses submit the right plan as a counter-offer.
- **On dev, the ablations separate and P against S does not.** The pilot kinds separate P from
  S. P − feedback fails exactly the conflict
  and counter tasks, P − solver fails on cost, NoTools on arithmetic. P against S is one task
  apart, which may be noise.
- **Waiting on Kaan:**
  - the clinical and Turkish wording review (`data/catalog/*.toml`, `data/tasks/phrases.toml`);
  - `/security-review` on `8e827fc` and `fcd33f2`, to confirm they fix what the commit reviews
    flagged (only the titles reached the session);
  - a look at the replay viewer (`uv run medivade app`): the look is his to judge;

## Next (W5)
- [ ] **Equal tuning for S** (Open questions): Kaan decides before prereg.
- [ ] **Before any test run:** `prereg.md`, the git tag `eval-v1`, and Kaan's approval of the
  test budget. `medivade run --split test` refuses without the first two.
  - The prereg states that the pilot's keep rule was amended after the results.
  - Dev results for the two new dev tasks (`dev-020`, `dev-021`) do not exist yet for any row.
- [ ] **AS-7, second half:** live mode (run a case from the viewer) and the human review queue
  for escalations; a toggle lets a human answer the patient's questions.
- [ ] **Optional (spec says "may"):** re-planning after feedback. It needs continuation graphs
  that do not start from intake. A treatment choice revealed late would need it, and that is
  why negotiation keeps choices out.

## Open questions
- **Equal tuning for S (EV-4):** P was fixed after the pilot (`eea2a70`, a harness bug). S's main
  pilot failure, labelling a negotiated offer as a counter-offer, is prompt-level and untuned.
  - Options: one clarifying line in S's prompt, tuned on the pilot, then rerun S on it (about
    $0.21); or leave S as it is and say so in the paper.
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
