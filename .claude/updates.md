# Updates — DSAI 582 Agentic AI (final project: Medivade)
_Where this project stands. CLAUDE.md holds how it works._

## Now
- **Medivade runs in English** (Kaan, 2026-10-19; `plan/english-system.md`, all 9 steps done).
  `tests/test_english_only.py` keeps tracked text English; its exceptions are the university's
  name, one cited author's name and the scan's own file, which lists the Turkish it looks for.
- **eval-v2 is complete and reported.** Tag `eval-v2`; `runs/results/test-v2/report.{json,md}`;
  P 176/200, S 182/200 (difference not significant). The paper (10 pages) and the proposal read
  it through `\res` keys. `prereg.md` ends with dated corrections (2026-10-20).
- **v1 lives apart:** `~/Desktop/Medivade-v1-archive/` and the private repo
  `Medivade-v1-archive` (snapshot `34a36ab`, `traces-v1` asset, `live/`). The main repo's traces
  asset is `traces-v2-2026-10-19`; git history is unchanged.
- **The app:** six pages; `uv run --env-file .env medivade app` (http://localhost:8501).
- **Graph re-planning after feedback is not built** (Kaan, 2026-10-19); the paper says why.
- **Nothing is running and nothing is uncommitted** (2026-10-24, pushed). Verifiers 9, 10 and
  11 are closed.
- **Next piece of work: a model study** (Kaan, 2026-10-24). Re-run the whole eval-v2 protocol on
  six other engines, one model at a time, then compare all seven with Haiku. **On hold**
  (Kaan, 2026-10-24) until Kaan has asked the instructor about the project proposal.
  `intent/model-study.md` is committed as a draft, with the stage outline at its end; nothing
  is approved, installed or spent.
- **The proposal is in the instructor's six-part format** (`plan/proposal-format.md`, done
  2026-10-24):
  - the parts: title, introduction and literature review, methodology and rationale, dataset,
    expected results, references;
  - the model study is subsection II-G, as planned work;
  - the body takes 3 pages and the references a fourth, which Kaan ruled do not count;
  - the PDF is gitignored, so build it with `cd paper && tectonic -X compile proposal.tex`.

## Next
- [ ] **Kaan:** read `paper/proposal.pdf` and email the instructor (Dr. Adnan Jafar, from the
  course outline). The email asks about four things, by email or a short Zoom call:
  - results reported in a proposal;
  - whether the references count toward the page limit;
  - the model study;
  - the synthetic dataset.

  **The proposal is due on the night of 2026-10-26 (Monday).** Claude drafted the email in the
  conversation on 2026-10-24.
- [ ] **After that:** Kaan approves or corrects `intent/model-study.md`. Approving it also
  answers four of its open questions: the `.gitignore` change, at most three rows at once inside
  a model, the caps, and whether the 2026-10-17 data-egress approval still holds. Claude then
  drafts the spec, `prereg-models.md` and the plan, each approved before the next.
- [ ] **Kaan:** read the paper (the P vs S wording changed on 2026-10-24) and the proposal; a
  demo rehearsal following the README; the wording review of the English phrase list and
  catalog; `/security-review` on `8e827fc` and `fcd33f2`; instructor questions (demo date, page
  limit, synthetic tasks); the author block.

## Open questions
- **Model study:** its open questions, with who answers each and by when, live in
  `intent/model-study.md`.
- **For the instructor (Kaan asks):** the demo date; the IEEE page limit; is a self-built
  synthetic task set acceptable?
- **FACTCHECK:** whether the TDB 2026 tariff is a binding minimum stays open. No rubric line
  depends on it.
- **Not fixed, noted (2026-10-20):** P asks some patients for amounts in kurus (Kaan: leave the
  frozen system, disclosed in the paper); the English-only scan misses Turkish made only of
  unlisted words (a dictionary pass found none today); the offer summary's "Paid by: linked
  loan" amount includes the down payment while the plan table's financed column does not.
- **Not fixed, noted (2026-10-24, from verifier 11; the paper, outside the proposal's scope):**
  - **Dental prices:** `discussion.tex` says the dental prices follow a published tariff, but
    three implant items in `prices.toml` are synthetic.
  - **Health-blind check:** `conclusion.tex:5` says the envelope "never moved with a health
    note"; what the data support is "no envelope computed twice ever differed".
  - **Faithfulness:** `results.tex:157` reads per number, but the measure counts per
    explanation.

  The proposal was corrected on all three.
- **Not fixed, noted:** two written cases made in the same second share an ID; a live run cut
  off by a server stop leaves spend and no trace; no test catches a broken 1 s refresh, Counter
  sent as Reject, a person-answered run being scored or an empty request; the prose scan cannot
  catch a bare integer typed as a result; `scoring.py:129` counts a null `offer_plan_id` as an
  offer (frozen code).

- **Proposed global CLAUDE.md lines, awaiting Kaan's yes:** "Write each decision Kaan makes and
  each plan Claude presents to `.claude/updates.md` in the same turn, committed or not; the
  context can run out before the session ends." (the context ran out before the log was updated
  on 2026-10-20, and again on 2026-10-24, when the model-study decisions lived only in the
  conversation); never pipe the gate into `tail`, which hid its exit code twice (`184e5e3`,
  `abae61c`); "Copy identifiers (model IDs, paths, commit hashes) verbatim from their source;
  never shorten them." (2026-10-24, below).

