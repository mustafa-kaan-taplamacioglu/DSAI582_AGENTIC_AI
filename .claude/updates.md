# Updates — DSAI 582 Agentic AI (final project: Medivade)
_Where this project stands. CLAUDE.md holds how it works._

## Now
- **Medivade v2, rubric-first since 2026-10-18.** `intent/` (A2), `spec/` v2 and `plan/` v2 are
  the source of truth. Every item names its rubric line and the evidence a grader sees.
  W1 = 2026-10-19; W10 ends 2026-12-27.
- **W1 and W2 are built** (W2 commits `730bb79`..`b31de62`; 268 tests, mypy strict and ruff
  green). W2 added:
  - solver: hidden preferences as assumptions, a minimal infeasibility core, softened
    relaxation for counter-offers, and an instalment bound that includes KKDF/BSMV and kuruş
    rounding;
  - `data/catalog/` (10 templates, 33 prices) with `build_pathway` and `quote`;
    `products.eligible`;
  - `medivade.groundtruth`: task schema, oracle (10 hand-made cases + brute force), the
    structured patient simulator, the seeded generator and `data/tasks/{dev,test}.jsonl`
    (`uv run medivade tasks generate` reproduces them byte for byte).
- **Waiting on Kaan:** the end-of-W2 review of clinical plausibility and Turkish wording:
  `data/catalog/templates.toml`, `data/catalog/prices.toml`, `data/tasks/phrases.toml`.
- **The fresh-context verifier checked W2** (read and run only). It found no fault in the
  solver, the oracle or the labels: the peak bound held on 60,000 loans and 308 multi-segment
  plans, every oracle plan passed `rules.check`, and `judge` accepted every oracle plan. Its
  three generator findings are fixed in `eaed36b` (see the log); the spec objective line is
  fixed in `f303e7b`. Tests: 269.
- **Keys and money:** `.env` holds `ANTHROPIC_API_KEY` only. Budgets: spike $5
  (`budget.spike.toml`), dev $15 Anthropic only (`budget.approved.toml`, Kaan, 2026-10-18).
  Nothing was spent in W2.
- **Frozen, not extended:** the Pi proxy, MCP server and Pi install; the 7-engine
  `engines.toml`; `--strict` rule checks.

## Next (W3)
- [ ] **Tool layer:** the 8 typed tools over the W2 code, with typed errors and provenance.
  `plan.solve` must turn a `Solution` into a `Plan` (instalments with due days from the due-day
  preference) and pass `rules.check`; `patient.ask` builds the simulator's `Offer` from a plan.
  The plan builder must drop segments paid fully up front (the solver returns them with a term
  and 0 principal, e.g. dev-001) and start in-house instalments no earlier than the phase they
  pay for (the solver does not model that rule).
- [ ] **Trace and runner;** then S end to end on dev (the first dev spend, under the $15 budget).
- [ ] **R and R-gold; the independent checker and scoring (EV-3, EV-5).**

## Open questions
- **For the instructor (Kaan asks):** the demo date; the IEEE page limit; is a self-built
  synthetic task set acceptable?
- **Bundles:** spec v2 §2.6 lists "a bundle" as a hard case; the generator has none (hard =
  conflict, decline, red flag). Build it in W3, or drop it from the spec? Kaan decides.
- **Spec v2 §2.10:** a plain-Python dispatcher instead of LangGraph. Kaan may overrule.
- **Test-run budget:** about $18. Kaan approves it at W5.
- **Repo backup:** there is no remote. Options are an external disk, or a private remote, which
  needs Kaan's yes.
- **FACTCHECK:** whether the TDB 2026 tariff is a binding minimum stays open; no rubric line
  depends on it.

## Maybe for CLAUDE.md
- **Rubric line:** "Every planned item names its rubric line and its evidence; anything else is
  stretch." This needs Kaan's yes.
- **Checks:** `uv run pytest`, `uv run mypy --strict src tests`, `uv run ruff check .`.
- **Tasks:** `uv run medivade tasks generate` (writes `data/tasks/`).
- **Paid runs:** `uv run --env-file .env python spikes/engines.py <engine>`.
- **Rules:** `uv run medivade rules validate`.
- **Deck builders:**
  - `python3 proposals/build_pdf.py`;
  - `build_quant_pdf.py`;
  - `build_medivade_report.py`.

---

## Log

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
