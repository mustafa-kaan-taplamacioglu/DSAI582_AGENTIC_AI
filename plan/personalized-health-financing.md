# Medivade — personalised healthcare financing: a multi-agent payment planner — plan

Spec: spec/personalized-health-financing.md (approved 2026-10-17, amended 2026-10-18) · Status: approved 2026-10-18

## Context

Intent (with A1) and spec were approved on 2026-10-17. This is the third artifact of the work
loop: what gets built, in what order, what could break, and what proves each requirement done.
No code exists yet. A fresh-context Plan agent stress-tested a first draft on 2026-10-18; I
checked its findings against the spec text, and the ones that hold are folded in below.

After Kaan approves:
1. SA-1 to SA-7 are applied to the spec in one commit;
2. this file is copied to `plan/personalized-health-financing.md` and committed;
3. W1 starts.

**Calendar.**
- W1 starts Monday 2026-10-19. Week n runs 7 days from 2026-10-19 + 7(n−1), so W10 is
  2026-12-21 → 2026-12-27.
- The demo date is not known yet; Kaan asks the instructor. If it falls earlier, W8–W10
  compress and the freezes do not move.
- W7 is the schedule buffer.

**How every step is done.**
- Write the requirement's test first, and see it fail on a known-bad input.
- Build until it passes. Run `uv run pytest`, `uv run mypy --strict src tests` and
  `uv run ruff check .`, and paste the output in the step report.
- One concern per commit (Conventional Commits), on `main`. There is no remote (Risk 12).
- Each week ends with a fresh-context `verifier` agent (read and run only) that checks the week
  against this plan. Kaan reads its report before the next week starts.
- If a must-have step slips by more than 3 days, stop and re-plan with Kaan.

## Spec amendments this plan needs (Kaan approves them with the plan)

- **SA-1 Freeze scope (EVL-3, §2.2).**
  - **The problem:**
    - EVL-3 leaves `cli.py` out of its exclusion list, so it would be hashed at W3, while
      §2.2 calls it arm code.
    - prompts-v1 hashes `ui/` and `stats/`. Those change in W7–W8, so `freeze verify` would
      block the remaining local SC7 nights.
    - `engines.toml` and `uv.lock` are in neither hash.
  - **Pick:** prompts-v1 hashes everything that decides an outcome or a score:
    - the code: `llm/`, `tools/`, `agents/`, `graphs/`, `baselines/`, `pi/`, `runner/`,
      `stats/scoring.py` and `stats/inference.py` (CIs, McNemar, Holm);
    - plus the caps, `engines.toml`, `uv.lock` and the run specs.

    `ui/`, `cli.py` and the reporting part of `stats/` are hashed by neither freeze.
  - **Alternative:** keep the text, and log a re-freeze for every UI or report change.
- **SA-2 Caps (D4).**
  - **The problem:** a cap at the p90 of dev usage means about 10% of P's tasks hit it,
    and with four caps more do. Delivery would land near 90%, against EVL-10's ≥ 95%.
  - **Pick:** per engine, 1.5 × the largest per-task usage of P or S on the 20 dev tasks,
    rounded up. Caps stay equal across arms.
  - **Alternative:** keep p90, and expect SC1's delivery criterion to fail.
- **SA-3 De-scope arithmetic (DAT-4).**
  - **The problem:** 240 tasks over 7 × 3 cells is not "exactly 8 per cell", and 6 per
    stratum × 7 = 42, not 60.
  - **Pick:** if the W2 gate fires, n and the action counts stay. Cells get 11 or 12 test
    tasks and 2 or 3 dev tasks, assigned by the seed. The SC7 subset stays 60, with 8 or 9 per
    stratum.
- **SA-4 Citation types (DAT-3).**
  - **The problem:** the envelope table and the SUT coefficient are design choices with no
    law behind them, so `rules validate` would reject them.
  - **Pick:** each parameter is either `legal` (law, article, URL, accessed date) or
    `design` (rationale, date). The validator demands `legal` for the parameters that come
    from law: term bands, card cap, in-house terms and the YMO formula.
