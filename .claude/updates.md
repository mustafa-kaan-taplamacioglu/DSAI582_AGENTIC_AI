# Updates — DSAI 582 Agentic AI (final project: Medivade)
_Where this project stands. CLAUDE.md holds how it works._

## Now
- **Medivade is moving to English** (Kaan, 2026-10-19; `plan/english-system.md`, approved).
  Steps 1–7 are done: no mention of the earlier working name, English tasks, catalog, rules
  text, patient, prompts, R, app, tests and docs; `tests/test_english_only.py` keeps every
  tracked text file English (the university's name is the one exception).
- **eval-v2 is frozen and running.** `prereg.md` v2 (approved), tag `eval-v2`, budget
  `budget.test-v2.toml` ($15 cap, ledger `runs/spend/test-v2.jsonl`). The design is v1's; the
  200 test tasks are v1's apart from their text. v1's results are withdrawn (tag `eval-v1` and
  the release asset `traces-2026-10-19` hold them).
- **Do not touch `src/` or `data/` while the runs go:** they run from the working tree.
- **The app:** six pages; start it in the repo root with `uv run --env-file .env medivade app`
  (http://localhost:8501). The page scripts are in `ui/screens/`.
- **The paper** (9 pages) and **the two-page proposal** (`paper/proposal.tex`) still carry v1's
  numbers through `\res` keys until step 8 regenerates them from the v2 report.
- **Backup:** the private repo https://github.com/mustafa-kaan-taplamacioglu/DSAI582_AGENTIC_AI.
- **Graph re-planning after feedback is not built** (Kaan, 2026-10-19); spec §2.3, plan v2 and
  the paper say why.

## Next
- [ ] **Stopped at (2026-10-19 17:00 UTC):** the eval-v2 runs, started by
  `$CLAUDE_JOB_DIR/tmp/run_v2.sh` (logs and `progress.txt`, `resumed.txt` in
  `$CLAUDE_JOB_DIR/tmp/v2logs/`). Batches: A (P, P-plan, P-feedback run 0; R and R-gold done),
  B (S, P-solver, NoTools run 0), C (P runs 1–2, S run 1), D (S run 2, health-blind P and
  NoTools), E (health-blind S, NoTools' second run of the 20 originals). A resumed batch is a
  deviation to add to `prereg.md`.
- [ ] **Step 8:** `medivade score` each run; `medivade report --prefix test --out
  runs/results/test-v2`; point `RESULTS` (`ui/views.py`), `evaluation/latex.py` callers and
  the tests at `test-v2`; remove `runs/results/test-v1` and v1's dev and pilot run folders;
  `medivade paper`; rewrite the discussion's reading-cost paragraph and the case study from a v2
  trace; re-read every interpretive sentence and the proposal against the v2 numbers; disclose
  in Setup that v2 replaced an earlier non-English evaluation.
- [ ] **Step 9:** one real English New case run (live budget), browser screenshots, a fresh
  verifier against `plan/english-system.md`, gate, push. Then ask Kaan: upload a v2 traces
  asset and delete `traces-2026-10-19`? delete the local non-English live traces in
  `runs/live-20261019` (no backup)?
- [ ] **Kaan:** restart a running app server once; read the regenerated proposal and paper; a
  demo rehearsal following the README; the clinical and wording review of the English phrase
  list and catalog; `/security-review` on `8e827fc` and `fcd33f2`; instructor questions (demo
  date, page limit, synthetic tasks); the author block.

## Open questions
- **For the instructor (Kaan asks):** the demo date; the IEEE page limit; is a self-built
  synthetic task set acceptable?
- **Spec v2 §2.10:** a plain-Python dispatcher instead of LangGraph (built that way). Kaan may
  overrule.
- **FACTCHECK:** whether the TDB 2026 tariff is a binding minimum stays open. No rubric line
  depends on it.
- **Not fixed, noted:** two written cases made in the same second share an ID; a live run cut
  off by a server stop leaves spend and no trace; no test catches a broken 1 s refresh, Counter
  sent as Reject, a person-answered run being scored or an empty request; the prose scan cannot
  catch a bare integer typed as a result; `scoring.py:129` counts a null `offer_plan_id` as an
  offer (frozen code).

## Maybe for CLAUDE.md
- **Rubric line:** "Every planned item names its rubric line and its evidence; anything else is
  stretch." This needs Kaan's yes.
- **Commands:** checks `uv run pytest`, `uv run mypy --strict src tests`, `uv run ruff check .`;
  tasks `uv run medivade tasks generate`; runs `uv run --env-file .env medivade run --row <row>
  --split dev --budget budget.approved.toml --out runs/<name>` (R and R-gold need no budget),
  then `uv run medivade score runs/<name>`; rules `uv run medivade rules validate`.

---

## Log

### 2026-10-19 — Medivade in English; eval-v2
**Did** Kaan asked to remove the earlier working name and anything Turkish from the whole project
and chose to make the system itself English. Steps 1–7 of `plan/english-system.md`:
- the name and the early project-selection files out (`8c9dd1a`);
- `_tr` fields and `finance_ymo` renamed (`3585e1a`);
- English tasks, catalog, rules text, patient and R (`d17534f`); all 262 tasks identical to v1
  apart from their text; R-gold 200/200 on test;
- English prompts and an English-only faithfulness check (`184e5e3`);
- English UI, tests and docs, and the English-only scan (`aaf63f4`);
- English dev runs, untuned: P 21, S 21, R-gold 21, P-plan 20, R 18, P-feedback 16,
  P-solver 8, NoTools 5 of 22 ($0.60). No tuning step was taken;
- `prereg.md` v2 approved with a $15 test cap; tag `eval-v2`; v1's test run folders removed
  after their traces were counted in the release asset.

**Why** Kaan's request. The ceiling rule of the plan fired (P and S above 95% on dev); Kaan chose
to run the same design.

**Didn't work**
- **Piping the gate into `tail`** hid its exit code, and `184e5e3` went in unformatted
  (`ece6ae2` fixed it). Read the gate's own exit code.
- **zsh does not split an unquoted variable:** a path list in one variable deleted nothing.
  Loop over the names.
- **The letter scan alone** missed Turkish written without Turkish letters (a two-word
  question in a test); a pass of every word against `/usr/share/dict/words` found the rest.

### 2026-10-19 — The app and the proposal, checked by verifiers 7 and 8
**Did** The two-page proposal (`paper/proposal.tex`). The app's page scripts moved from
`ui/pages/` to `ui/screens/`: Streamlit ran a `pages/` folder as its own navigation on a first
visit to any address but `/`, and AppTest had the same blind spot. Verifier 8 found five claims
in the proposal stronger than the paper's; fixed. Tests now compare every Results table and
chart and every Overview card with `report.json`.

**Lessons**
- Streamlit's magic draws any bare expression in a page script; only docstrings are skipped.
  `tests/ui/test_pages.py` checks every page script with Streamlit's own `add_magic`.
- `$…$` in markdown renders as LaTeX; `plain()` escapes it.
- Plain headless Chrome `--screenshot` captures only Streamlit's loading skeleton. Chrome with
  `--remote-debugging-port`, driven over the DevTools protocol with `websockets`, works.
- Tell verifiers which ports and PIDs to leave alone (one killed Kaan's server).

### Earlier (2026-10-12 to 2026-10-19)
- **The design that holds:** a hierarchical P (Orchestrator, Intake, Clinical, Credit,
  Planner, Compliance, Explainer); a plain-Python dispatcher with code guards; a CP-SAT solver
  with an infeasibility core; a feedback loop with a revision log, 4 rounds and a futility
  stop; a rule-based patient; an oracle; an independent checker with its own fraction
  arithmetic; 8 rows; McNemar with Holm, Wilson and Newcombe; an error taxonomy; a
  health-blind check; every paper number a `\res` key.
- **Kaan's decisions:** rubric-first v2 (2026-10-18); a relaxed preference is softened, not
  dropped; the simulator is rule-based; bundles stay; harder tasks (hidden priority, missing
  slots, varied amounts, distractors); compound and negotiation kept after the pilot, with the
  amended keep rule disclosed; equal tuning for P and S; step records in the trace; re-planning
  not built.
- **Claude's decisions (flag if wrong):** medicines are paid by card only; the oracle's order
  is red flag, then decline, then the solver; `pathway.build` is unpriced and `price.quote`
  prices it; `credit_assess` takes no arguments; `catalog_search` is not tuned on unseen
  phrasings.
- **Bugs worth remembering:** linked loans once priced without KKDF and BSMV; the last
  instalment carries kurus rounding (`rounding_margin_kurus`); CP-SAT's assumption core is not
  minimal; the monthly-cap bypass through deferred months (`8e827fc`); `comply()` spinning
  forever (`fcd33f2`); `Toolbox.specs(())` returning every tool.
- **Didn't work:** six LLM rows in parallel hit the provider's 500k input-tokens-a-minute limit
  (at most three at once, one of them S); a first loop-statistics reading that claimed plain
  equality with `memory.revisions`; Chrome's `--screenshot` for Streamlit.
- **Working habits:** the gate is `$CLAUDE_JOB_DIR/tmp/check.sh` (recreate it if gone); see
  every new check fail on a mutant; rerun mutants after `ruff format`; delete `__pycache__`
  after each restore; measure numbers with the solver; macOS `sed` has no `\b`; tests share
  helpers through `tests/support/`; a test thread that may spin must be a daemon.
- **Environment:** under `uv run --env-file .env` the shell's variables win; Haiku 5.5 rejects
  temperature, top_p and top_k and runs with thinking disabled; bddk.org.tr omits its
  intermediate certificate (fetch GlobalSign's and verify; never `-k`).
