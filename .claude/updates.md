# Updates — DSAI 582 Agentic AI (final project: Medivade)
_Where this project stands. CLAUDE.md holds how it works._

## Now
- **Medivade v2, rubric-first since 2026-10-18.** `intent/` (A2), `spec/` v2 and `plan/` v2 are
  the source of truth. Every item names its rubric line (agent system, evaluation, IEEE paper)
  and the evidence a grader sees. W1 = 2026-10-19; W10 ends 2026-12-27.
- **W1 is finished.** Nothing is half-done. The working tree was clean at `6a432e3`, with 182
  tests, mypy strict and ruff green. Built so far:
  - finance (Regulation 29363 Ek-1 reproduced to the kuruş);
  - the CP-SAT solver gate;
  - `LLMClient` with a budget guard and key masking;
  - the cited rules file and `medivade rules validate`;
  - `credit.assess` (points scorecard);
  - `rules.check` (fail-closed);
  - the Turkish smoke scorer.
- **The first paid call worked (Haiku 5.5):**
  - it called the tool with correct arguments and answered in Turkish;
  - the smoke test passed 5 of 5;
  - it cost $0.0005;
  - details are in `spikes/RESULTS.md`.
- **Keys and money:**
  - `.env` holds `ANTHROPIC_API_KEY` only (chmod 600, gitignored).
  - The spike budget is $5 (`budget.spike.toml`).
  - The dev budget is $15, Anthropic only (`budget.approved.toml`), approved by Kaan on
    2026-10-18.
- **Frozen, not extended:**
  - the Pi proxy, MCP server and Pi install;
  - the 7-engine `engines.toml`;
  - `--strict` rule checks.

## Next (W2, no API spend)
- [ ] **Solver first:** hidden preferences as assumption literals, plus the infeasibility
  core, in `src/medivade/solver/model.py`. Test: contradictory preferences give a core holding
  both.
- [ ] **Catalog:** 5 verticals × 2 templates (dental, physiotherapy, psychology/psychiatry,
  aesthetic, medicines), plus the pathway builder with modifiers. Kaan judges the clinical
  plausibility at the end of W2.
- [ ] **Data:**
  - prices: TDB 2026 for dental, synthetic for the rest, each flagged;
  - the patient simulator;
  - the task generator (200 test + 20 dev, seen and unseen phrasings, difficulty levels);
  - the oracle, plus a brute-force check on small cases.
- [ ] **Then W3:** tool layer, trace, runner; S end to end on dev (first dev spend); R and
  R-gold; checker and scoring.

## Open questions
- **For the instructor (Kaan asks):** the demo date; the IEEE page limit; is a self-built
  synthetic task set acceptable?
- **Spec v2 §2.10:** a plain-Python dispatcher instead of LangGraph. Kaan may overrule.
- **Test-run budget:** about $18. Kaan approves it at W5.
- **Repo backup:** there is no remote. Options are an external disk, or a private remote, which
  needs Kaan's yes.

## Maybe for CLAUDE.md
- **Rubric line:** "Every planned item names its rubric line and its evidence; anything else is
  stretch." This needs Kaan's yes.
- **Checks:** `uv run pytest`, `uv run mypy --strict src tests`, `uv run ruff check .`.
- **Paid runs:** `uv run --env-file .env python spikes/engines.py <engine>`.
- **Rules:** `uv run medivade rules validate`.
- **Deck builders:**
  - `python3 proposals/build_pdf.py`;
  - `build_quant_pdf.py`;
  - `build_medivade_report.py`.

---

## Log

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