- **SA-5 PD-model fallback (DAT-7).**
  - **The problem:** AUC ≥ 0.65 on five features is not certain. My guess is that it is
    borderline, with the bureau band carrying most of the signal. Choosing a fallback after
    seeing the AUC would be post-hoc.
  - **Pick:** write a backup feature list now: the five features, plus inquiries in 6
    months, public records, open and total accounts, mortgage accounts, employment length and
    home ownership.
    - If the first model is below 0.65, retrain once with the backup list.
    - If that is still below 0.65, stop and ask Kaan.
- **SA-6 LaTeX toolchain (§3).**
  - **The problem:** none is installed (`pdflatex`, `latexmk` and `tectonic` were not found on
    2026-10-18), and §3 lists none.
  - **Pick:** tectonic via Homebrew, after a registry check, installed in W6 with Kaan's yes.
  - **Alternatives:** BasicTeX. Overleaf would send the paper off the machine, so it needs
    its own yes.
- **SA-7 Small fixes.**
  - EVL-6 says `medivade runs audit`; the command becomes `medivade audit runs`, matching
    ENG-4.
  - `spikes/` is added to §2.2. It holds the W1 spike scripts and `RESULTS.md`; it is not
    imported by `src/`, not hashed, and no arm reuses its prompts.
  - `prereg.md` sits at the repo root and is hashed at freeze-v1.
  - The Hao spike moves from W1 to Monday–Tuesday of W2.

## Choices that settle what the spec leaves open

- **`data/tasks/DESIGN.md`.** Written in W2; Kaan approves it before any generator code. It is
  hashed at freeze-v1. It defines:
  - the three difficulty levels;
  - what an injected issue is;
  - that test bundles use only test templates;
  - a disjoint split of LendingClub rows between PD training and personas.
- **Types the checker reads live in `domain/`.** These are the trace types, the audit-log types,
  and the link from each feedback signal to the revision it caused. They are frozen in W3,
  because the checker (H4, the B4 redaction predicate) and `stats sc1` read them.
- **CP-SAT is deterministic.** It runs with `num_workers = 1` and a deterministic time limit, so
  ORC-1's hash test holds. The AGT-4 gate is measured with these settings.
- **Counting prompt iterations (EVL-9).**
  - Every prompt version run on dev is committed, and one commit counts as one iteration.
  - Seq shares P's prompt files, and S-Pi shares S's, so each pair shares its count.
  - R's parser and questionnaire files count as R's prompt files.
- **The EVL-7 mutant is test-only.** It is injected through the pipeline's underwriting
  parameter and is never a flag in hashed code. The same 40 base tasks serve every arm.
- **The 20-item Turkish dev set (EVL-8)** is created in W3, inside the freeze. Blind requests
  (stretch) are stored outside `data/`.
- **SC7 on Haiku** reuses the main run for P and S on the 60-task subset; only S-Pi is new.
- **The budget is approved in two stages:**
  - after W1: the W4–W5 dev runs and the paraphrase;
  - at prompts-v1: the scored runs, computed as caps × price × runs.
- **Every arm fills `explanation` and `issues_flagged`** (AGT-7, EVL-4). R does it with
  Turkish templates and code checks; H does it with its LLM.
- **S-Pi replay (SYS-5):** the proxy serves the recorded responses.
- **Optional second Claude session.** It would work in its own worktree on prompt-free code
  (tools, runner, Pi driver) during W2–W4. Kaan decides at the end of W1.

## Files that change

All are new unless marked. The layout follows spec §2.2.

**Root**
- `pyproject.toml`, `uv.lock`: Python 3.12, the pins from §3, the `medivade` script entry, the
  pytest marker `selftest`, mypy strict with `mypy_path = "stubs"`, ruff.
- `.env.example`: key names only (`ANTHROPIC_API_KEY`, `OPENAI_API_KEY`, `OPENROUTER_API_KEY`).
- `.gitignore` *(changed)*: adds `.venv/`, `data/raw/`, `runs/*/traces/` and
  `tools/pi/node_modules/`.
