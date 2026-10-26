# Updates — DSAI 582 Agentic AI (final project: Medivade)
_Where this project stands. CLAUDE.md holds how it works._

## Now
- **The instructor answered (received by 2026-10-26):** the proposal "looks good". He made two
  requests:
  1. **Verify the novelty claim** with Google Scholar, cross-checked with GPT and Claude. Done
     on 2026-10-26:
     - Kaan searched with the Claude desktop app.
     - Claude Code opened the four works it cited at their source.
     - Section I now reads: "We found studies that elicit preferences with a solver [9], [10]
       or test several agents against one [11], [12], but none that does both, and none on
       healthcare payment plans."
     - The record is in `paper/litsearch.md`. The closest work is ParetoChat, from
       2026-10-16: multi-agent, with a solver and elicitation, but no single-agent comparison
       and no healthcare.
  2. **Consider recursive self-improvement (RSI):** updating prompts, agent instruction files or
     coordination from evaluation feedback.

  He had no concerns on questions 2–4 (the references, the model study, the synthetic data). The
  demo date and the paper's page limit were not answered. The submission is due the night of
  2026-10-26.
- **A seven-model study, with self-improvement off and on, is planned and not approved**
  (Kaan, 2026-10-26).
  - **The design:**
    - Seven models: Haiku 5.5 and the six of `intent/model-study.md`, run one at a time.
    - Each model runs twice:
      - *off*: the eval-v2 protocol, unchanged; for Haiku it is already done;
      - *on*: P's instruction files are first improved by a loop in the style of Karpathy's
        autoresearch, then frozen.
    - That makes 14 conditions. The two conditions differ only in which instruction files P
      loads.
    - Nothing already run is rerun or overwritten.
  - **Kaan's choice, which he may change: option A.** The Improver is an agent built into
    Medivade. It runs on the same model as P, so each model improves itself. It is not Claude
    Code and not a stronger model.
  - **The recursive level is in the plan:** every few rounds the Improver also rewrites its own
    instructions from its record of kept edits.
    - Kaan chose this on 2026-10-26, after the section title became "Recursive Self-Improvement"
      at his request.
    - It is provisional, like option A.
  - **Still open:**
    - a loop for S;
    - the training and held-out sets;
    - the rounds, the margin an edit must clear, the analysis;
    - the caps.
  - **Dev and the pilot cannot be the held-out set** (verifier 12, 2026-10-26). The prompts were
    tuned on them, and P is near the ceiling there (dev 21/22, `prereg.md`; pilot 20/20 in v1).
    An edit could gain at most about one task.
  - **In the proposal as planned work:** II-G and the study paragraph of IV, plus `autoresearch`
    in `refs.bib`.
  - **Nothing is approved.** Before any step of this work, ask Kaan first (Kaan, 2026-10-26). That
    covers the intent, spec, pre-registration, plan, code, installs and any spend.
