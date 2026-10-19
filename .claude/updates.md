# Updates — DSAI 582 Agentic AI (final project: Medivade)
_Where this project stands. CLAUDE.md holds how it works._

## Now
- **The project is in its final state** (2026-10-19). What remains is Kaan's (see Next).
- **The app** (`plan/app-final.md`):
  - start it in the repo root with `uv run --env-file .env medivade app`, at
    http://localhost:8501 (`uv run` from another folder fails to spawn `medivade`);
  - six pages: Overview, New case (write a request, talk to P as the patient), Sample cases,
    Results (from `report.json`), Replay, Review queue;
  - checked in a real headless Chrome through the DevTools protocol (`websockets`; no new
    dependency). That included one real New case run in which I typed the patient's replies:
    `custom-133416`, $0.0053. The live ledger holds $0.0167 in all: three traced runs, and 6
    calls at 13:33 local with no trace, most likely a run cut off when its server stopped
    (unverified);
  - `.claude/launch.json` is the Desktop app's preview config;
  - README has a seven-minute demo script.
- **The paper:**
  - complete: the abstract and §I–VIII, 9 pages;
  - every result number is a `\res` key;
  - every reference was checked;
  - the case study is `test-005`;
  - Fig. 1 is tagged by rubric line, with human review drawn;
  - success by vertical is in it;
  - the health-blind mutant test exists;
  - five fresh verifiers checked it, and their findings are fixed.
- **The evaluation is frozen** (`prereg.md`, tag `eval-v1`). P 185/200 against S 188/200
  (p = 0.69). The results are in `runs/results/test-v1/`.
- **Backup:**
  - the private repo https://github.com/mustafa-kaan-taplamacioglu/DSAI582_AGENTIC_AI;
  - the traces are the release asset `traces-2026-10-19`.
- **The two-page proposal** answers the brief's eight items in its order:
  `paper/proposal.tex`, built with `cd paper && tectonic -X compile proposal.tex`. It shares the
  paper's `\res` keys, figure and `refs.bib`; the prose scan in `test_latex.py` covers it.
- **Graph re-planning after feedback is not built** (Kaan, 2026-10-19). Spec §2.3, plan v2 and
  the paper say why, and that it may be needed.
- **Live budget:** $2 (`budget.live.toml`); about $0.02 spent.

## Next
- [ ] **Kaan:** restart a running app server once (Ctrl+C, start again): the page scripts moved
  from `ui/pages/` to `ui/screens/` (`3185a67`).
- [ ] **Kaan:** read `paper/proposal.pdf`; the section order follows the brief, so Problem
  Formulation is §VI.
- [ ] **Kaan:** a demo rehearsal following the README, in a browser. He has step-by-step
  instructions. He should report back any text lost while typing in the patient form, and any
  look he dislikes.
- [ ] **Kaan:** the clinical and wording review (`data/catalog/*.toml`,
  `data/tasks/phrases.toml`).
- [ ] **Kaan:** `/security-review` on `8e827fc` and `fcd33f2`.
- [ ] **Kaan:** instructor questions: the demo date, the page limit, synthetic tasks.
- [ ] **Kaan:** the author block in `paper/main.tex`.
- [ ] **Not needed for the rubric:** OpenAI or OpenRouter keys. They would only be for a second
  engine, which is not planned.
- [ ] **Unverified, small:**
  - ReAct's venue year and Holm's first name;
  - Newcombe against the 1998 worked example;
  - `scoring.py:129` counts a null `offer_plan_id` as an offer (no reported number changes);
  - P's explanation in `custom-133416` gives a confused reason for its counter-offer
    (frozen agent; a note only).