- `engines.toml`: the 7 engines of §2.7, plus the paraphrase model (D2) as a non-arm entry.
- Budgets: `budget.spike.toml` ($5) and `budget.approved.toml` (staged).
- `stubs/`: `.pyi` files for shap, statsmodels, and any library W1 shows to be untyped (D8).
- `prereg.md`; `freeze/freeze-v1.json` and `freeze/prompts-v1.json`; git tags `freeze-v1` and
  `prompts-v1`.
- `spikes/`: the spike scripts and `RESULTS.md` (SA-7).

**`src/medivade/`, hashed at freeze-v1**
- `domain/`: the §2.3 models, plus the trace, audit-log and feedback-link types.
- `rules/`: the TOML loader and validator (SA-4).
- `finance/`: annuity, and the YMO by IRR.
- `catalog/`: the template loader and validator.
- `core/`: `pathway.py`, `pricing.py`, `products.py`.
- `solver/`: CP-SAT (§2.6).
- `underwriting/`: data preparation, LightGBM, the envelope table, SHAP reason codes, and
  `assess(is_adult, financial)`.
- `blackboard/`: B0–B9, the §2.4 matrix, the audit log, and the 4 channels.
- `groundtruth/`.
- `generator/`: personas, tasks, the SC7 subset, flip variants, and the paraphrase cache.
- `oracle/`.
- `checker/`.
- `simulator/`.
- `freeze.py`.

**`src/medivade/`, arm code (hashed at prompts-v1 per SA-1)**
- `llm/`: `LLMClient`, the 3 adapters, `ToolCall` normalisation, the budget, the request
  ceiling and compaction, the price table.
- `tools/`: the registry, the §2.5 tools, `mcp_server.py`.
- `agents/`: the 5 LLM agents with `prompts/*.md`, the 2 code agents, and the escalation node.
- `graphs/`: P, S, Seq, and the task-graph schema.
- `baselines/`: `r.py`, `h.py`, `sandbox.py`.
- `pi/`: `driver.py`, `proxy.py`.
- `runner/`: caps, stops, trace, replay, resume, and an event hook for the live UI.
- `stats/`: `scoring.py` and `inference.py` (hashed); reporting (not hashed, SA-1).

**`src/medivade/`, not hashed (SA-1)**
- `ui/`.
- `cli.py`.

**`data/`**
- `rules/financing.toml` and `rules/FACTCHECK.md`.
- `catalog/<vertical>/*.toml` (45 templates) and `prices/*.toml`.
- `underwriting/pd_lgbm.txt`, `personas/`, `simulator/replies_tr.toml`.
- `tasks/DESIGN.md` and `tasks/{dev,test}/{inputs,gt}/`, including the SC7 subset, the flip
  variants and the 20 Turkish dev items.
- `raw/` (gitignored): LendingClub, Synthea output, and the TDB and SUT sources.

**Other**
- `tools/pi/`: `package.json`, `package-lock.json` (Pi 1.3.0), and settings with compaction and
  retry off.
- `runs/<run_id>/summary.json` (committed; traces are gitignored) and `runs/specs/*.toml`.
- `paper/`:
  - `main.tex` (IEEEtran);
  - `tables/*.tex` (generated);
  - `litsearch.md`;
  - `analysis/mast.csv`.
- `tests/`: mirrors `src/`. `tests/fixtures/` holds:
  - recorded multi-turn LLM exchanges, with keys scrubbed;
  - known-bad catalog and rules files;
  - the audiology vertical;
  - the 20 hand-made oracle tasks.
- `.claude/updates.md` *(changed)*: progress at each week's end.

## Order of work

Each step ends in the check named in it.

### Before W1 (Kaan)
- Free disk to 20–25 GB. It was 13 GB on 2026-10-18 (`df -h /`). Cloud-only W1 steps can run
  first; Ollama, LendingClub and Synthea wait for the space.