## Maybe for CLAUDE.md
- **Rubric line:** "Every planned item names its rubric line and its evidence; anything else is
  stretch." This needs Kaan's yes.
- **Commands:** checks `uv run pytest`, `uv run mypy --strict src tests`, `uv run ruff check .`;
  tasks `uv run medivade tasks generate`; runs `uv run --env-file .env medivade run --row <row>
  --split dev --budget budget.approved.toml --out runs/<name>` (R and R-gold need no budget),
  then `uv run medivade score runs/<name>`; rules `uv run medivade rules validate`.

---

## Log

### 2026-10-24 — The P vs S null is called weak evidence; the dispatcher stays
**Did** `discussion.tex` now says the null is weak evidence of parity: both rows solved most
tasks (as on dev), McNemar rests on the 16 + 22 tasks one row alone solved, and no equivalence
test was run, so the interval still allows S a lead of several points. The heading reads "do
not differ detectably"; the conclusion and the README's demo line no longer say "about as
many" (`d356142`). The paper stays at 10 pages with the same TeX warnings; the proposal already
said only "not significant" and was not touched.
**Why** "Level" and "about as many" read as an equivalence claim the study did not test.
**Checked** No app server listens on 8501, so the "restart a running server" item was dropped.
All 49,745 spend-ledger rows are `haiku-5-5` via Anthropic ($25.61 in all).
**Decided** Kaan keeps the plain-Python dispatcher over LangGraph (spec v2 §2.10). LangGraph was
pinned in v1 but never imported by any commit; switching now would need a new prereg and test run.
**Checked** OpenRouter lists `deepseek/deepseek-v4.1-flash-1017` (created 2026-10-17); DeepSeek's
own endpoint is up, supports tools, and costs $0.15 / $0.60 per Mtok, as in `engines.toml`.
Never called: no OpenRouter row in any ledger, and `budget.approved.toml` funds Anthropic only.
Whether that endpoint accepts `data_collection: "deny"` is still unchecked (intent A1's W1 spike).
**Corrected** Claude's stack summary shortened that ID to `deepseek/deepseek-v4.1-flash`, which
is a different OpenRouter model; the repo already used the 1017 ID everywhere, so nothing changed.
**Decided** Kaan starts a model study: the same work Haiku did, on the other engines, then a
comparison. Option A, the full protocol for each model: dev untuned, run 0 of every row, runs
1 and 2 of P and S, the health-blind check. Turned down: B (only P and S, one run each) and C (B
on every model first, then the rest of A). One model finishes before the next starts, in this order:
`gpt-6-luna`, `deepseek-v4-1-flash-1017`, `mimo-v2-6-flash`, `qwen3-8-flash`, `glm-5-3-flash`,
`qwen3-5-4b-local`. The project itself must not change. This revives SC7, which A2 moved to
stretch, so it needs its own intent and prereg.
**Checked for the plan** `git diff eval-v2 HEAD -- src` changes only result-path strings
(`test-v1` to `test-v2`). `refuse_test_run` checks only that `prereg.md` and the tag `eval-v2`
exist. `_report` reads health-blind runs from `hb-<slug>-r0` under the runs root, so each model
needs its own root (`runs/models/<engine>/`) or Haiku's folders mix in. `.gitignore`'s
`runs/*/traces/` misses nested folders and would let about 250 MB of traces per model into git;
`runs/**/traces/` is the one existing line the plan changes. The v2 run script was never
committed. Ollama and Pi are not installed.
**Estimates, unmeasured** From Haiku's tokens times each engine's price: about $75 in all ($55 to
$100, as tokenizers differ), about a day per remote model, three to five days for the local one.
Each amount still needs Kaan's yes before anything is spent.
**Decided** Adapter bugs, option (a): fix only `src/medivade/llm/adapters/chat.py`,
`responses.py` or `src/medivade/llm/transport.py`, after a failing test, with `anthropic.py`
untouched; each fix is a dated prereg deviation and the model restarts at its spike. Turned
down: (b) fix nothing and report the model as not run; (c) stop and ask on each error. A
model's own behaviour is never fixed.
**Changed setting** Kaan turned off idle compaction: `"idleCompaction": false` in
`~/.claude/settings.json` (backup in `~/.claude/backups/`). Compaction when the context fills is
still on.
**Estimated** Haiku's mean tokens per row in `runs/results/test-v2/report.json`, times the 2,212
task-runs of the full protocol (85.0M input, 6.1M output), predict $11.54 for Haiku against
the $11.42 it spent. For the six engines: $72.93 expected, caps proposed at 1.4 × that ($108).
**Decided** Kaan put the model study on hold and asked for two things: rewrite the proposal into
the instructor's format (up to 3 pages), with the model study as a further development, before
asking the instructor about it; and save the study's planning now. The draft intent was
committed with its stage outline so it survives the session.
**Decided** Kaan approved `plan/proposal-format.md`, including its one test change:
`test_latex.py`'s typed-number scan reads the "5.3" of GLM-5.3-Flash as a result, so `GLM-`
joins the `Haiku~` exception.
**Did** The proposal in the instructor's format (`plan/proposal-format.md`, all steps):
- `proposal.tex` rewritten:
  - the brief's eight items as subsections of the methodology;
  - a literature review drawn from `related.tex`;
  - a dataset section;
  - the model study as II-G, planned and not approved.
- `refs.bib` gained three dataset sources, each opened at its URL with TLS verification on: the
  TDB 2026 tariff, Law 6502 and BDDK 11152.
- `test_latex.py`'s typed-number scan gained a `GLM-` exception; its new assertions failed before
  the change.

**Decided** Kaan: references do not count toward the 3 pages. Measured cuts on temporary copies
could not fit them without losing the equations or the limitations.

**Verifier 11** (fresh context, read-only) found claims stronger than their sources, all fixed in
the proposal:
- dental prices said to follow the tariff, though three implant items are synthetic;
- "no public dataset" stated without a hedge;
- pre-registration "before the test runs", which holds only for this version's runs;
- "the best plan", where the source has the cheapest plan the solver finds;
- the ablations said to isolate the loop;
- the health-blind envelope and KVKK sentences;
- a generalisation from one benchmark;
- four model-study details against the intent.

**Checked**
- The body ends on page 3, and the references fill page 4.
- No overfull box and no undefined reference.
- The paper still builds at 10 pages with the new `refs.bib`.
- Gate: 576 passed; mypy, ruff and format all clean.

**Didn't work**
- mevzuat.gov.tr hung on a plain `curl`. With `-A 'Mozilla/5.0'` and `--max-time` it answered
  at once.
- Parallel Bash calls share one shell, and a `cd` in one of them broke a build in another. Use
  absolute paths.

### 2026-10-20 — eval-v2 reported; verifier 9's findings closed; v1 archived
**Did** The eval-v2 results went into the report, the app, the paper and the proposal
(`75df5ea`, `d405839`, `b685a14`). v1 moved to its own archive, local and a private GitHub repo,
with its traces and live runs (`b56be81`, archive `ca9968e`); the main repo's v1 asset and the
`eval-v1` tag were deleted. Verifier 9 found five overstated paper claims (where P and S fail,
"before any test run", unseen phrasings "never used for tuning", prompts "only translated");
fixed in `3cfad9f`, with dated corrections in `prereg.md` (`ac54bca`) and the last renames
(`c8ceb78`). Verifier 10 checked those fixes: the substance held, but it found a reassurance
backed by the wrong count (intake-slot failures cannot show harm from questions about unstated
budgets), 74 kurus questions, not 75, causes stated as fact, and "about equally often at the
pathway" true only in run 0; fixed the same day.
**Why** Kaan asked for nothing Turkish in the main places, with a copy kept apart for later
comparison.
**Lessons**
- The English catalog search words were written with the unseen test phrasings in view, so the
  seen/unseen split is not held out for catalog search or R. Write held-out text after, and
  apart from, anything that matches it.
- R-gold is not an oracle: its fixed relaxation order fails `dev-020` (v1 too).
- In zsh, `echo ======` is a filename expansion error; quote it.
**Checked for Kaan** Only `claude-haiku-5-5` was ever called (every spend ledger; `ui/live.py`
hard-codes it); the other seven engines in `engines.toml` were never used. P's Holm p is absent
because P is the reference row; P − plan's 0.345 × 2 = 0.690, and S's 0.418 is raised to 0.690
because Holm values may not fall along the sorted order.
**Stopped at** Clean: Kaan clears the context and resumes on 2026-10-21 with Next above.

### 2026-10-19 — Medivade in English; eval-v2
**Did** Kaan asked to remove the earlier working name and anything Turkish from the whole project
and chose to make the system itself English. Steps 1–7 of `plan/english-system.md`:
- the name and the early project-selection files out (`8c9dd1a`);
- `_tr` fields and the annual-cost-rate tool renamed (`3585e1a`);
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