- [ ] **Left from verifier 7, not fixed:**
  - two written cases made in the same second share an ID (`custom-HHMMSS`); the traces get
    `-r0`/`-r1`, so nothing is overwritten;
  - a live run cut off by a server stop leaves spend in the ledger and no trace;
  - no test catches a broken 1 s refresh, Counter sent as Reject, a person-answered run being
    scored, an empty request accepted, or `plain()` dropped from the end-without-decision error
    (the app does all five right today);
  - the prose scan in `test_latex.py` cannot catch a bare integer typed as a result ("emitted
    48"); today every result number in the paper and the proposal is a `\res` key.

## Open questions
- **For the instructor (Kaan asks):** the demo date; the IEEE page limit; is a self-built
  synthetic task set acceptable?
- **Spec v2 §2.10:** a plain-Python dispatcher instead of LangGraph (built that way). Kaan may
  overrule.
- **Test-run budget:** about $0.004–0.005 per task-run on dev. The earlier $18 estimate is high.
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
- **The app:** `uv run medivade app` in the repo root (localhost only, no usage statistics); `streamlit run` from the repo root reads the same settings from `.streamlit/`.

---

## Log

### 2026-10-19 — The two-page proposal; the final app's verifier closed
**Did** `paper/proposal.tex`: an IEEE two-page proposal, one section per item of the brief.
Verifier 7's findings closed in `3185a67`, `966b074`, `c06f40b`, `374a632` and the docs commit:
the page folder renamed, `$` escaped in `plain()`, the gave-up reason shown and a late reply
not taken, `LiveRun`'s guard back in its constructor, a P-plan card, and tests that compare
every Results table and Overview card with `report.json` (8 page mutants now fail them).
**Why** A first visit to `/results` on a fresh server opened Streamlit's old page system,
because the scripts were in `ui/pages/`. AppTest had the same blind spot: `switch_page` ran
those pages without `app.py`.
**Didn't work** Fitting the proposal with all seven references and the figure; the four
statistics citations were dropped (the methods are named, and the paper cites them).
**Then** Verifier 8 checked the proposal and the fixes. The proposal claimed more than the paper
in five places (R-gold's caveat, "no language model writes a number", the counter-offer success
rule, "code rules out", the freeze's deviations); fixed in `1a682c6`, still two pages. App fixes
in `a847c58` (HumanPatient records giving up; LiveRun checks the case against its task; grey
"not significant" delta; `medivade app --help`), tests in `7d477e2` (charts, sidebar, `$` in the
chat; all 12 of its surviving mutants now fail). `medivade app` started in `/tmp` served HTTP 200
from the repo root on port 8662.

### 2026-10-19 — The final app, the backup, the finished paper
**Did**
- **The app:** six pages (`plan/app-final.md`). New case runs a written case through
  `run_case`, with a person as the patient.
- **Paper and docs:** a worktree fork fixed the final verifier's findings, merged in `72f092e`.
- **The backup:** a private GitHub repo, with the traces as a release asset.
- **`.claude/launch.json`:** for the Desktop app's preview.

**Why** Kaan found the app thin ("not like an app", translated) and asked for the final state.

**Didn't work**
- **The Claude in Chrome extension:** not connected, since it is signed in to another
  account.
- **Plain headless Chrome `--screenshot`:** captures Streamlit's loading skeleton.

What works: Chrome with `--remote-debugging-port`, driven over the DevTools protocol with
`websockets` (already installed), waiting in real time. The scripts are in
`$CLAUDE_JOB_DIR/tmp/cdp.py` and `cdp_chat.py`, which are not kept.

**Lessons**
- Streamlit's magic draws any bare expression in a page script, such as a string after an
  assignment; only docstrings (of the file, a function or a class) are skipped. `tests/ui/test_pages.py` now checks
  every page script with Streamlit's own `add_magic`.
- `$…$` in markdown renders as LaTeX.
- A fresh verifier killed a server it had not started, which was Kaan's. Tell verifiers which
  ports and PIDs to leave alone.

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
  - finance, with Regulation 29363, Annex 1 reproduced to the kurus;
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
  - the last instalment carries kurus rounding, hence `rounding_margin_kurus`;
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