- Say yes to the installs: `uv sync`, Ollama with `qwen3.5:4b`, Pi 1.3.0, and the Synthea 4.0.0
  jar.
- Put the three API keys in `.env`, with credit for the $5 spike.
- Download LendingClub 2007–2018 into `data/raw/`. This needs a Kaggle login.
- Ask the instructor:
  - whether the self-built task set and the re-implemented Hao baseline are acceptable;
  - whether the design shift from the report is acceptable;
  - the page limit and the demo date.
- Decide on a backup for the repo (Risk 12).

### W1 · 2026-10-19 → 10-25 · unknowns first
1. **Skeleton (ENG-1–3, DAT-5 contract test).**
   - `mypy --strict` over one import of every library shows which need stubs.
   - **Check:** `uv sync --locked`; the three checks pass; the no-YAML and import-contract tests
     pass.
2. **Domain and finance (DAT-1, AGT-5).** Only the domain types the solver gate needs.
   - **Check:** the round-trip tests pass; the İş Bankası example gives 13.75%.
3. **`LLMClient` (MOD-1–3, GRD-3–5, the SYS-4 ceiling).** Built on fake transports first.
   - **Check:** the budget, secret-scan, routing-field and ceiling tests fail on known-bad
     input, then pass.
4. **Engine spike.** For each of the 7 engines plus the paraphrase model, under
   `budget.spike.toml`, one multi-turn exchange: request → tool call → tool result → answer.
   - **It records:** the exchanges as scrubbed fixtures; cost per call; thinking tokens; latency.
   - **It settles:** whether thinking turns off for MiMo, Qwen and DeepSeek, and which provider
     serves DeepSeek.
   - **Local engine (after disk):** Ollama, logging prefill and decode tokens per second
     (MOD-5).
   - **Check:** `spikes/RESULTS.md` is written; `engines.toml` is updated; the MOD-1–3 fixture
     tests pass.
5. **Proxy and Pi (MOD-6, the MOD-4 spike).**
   - **Proxy:** routing, budget, trace and streaming relay only; compaction and cap counting
     come in W5.
   - **Pi side:** a minimal MCP server that exposes `finance.apr`, and Pi 1.3.0, with its flags
     checked against its `--help`.
   - **Check:** the proxy tests pass; the chain Pi → proxy → each engine → MCP tool call →
     answer works, logged.
6. **Rules (DAT-3, SA-4).** This runs in the background from day 1.
   - A fact-check agent drafts `FACTCHECK.md`. I verify every citation against the primary text.
   - **Check:** `medivade rules validate` rejects an uncited parameter; Kaan reads
     FACTCHECK.md.
7. **Solver gate (AGT-4).** The reference implant template with 4 products, using the
   deterministic settings.
   - **Check:** `tests/solver/test_gate.py` finishes in under 1 s.
8. **Turkish smoke test, W1 part (EVL-8).** 3–5 hand-written items per engine. The scorer has
   one right and one wrong answer per item type.
   - **Check:** the scores are in RESULTS.md, and the items are deleted.
9. **Literature search.** This runs in the background. A research agent records queries,
   sources and the date in `paper/litsearch.md`, and I verify the key citations.
   - **Check:** Kaan reads the verdict on the research gap.
10. **Synthea spike.** 50 patients; check that the CSV codes cover the flag map. This gives an
    early read on D11.
11. **Budget, stage 1.** Covers the W4–W5 dev runs and the paraphrase.
    - **Check:** Kaan approves, and `budget.approved.toml` is written.

### W2 · 10-26 → 11-01 · catalog, oracle, checker
1. **Sandbox (GRD-7), then the Hao spike on 3 hand-made tasks** (Monday–Tuesday).
   - **Check:** the sandbox tests pass; the result is in RESULTS.md.
2. **Catalog and pricing (DAT-2, DAT-8, `core/`).**
   - **Check:** `medivade catalog validate` passes the catalog and fails 4 known-bad fixtures.