- **Medivade runs in English** (Kaan, 2026-10-19; `plan/english-system.md`, all 9 steps done).
  `tests/test_english_only.py` keeps tracked text English. Its exceptions:
  - the university's name;
  - one cited author's name;
  - Kaan's surname as the proposal's author (added 2026-10-26, with Kaan's yes);
  - the scan's own file, which lists the Turkish it looks for.
- **eval-v2 is complete and reported.**
  - Tag `eval-v2`; results in `runs/results/test-v2/report.{json,md}`.
  - P 176/200, S 182/200; the difference is not significant.
  - The paper (10 pages) and the proposal read it through `\res` keys.
  - `prereg.md` ends with dated corrections (2026-10-20).
- **v1 lives apart:** `~/Desktop/Medivade-v1-archive/` and the private repo
  `Medivade-v1-archive` (snapshot `34a36ab`, `traces-v1` asset, `live/`). The main repo's traces
  asset is `traces-v2-2026-10-19`; git history is unchanged.
- **The app:** six pages; `uv run --env-file .env medivade app` (http://localhost:8501).
- **Graph re-planning after feedback is not built** (Kaan, 2026-10-19); the paper says why.
- **The proposal is in the instructor's six-part format** (`plan/proposal-format.md`, done
  2026-10-24; `a6830f8`).
  - The parts: title; introduction and literature review; methodology and rationale, with the
    brief's items as subsections; dataset; expected results; references.
  - The body takes 3 pages and the references a fourth, which Kaan ruled do not count.
  - Subsection II-G holds the seven-model study with self-improvement, as planned work
    (2026-10-26).
  - The PDF is gitignored: `cd paper && tectonic -X compile proposal.tex`.
- **The model study is on hold.**
  - It is now the *off* condition of the seven-model study.
  - `intent/model-study.md` is a committed draft written before the self-improvement arm. It
    needs revising, with Kaan's yes, before any step.
  - Nothing is approved, installed or spent.
- **Nothing is running and nothing is uncommitted** (2026-10-26, pushed). Verifiers 9, 10 and
  11 are closed.

## Next
- [ ] **Kaan, today (2026-10-26):** read `paper/proposal.pdf` and submit before midnight.
  - The novelty sentence and both instructor comments are done in the proposal.
  - The paper's own novelty claim (`paper/sections/related.tex`) is unchanged. Match it after
    the submission.
- [ ] **After the submission, only when Kaan asks:**
  - The seven-model study first needs an intent: `intent/model-study.md` revised for the
    self-improvement arm, or a new one.
  - Then spec, pre-registration and plan, each approved by Kaan.
  - The model-study intent's own open questions are still open: the `.gitignore` change, at most
    three rows at once, the caps, and the 2026-10-17 data-egress approval.
- [ ] **Ask the instructor again:** the Week 14 demo date and the paper's page limit.
- [ ] **Kaan, any time:**
  - read the paper (the P vs S wording changed on 2026-10-24);
  - a demo rehearsal following the README;
  - the wording review of the English phrase list and catalog;
  - `/security-review` on `8e827fc` and `fcd33f2`;
  - the author block;
  - whether Claude fixes the three overstated paper sentences below.

## Open questions
- **Model study:** its open questions, with who answers each and by when, live in
  `intent/model-study.md`.
- **For the instructor:** in the email above.
- **FACTCHECK:** whether the TDB 2026 tariff is a binding minimum stays open. No rubric line
  depends on it.
- **Not fixed, noted (2026-10-24, verifier 11):** three paper sentences say more than their
  sources. They are corrected in the proposal, not in the paper.
  - `discussion.tex` says the dental prices follow a published tariff, but three implant items
    in `prices.toml` are synthetic.
  - `conclusion.tex:5` says the envelope "never moved with a health note"; what the data
    support is "no envelope computed twice ever differed".
  - `results.tex:157` reads per number, but faithfulness counts per explanation.
- **Not fixed, noted (2026-10-20):**
  - P asks some patients for amounts in kurus (Kaan: leave the frozen system, disclosed in the
    paper).
  - The English-only scan misses Turkish made only of unlisted words (a dictionary pass found
    none).
  - The offer summary's "Paid by: linked loan" amount includes the down payment, while the plan
    table's financed column does not.
- **Not fixed, noted:**
  - Two written cases made in the same second share an ID.
  - A live run cut off by a server stop leaves spend and no trace.
  - No test catches a broken 1 s refresh, Counter sent as Reject, a person-answered run being
    scored, or an empty request.
  - The prose scan cannot catch a bare integer typed as a result.
  - `scoring.py:129` counts a null `offer_plan_id` as an offer (frozen code).
- **Added to the global CLAUDE.md** (Kaan, 2026-10-26; backup in
  `~/.claude/backups/CLAUDE.md.2026-10-26-before-tail-rule`): "Never pipe a check into `tail`
  or any other filter: the pipe returns the filter's exit code, not the check's. Run it bare,
  or redirect its output to a file and read that." The habit had hidden the gate's exit code
  three times: `184e5e3`, `abae61c`, and mypy on 2026-10-26.
- **Proposed global CLAUDE.md lines, awaiting Kaan's yes:**
  - "Write each decision Kaan makes and each plan Claude presents to `.claude/updates.md` in the
    same turn, committed or not; the context can run out before the session ends." The context
    ran out before the log was updated on 2026-10-20, and again on 2026-10-24.
  - "Copy identifiers (model IDs, paths, commit hashes) verbatim from their source; never
    shorten them." (2026-10-24)

## Maybe for CLAUDE.md
- **Rubric line:** "Every planned item names its rubric line and its evidence; anything else is
  stretch." This needs Kaan's yes.
- **Commands:** checks `uv run pytest`, `uv run mypy --strict src tests`, `uv run ruff check .`;
  tasks `uv run medivade tasks generate`; runs `uv run --env-file .env medivade run --row <row>
  --split dev --budget budget.approved.toml --out runs/<name>` (R and R-gold need no budget),
  then `uv run medivade score runs/<name>`; rules `uv run medivade rules validate`.

---

## Log

### 2026-10-26 — The instructor's feedback; a self-improvement study planned into the proposal
**Did**
- `proposal.tex` II-G became "Further Developments: Self-Improvement on Seven Models".
- IV's study paragraph was rewritten.
- `refs.bib` gained `autoresearch` (Karpathy, GitHub). Its README and `program.md` were read
  on 2026-10-26.
- The body still ends on page 3, with no other section changed.

**Why**
- The instructor suggested RSI as the answer to question 1: a proposal that already has results
  in it.
- Kaan wanted it as a further development that overwrites nothing, shaped like autoresearch, and
  switched off and on across all seven models.

**Rejected**
- **Self-improvement during the test run.** Its feedback would come from the scorer's hidden
  truth, which a real deployment does not have, and results would depend on task order.
- **Claude's first plan:** RSI as the main development, the model study shortened, decisions
  D1–D6 in `plan/proposal-feedback.md`. Kaan's 7×2 design replaced it; the draft was never
  committed and was deleted.
- **Option (b), Claude Code as the researcher:** not self-improvement, and hard to reproduce.
- **Option (c), a stronger model as the Improver:** it weakens the "self".
- **Giving Haiku's improved files to the other models:** cheaper, but not each model's own
  improvement. It is an alternative, not the choice.

**Measured** from the existing scores, with no spend:
- P's three test runs solved 176, 177 and 174 tasks.
- Two runs of the same P disagree on 13–19 of the 200 tasks; for S, 17–27.
- So a keep rule must clear this noise. autoresearch's `val_bpb` has almost none.

**Rough cost (unverified):**
- the *off* condition: about $73 for the six models (from the intent);
- the *on* condition: about $14–28 per API model, about $100–145 for six;
- in all, about $175–220;
- the local model's speed is unmeasured.

### 2026-10-24 — The proposal in the instructor's format, with the model study
**Did** `plan/proposal-format.md`, all steps (`980d778`, `a6830f8`):
- `proposal.tex` rewritten in the six-part format Kaan pasted:
  - a literature review from `related.tex`;
  - the brief's eight items as subsections of the methodology;
  - a rationale;
  - the model study as II-G;
  - a dataset section;
  - expected results with the results so far.
- `refs.bib` gained the dataset's sources: the TDB 2026 tariff, Law 6502 and BDDK 11152. Each
  was opened at its URL with TLS verification on.
- `test_latex.py`'s typed-number scan got a `(?<!GLM-)` exception, approved by Kaan; its new
  assertions failed first.

**Decided** Kaan: the references do not count toward the 3 pages. Measured on temporary copies,
no cut short of the equations or the limitations fitted them.

**Verifier 11** (fresh context, read-only) found claims stronger than their sources, all
checked and fixed in the proposal:
- dental prices said to follow the tariff, though three implant items are synthetic;
- "no public dataset" stated without a hedge;
- "before the test runs", which holds only for this version's runs;
- "the best plan", where the source has the cheapest plan the solver finds;
- the ablations said to isolate the loop;
- the health-blind and KVKK sentences;
- a generalisation from one benchmark;
- four model-study details against the intent.

**Checked**
- The body ends on page 3.
- No overfull box and no undefined reference.
- The paper still builds at 10 pages.
- Gate: 576 passed; mypy, ruff and format all clean.
- bddk.org.tr served a verifiable chain to a plain `curl` this time.

**Didn't work**
- mevzuat.gov.tr hung on a plain `curl`; with `-A 'Mozilla/5.0'` and `--max-time` it answered
  at once.
- Parallel Bash calls share one shell, and a `cd` in one broke a build in another. Use absolute
  paths.

**Stopped at** Clean. Kaan sends the instructor email; the proposal is due 2026-10-26.

### 2026-10-24 — A model study planned, then put on hold
**Decided** Kaan starts a model study: the same work Haiku did, on the other engines, then a
comparison.
- **Option A,** the full protocol for each model: dev untuned, run 0 of every row, runs 1 and 2
  of P and S, and the health-blind check. Turned down: B (only P and S, one run each) and C (B
  on every model first, then the rest of A).
- **One model at a time, in this order:** `gpt-6-luna`, `deepseek-v4-1-flash-1017`,
  `mimo-v2-6-flash`, `qwen3-8-flash`, `glm-5-3-flash`, `qwen3-5-4b-local`.
- **The project itself must not change.** This revives SC7, which A2 moved to stretch.
- **Adapter bugs, option (a):** fixes go only into `src/medivade/llm/adapters/chat.py`,
  `responses.py` or `src/medivade/llm/transport.py`, after a failing test, with `anthropic.py`
  untouched. Each fix is a dated prereg deviation, and the model restarts at its spike. Turned
  down: (b) fix nothing; (c) stop and ask on each error. A model's own behaviour is never fixed.
- **On hold:** Kaan then put the study on hold until the instructor sees the proposal. The draft
  intent was committed with its stage outline (`9605b6b`).

**Checked for the plan**
- `git diff eval-v2 HEAD -- src` changes only result-path strings.
- `refuse_test_run` checks only that `prereg.md` and the tag `eval-v2` exist.
- `_report` reads health-blind runs from `hb-<slug>-r0` under the runs root, so each model needs
  its own root (`runs/models/<engine>/`).
- `.gitignore`'s `runs/*/traces/` misses nested folders (`git check-ignore` exit 1), while
  `runs/**/traces/` matches them.
- The v2 run script was never committed.
- Ollama and Pi are not installed. Disk: 22 GiB free.

**Estimated**
- Haiku's mean tokens per row in `report.json`, times the 2,212 task-runs of the full protocol
  (85.0M input, 6.1M output), predict $11.54 for Haiku against the $11.42 it spent.
- For the six engines: $72.93 expected. Proposed caps are 1.4 × that ($108 in all; GLM gets $3
  more for its reasoning tokens).
- Not measured: about a day per remote model, three to five days for the local one.

**Changed setting** Kaan turned off idle compaction: `"idleCompaction": false` in
`~/.claude/settings.json` (backup in `~/.claude/backups/`). Compaction when the context fills
is still on.

### 2026-10-24 — The P vs S null is called weak evidence; the dispatcher stays
**Did** `discussion.tex` now says the null is weak evidence of parity:
- both rows solved most tasks (as on dev);
- McNemar rests on the 16 + 22 tasks one row alone solved;
- no equivalence test was run, so the interval still allows S a lead of several points.

The heading reads "do not differ detectably"; the conclusion and the README's demo line no
longer say "about as many" (`d356142`).
**Why** "Level" and "about as many" read as an equivalence claim the study did not test.
**Decided** Kaan keeps the plain-Python dispatcher over LangGraph (spec v2 §2.10). LangGraph was
pinned in v1 but never imported by any commit.
**Checked**
- All 49,745 spend-ledger rows are `haiku-5-5` ($25.61).
- OpenRouter lists `deepseek/deepseek-v4.1-flash-1017`. Its DeepSeek endpoint is up, supports
  tools, and costs $0.15 / $0.60 per Mtok.
- Whether it accepts `data_collection: "deny"` is still unchecked.

**Corrected** Claude had shortened that ID to `deepseek/deepseek-v4.1-flash`, which is a
different model. The repo was already right.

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
