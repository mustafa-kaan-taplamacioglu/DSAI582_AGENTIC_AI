# Updates — DSAI 582 Agentic AI (final project: Medivade)
_Where this project stands. CLAUDE.md holds how it works._

## Now
- **Medivade v2, rubric-first since 2026-10-18.** `intent/` (A2), `spec/` v2 and `plan/` v2 are
  the source of truth. W1 = 2026-10-19; W10 ends 2026-12-27. Work is weeks ahead of the plan.
- **The W1–W4 core is built** (last commit `5086705`; 425 tests, mypy strict and ruff green,
  working tree clean). Nothing is half-done.
- **Rows that run:**
  - **P:** the orchestrator emits a graph per case;
  - **P-plan:** P's fixed pipeline;
  - **S:** one ReAct agent;
  - **R and R-gold:** rule-based, no LLM.

  Every row goes through `medivade run`, and `medivade score` judges it with the independent
  checker.
- **Dev results** (20 dev tasks, Haiku 5.5, 2026-10-18):

  | Row | Success | Faithful | Dev cost |
  |---|---|---|---|
  | P | 20/20 | 20/20 | $0.078 |
  | P-plan | 20/20 | 20/20 | $0.072 |
  | S | 19/20 | 16/20 | $0.099 |
  | R | 18/20 | 20/20 | $0 |
  | R-gold | 20/20 | 20/20 | $0 |

- **Spend:** $0.66 of the $15 dev budget (`runs/spend/dev-w3-w5.jsonl`).
- **The tasks sit near Haiku's ceiling.** P against S is one task apart on dev, which may be
  noise. Kaan's call: revisit difficulty at W5 with every row side by side.
- **Waiting on Kaan:**
  - the clinical and Turkish wording review (`data/catalog/*.toml`, `data/tasks/phrases.toml`);
  - `/security-review` on `8e827fc` and `fcd33f2`, to confirm they fix what the commit reviews
    flagged (only the titles reached the session).

## Next (W5)
- [ ] **Start with the remaining rows,** which are evaluation evidence:
  - **NoTools:** one LLM with the catalog slice, rules table and envelope in its prompt, and no
    tools;
  - **P − feedback:** a single pass, no revision;
  - **P − solver:** the LLM proposes the plan and `rules_check` verifies it.

  Then run each on dev.
- [ ] **The Streamlit replay** of a trace (AS-7): the graph, the steps, the feedback and the
  final plan. Live mode and the human review queue come after.
- [ ] **Difficulty decision** with all rows on dev. The strongest lever offered: multi-round
  negotiation, where the patient reveals hidden flexibility only in a counter.
- [ ] **Before any test run:** `prereg.md`, the git tag `eval-v1`, and Kaan's approval of the
  test budget. `medivade run --split test` refuses without the first two.
- [ ] **Optional (spec says "may"):** re-planning after feedback. It needs continuation graphs
  that do not start from intake.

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
  - `uv run --env-file .env medivade run --row P|P-plan|S --split dev --budget budget.approved.toml --out runs/<name>`;
  - `--row R` and `--row R-gold` need no budget or key;
  - then `uv run medivade score runs/<name>`.
- **Rules:** `uv run medivade rules validate`.

---

## Log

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