3. **Templates: 45 = 9 × 5.**
   - **Template gate, Wednesday 2026-10-28:** with fewer than 25, the de-scope applies (SA-3).
   - Kaan judges clinical plausibility by 2026-11-01.
4. **Full solver (AGT-4).**
   - **Check:** the contradictory-preferences fixture returns both preferences in the core.
5. **Underwriting (DAT-7, GRD-2, SA-5).**
   - **Check:** the feature-list assertion; held-out AUC ≥ 0.65; the signature test.
6. **Oracle (ORC-1).**
   - **Oracle gate:** 20 hand-made tasks match hand-computed results; the same input gives the
     same hash.
7. **Checker (EVL-1; EVL-2, the mutation half).**
   - **Check:** the import-contract test; `medivade check selftest` catches every mutant (≥ 5
     per constraint).
8. **`data/tasks/DESIGN.md`.** Kaan approves it by 2026-11-01.

### W3 · 11-02 → 11-08 · tasks and `freeze-v1`
1. **Domain trace, audit and feedback-link types; blackboard (GRD-1).**
   - The tests cover every allowed and forbidden cell and channel, plus a scripted walk through
     P's flow.
2. **Simulator (AGT-6).** Its reply templates come first, because they are paraphrased.
   - **Check:** it is deterministic; it counter-offers only when a hidden preference is
     violated.
3. **Personas (DAT-6).** D11 is decided by Tuesday 2026-11-03.
4. **Generator (DAT-4, DAT-9).** Tasks, the SC7 subset, the flip variants and the 20 Turkish
   dev items, built from template text.
5. **Paraphrase, once (D2).** Into a frozen cache that the generator then reads.
   - **Check:** the fidelity test passes and reverts are logged; the same seed gives
     byte-identical files; the counts are exact; templates are disjoint across splits;
     `pytest -m selftest` passes.
6. **Calibration and the rest of EVL-2.** The oracle runs on all 300 tasks; the action mix is
   exact; the checker passes 100% of oracle plans.
7. **Freeze (EVL-3).**
   - **Readiness check:** Wednesday 2026-11-04.
   - `prereg.md` holds H1, the metrics, the EVL-4 rule with its 2% margin, n, the tests and
     the Holm families.
   - Then `medivade freeze`, a verifier pass and Kaan's yes → tag `freeze-v1`.
   - **Check:** editing a hashed file makes `medivade freeze verify` fail.

### W4 · 11-09 → 11-15 · S first (D3), then P
1. **Tools (AGT-1, AGT-2).**
   - **Check:** contract tests with a known-bad input each; the registry test.
2. **Runner (SYS-1–6, AGT-8).** Includes the live-UI event hook and the feedback links.
   - **Check:** one test per stop condition; a tampered trace fails replay.
3. **Scoring and statistics (EVL-4, EVL-5).**
   - **Check:** hand-made outcomes score as expected; textbook values match, including Holm.
4. **S end to end on dev** (Monday–Tuesday). AGT-7 and GRD-6 run on every outcome.
   - **Check:** S delivers on 10 dev tasks, with traces that replay.
5. **P (AGT-1, AGT-3, AGT-9)** (Wednesday–Sunday).
   - **Check:**
     - the invalid-graph and consent tests pass;
     - P delivers on 10 dev tasks with zero access violations;
     - P and S each run on 5 dev tasks on all 7 engines, as an early warning for W5.

### W5 · 11-16 → 11-22 · baselines, S-Pi, `prompts-v1`
1. **Monday–Tuesday:**
   - Seq; R with template explanations; H inside the sandbox;
   - S-Pi (MOD-4), with its replay through the proxy;
   - the proxy's compaction and cap counting;
   - the last prompt commits.
   - **Check:** each arm delivers on 10 dev tasks; S-Pi's tool list equals S's.
2. **Wednesday–Thursday:** the cap sweep (SA-2). Cloud engines run by day, the local engine
   overnight.
3. **Friday:**
   - P–S discordance with the final caps, and the minimum detectable effect, written to the
     committed dev-run summary (`prereg.md` is hashed at freeze-v1, so it is not edited);
   - the 20-item Turkish dev run (EVL-8);
   - `medivade audit prompts` (EVL-9).
4. **Weekend:**
   - a verifier pass and Kaan's yes → tag `prompts-v1`;
   - budget stage 2.

### W6 · 11-23 → 11-29 · scored runs
1. **The local SC7 runs** start on the first night.
2. **Haiku, 240 tasks:** P, S, R, H and Seq.
3. **Invariance:** 40 base tasks × (4 flips + 1 no-flip) × 5 arms, plus the mutant test.
4. **SC7:**
   - P, S and S-Pi on 5 cloud engines (not Haiku);
   - S-Pi on Haiku.
5. **Check:**
   - `medivade audit runs`: one complete trace per (arm, engine, task);
   - zero access violations;
   - the secret scan over all traces is clean.
6. **While the runs execute:**
   - the replay UI (DEM-1), with its AppTest;
   - the paper skeleton: formal problem, method, related work, ethics, FHIR appendix;
   - tectonic (SA-6).

### W7 · 11-30 → 12-06 · buffer, live UI, stretch
- Finish the local runs.
- **Live UI (DEM-1).** **Check:** one live task per engine family, with screenshots for Kaan.
- Stretch only if nothing slipped, in the order Kaan picks from EVL-6's list.

### W8 · 12-07 → 12-13 · analysis
- `medivade stats`, `stats sc1` (EVL-10) and `stats tables` (PAP-1).
- MAST coding of 40 failed traces into `paper/analysis/mast.csv`.
- PrefEval-style preference errors; the cost table.

### W9 · 12-14 → 12-20 · paper draft and rehearsal
- The full draft, with the PAP-2 checklist test.
- DEM-2: the live path on 3 rehearsal patients, and the offline replay with the socket guard on.

### W10 · 12-21 → 12-27 · final paper and demo
- The final paper, with the tables regenerated and diffed; the demo script; `.claude/updates.md`
  brought up to date.

## Risks (riskiest first)

1. **The riskiest step: W5 → `prompts-v1`.**
   - **Why:** six arms, seven engines, the cap sweep and the local nights all converge in one
     week.
   - **Early warning:** P and S on 5 dev tasks on all 7 engines by the end of W4.
   - **Fallback:** tag the arms that are ready. A late arm gets a logged re-freeze before its
     first scored run. W7 absorbs one week of slip.
2. **`freeze-v1` slips: W3 is full.**
   - **Caught by:** the Wednesday readiness check; a generator dry run on the W2 templates; the
     Synthea spike in W1.
   - **Fallback:** D11, and reverting the paraphrase item by item.
3. **A defect in frozen code** (blackboard API, oracle, checker).
   - **Cost:** before W6, a logged re-freeze is cheap, because no scored run has to be redone.
     After W6, every affected arm is re-run.
   - **Caught by:** the 20 hand-made tasks, the mutation selftest, the calibration over 300
     tasks, the blackboard walk-through, and a verifier pass before each tag.
4. **P delivers less than 95% (SC1).**
   - **Caught by:** P's dev delivery at the end of W4.
   - **Fallback:** a fixed task-graph template with allowed edits. The measurement is reported
     either way.
5. **Engine behaviour.**
   - **What can go wrong:**
     - thinking does not switch off;
     - `reasoning_content` is not echoed back;
     - a pinned provider is down while `allow_fallbacks` is false;
     - a model ID changes before W6.
   - **Caught by:** the multi-turn fixtures in W1.
   - **Fallback:** the lowest setting, stated as a limitation; or a replacement engine that
     Kaan picks.
6. **Pi through the proxy.** Pi 1.3.0 was released on 2026-10-15.
   - **Caught by:** the W1 spike.
   - **Fallback:** S-Pi is dropped for a failing engine, with Kaan's yes, and the paper says so.
7. **Local engine throughput.**
   - **Caught by:** the W1 prefill and decode speeds, and the time of one local S task in W4.
   - **Fallback:** RunPod (costs money, needs Kaan's yes). The local runs start on W6's first
     night.
8. **PD AUC below 0.65.** My guess is about a 1-in-4 chance. SA-5 fixes the fallback before
   training.
9. **A legal parameter is wrong:** the card cap (9 or 12 months), the scope of BDDK 11152, or
   KKDF/BSMV in the YMO.
   - **Caught by:** FACTCHECK.md in W1, before any oracle code depends on it.
10. **H is weak or unfaithful.**
    - **Caught by:** the W2 spike.
    - **Mitigation:** deviations from the paper are written down; the fully specified subset
      (§2.9) is reported separately.
11. **Disk.** 13 GB were free on 2026-10-18, and installs need 20–25 GB. The cloud-only steps
    run first.
12. **Data loss.** One laptop, no remote, no backup.
    - Kaan picks a backup: an external disk, or a private remote. A remote sends the code off
      the machine, so it needs Kaan's yes.
13. **Budget overrun.** The ceilings are in code (GRD-3), and the budget is approved in two
    stages.
14. **Untyped libraries.** Caught on W1 day 1, by `mypy --strict` over the imports.
15. **The instructor rejects** the self-built tasks or the H baseline. Asked in W1.

## Proof

Every test file holds at least one known-bad case, and that case must fail. "Every step"
means the three ENG-2 commands.

| Req | Proof | Week |
|---|---|---|
| SYS-1 | `tests/runner/test_outcome.py`: all 8 outcome kinds validate; a malformed one fails | W4 |
| SYS-2 | `medivade check` recomputes every schedule to ±1 kuruş; `tests/finance/test_provenance.py` rejects a line with no provenance | W2, W4 |
| SYS-3 | `tests/runner/test_stops.py`: one test per agent stop and per harness stop (scripted fake LLM) | W4 |
| SYS-4 | `tests/runner/test_caps.py`: going over any cap gives `cap_out`. `tests/llm/test_ceiling.py`: a request over 12k is compacted or ends in `error_model` | W1, W4 |
| SYS-5 | `tests/runner/test_trace.py`: the schema validates; `medivade replay` reproduces the outcome, for S-Pi too; a tampered tool result fails replay | W4, W5 |
| SYS-6 | `tests/runner/test_resume.py`: an interrupted run, re-run, leaves exactly one complete trace per task | W4 |
| DAT-1 | `mypy --strict`; `tests/domain/test_roundtrip.py` | W1, W3 |
| DAT-2 | `medivade catalog validate`: the catalog passes; 4 known-bad fixtures fail | W2 |
| DAT-3 | `medivade rules validate` rejects an uncited parameter and a `design` citation on a legal parameter; Kaan reads FACTCHECK.md | W1 |
| DAT-4 | `tests/generator/test_tasks.py`: byte-identical output from the same seed; exact counts per cell and per action; dev and test templates disjoint | W3 |
| DAT-5 | `tests/test_import_contracts.py` (AST) | W1, then every week |
| DAT-6 | `tests/generator/test_personas.py`: every TCKN fails the checksum; paraphrase fidelity; reverts logged | W3 |
| DAT-7 | `tests/underwriting/test_model.py`: the feature-list assertion; held-out AUC ≥ 0.65 (SA-5) | W2 |
| DAT-8 | `tests/core/test_prices.py`: every record has a source and `is_synthetic` | W2 |
| DAT-9 | `uv run pytest -m selftest` | W3 |
| ORC-1 | `tests/oracle/test_handmade.py` (20 tasks); the determinism hash; the checker passes 100% of oracle plans | W2, W3 |
| AGT-1 | `tests/agents/test_registry.py` | W4 |
| AGT-2 | `tests/tools/test_contracts.py`: one known-bad input per tool | W4 |
| AGT-3 | `tests/graphs/test_task_graph.py`: two invalid graphs end in `error_model` | W4 |
| AGT-4 | `tests/solver/test_gate.py` (under 1 s); `tests/solver/test_core.py` | W1, W2 |
| AGT-5 | `tests/finance/test_ymo.py`: 10,000 TL, 12 × 888.49, 50 TL fee → 13.75% | W1 |
| AGT-6 | `tests/simulator/test_simulator.py` | W3 |
| AGT-7 | `tests/eval/test_explanation_check.py`: flags a wrong number, a health reason and a missing objection line; runs on every arm's outcomes | W4, W5 |
| AGT-8 | `tests/runner/test_elicitation_limit.py` | W4 |
| AGT-9 | `tests/agents/test_consent.py`: one fixture per branch; denied consent never opens B3 | W4 |
| GRD-1 | `tests/blackboard/test_access.py`; `medivade audit runs` reports zero violations | W3, W6 |
| GRD-2 | `tests/underwriting/test_signature.py`; EVL-7 | W2, W6 |
| GRD-3 | `tests/llm/test_budget.py` | W1 |
| GRD-4 | `tests/test_secret_scan.py`: a planted fake key is flagged; a scan over all traces | W1, W6 |
| GRD-5 | `tests/llm/test_openrouter_request.py`; `tests/pi/test_proxy.py` | W1 |
| GRD-6 | `tests/eval/test_wordlist.py` | W4 |
| GRD-7 | `tests/baselines/test_sandbox.py`: `open(...)` and `import os` are rejected; a network call raises; an endless loop ends in `error_model` | W2 |
| EVL-1 | `tests/checker/test_imports.py` | W2 |
| EVL-2 | `medivade check selftest` | W2, W3 |
| EVL-3 | `tests/test_freeze.py`: an edited hashed file fails verify and blocks a scored run; both tags exist | W3, W5 |
| EVL-4 | `tests/stats/test_scoring.py`: every action type, a wrong reason code, a cap-out, both error kinds | W4 |
| EVL-5 | `tests/stats/test_stats.py`: textbook values; Holm, not Holm–Šidák | W4 |
| EVL-6 | `medivade audit runs` | W6 |
| EVL-7 | `tests/eval/test_invariance.py`: the mutant's flip rate is above 0; a per-arm report with Clopper–Pearson CIs | W6 |
| EVL-8 | `tests/eval/test_tr_smoke_scorer.py`; the W1 scores; the 20-item dev report | W1, W5 |
| EVL-9 | `medivade audit prompts` | W5 |
| EVL-10 | `medivade stats sc1` | W8 |
| MOD-1 | `tests/llm/test_adapters.py` (recorded fixtures, per adapter) | W1 |
| MOD-2 | `tests/llm/test_toolcalls.py` (multi-turn fixtures, per engine) | W1 |
| MOD-3 | `tests/llm/test_thinking.py` | W1 |
| MOD-4 | `tests/pi/test_pi_config.py`: the tool list equals S's; compaction and retry are off | W1, W5 |
| MOD-5 | tokens per second in `spikes/RESULTS.md`; `tests/llm/test_ceiling.py` | W1 |
| MOD-6 | `tests/pi/test_proxy.py`: routing fields, refusal over budget, streaming relay; the W1 spike on 7 engines | W1, W5 |
| DEM-1 | `tests/ui/test_app.py` (the AppTest replay finds the plan table); screenshots, judged by Kaan | W6, W7 |
| DEM-2 | the AppTest with the socket guard on; a rehearsal log for 3 patients | W9 |
| PAP-1 | `medivade stats tables` run twice, then `git diff --exit-code paper/tables` | W8 |
| PAP-2 | `tests/paper/test_contents.py` | W9, W10 |
| ENG-1 | `uv sync --locked` | W1 |
| ENG-2 | `uv run pytest`, `uv run mypy --strict src tests`, `uv run ruff check .` | every step |
| ENG-3 | `tests/test_no_yaml.py` | W1 |
| ENG-4 | `tests/test_cli.py`: `medivade --help` lists all 12 subcommands | W6 |
