# Updates — DSAI 582 Agentic AI (final project: Medivade)
_Where this project stands. CLAUDE.md holds how it works._

## Now
- **Building proposal II-G: seven models, self-improvement off and on.** `intent/model-study.md`
  approved 2026-12-08 (scope: the full study; one model per account at once; S self-improves
  too; caps $317 in all). `spec/model-study.md` approved the same day, conflicts C1–C7 as
  option (a); `prereg-models.md` and `plan/model-study.md` approved the same day, the plan
  with amendments A1–A15. Now: the build, step 0 (report cmp baseline).
- **Deadline 2026-12-20** (instructor's announcement, `~/Desktop/DSAI582/announcements.md`): a
  GitHub repository link, a video of at most 5 minutes, an IEEE article. Viva date not announced.
  Cut-off for runs that go into the paper: 2026-12-17, 18:00.
- **eval-v2 is complete and reported** (tag `eval-v2`; P 176/200, S 182/200, not significant).
  The paper has 10 pages and does not mention II-G. The proposal was submitted 2026-10-26 (that
  build is `~/Desktop/proposal.pdf`); `paper/proposal.pdf` at HEAD differs by one clause.
- **Gate green at `e980d97`** (2026-12-08): `uv run pytest -q` 576 passed; mypy, ruff check and
  ruff format exit 0. **The repo is private** (`gh repo view`), so the grader cannot open it yet.

## Next
- [ ] **Claude, on Kaan's go:** step 27, the runs (local queue first, then Anthropic, OpenAI
  and OpenRouter side by side); a status each day; cut-off 2026-12-17 18:00.
- [ ] **Roadmap to 2026-12-20:** spec and prereg (Dec 10) → plan (Dec 10) → build, tag
  `eval-models` (Dec 11) → runs (Dec 12 to Dec 17, 18:00) → paper (Dec 17–18) → README, PDFs and
  video script (Dec 19) → submit (Dec 20).
- [ ] **Kaan:** repository access for the grader (public, or the instructor as collaborator).
- [ ] **Kaan, before the freeze:** top up OpenAI (cap $45) and OpenRouter (caps $243 in all).
- [ ] **Kaan:** record the video; Claude drafts its outline.
- [ ] **Settle `paper/sections/repro.tex:19`:** "42 of the 264 regenerated tasks", but the four
  task files hold 262 (22 + 200 + 20 + 20) and no record of the Linux run is in the repo.
- [ ] **Still open from 2026-10-26:** match the novelty paragraph (`related.tex`, from line 31)
  to the proposal's sentence; the three overstated paper sentences below; Kaan's list (read the
  paper, a demo rehearsal, the wording review, `/security-review` on `8e827fc` and `fcd33f2`,
  the paper's author block).
- [ ] **Compact this log** (over 400 lines; every entry is older than a month).

## Open questions
- **The model study, for the spec and prereg** (intent questions 6–11):
  - P−feedback and P−solver in the on condition: P's improved shared files with their eval-v2
    Planners (Claude recommends), since P never runs those Planners;
  - what the Improver sees of a failure (Claude: the trace and the scorer's reason only);
  - set sizes, rounds, keep margin, recursion interval, analysis;
  - a model that solves nothing on dev;
  - the local model's 12,384-token ceiling, and whether it runs past the cut-off for the viva;
  - traces as release assets, per model.
- **The held-out set cannot be dev or the pilot** (verifier 12): the prompts were tuned there,
  and P is near the ceiling (dev 21/22, `prereg.md`; pilot 20/20 in v1).
- **Noise:** two runs of the same P differ on 13–19 of the 200 test tasks, so a keep rule must
  clear that.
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
- **Not fixed, noted (earlier):**
  - Two written cases made in the same second share an ID.
  - A live run cut off by a server stop leaves spend and no trace.
  - No test catches a broken 1 s refresh, Counter sent as Reject, a person-answered run being
    scored, or an empty request.
  - The prose scan cannot catch a bare integer typed as a result.
  - `scoring.py:129` counts a null `offer_plan_id` as an offer (frozen code).
- **Proposed global CLAUDE.md lines, awaiting Kaan's yes:**
  - "Write each decision Kaan makes and each plan Claude presents to `.claude/updates.md` in the
    same turn, committed or not; the context can run out before the session ends." The context
    ran out before the log was updated on 2026-10-20, and again on 2026-10-24.
  - "Copy identifiers (model IDs, paths, commit hashes) verbatim from their source; never
    shorten them." (2026-10-24)

## Maybe for CLAUDE.md
The `/init` review of the project CLAUDE.md (2026-12-08) is paused; these are its candidates.
- **Stale line:** CLAUDE.md says "PyTorch or TensorFlow"; the project uses LLM APIs, OR-Tools
  CP-SAT, pydantic, statsmodels and Streamlit, and no assignment work lives in this repo.
- **Rubric line:** "Every planned item names its rubric line and its evidence; anything else is
  stretch." This needs Kaan's yes.
- **Commands:**
  - the gate, four commands: `uv run pytest -q`, `uv run mypy --strict src tests`,
    `uv run ruff check .`, `uv run ruff format --check .` (the README lists only three);
  - tasks: `uv run medivade tasks generate`;
  - runs: `uv run --env-file .env medivade run --row <row> --split dev --budget
    budget.approved.toml --out runs/<name>` (R and R-gold need no budget), then
    `uv run medivade score runs/<name>`;
  - rules: `uv run medivade rules validate`.
- **Rules the tests enforce:** English only; no YAML; the agents never import
  `medivade.groundtruth`; no `pages/` folder; every paper number a `\res` key.
- **Platform:** the task files regenerate byte for byte only on macOS on Apple silicon.
- **Standing facts:** Medivade runs in English (`plan/english-system.md`); the app is
  `uv run --env-file .env medivade app`; graph re-planning after feedback is not built (Kaan,
  2026-10-19); v1 lives in `~/Desktop/Medivade-v1-archive/` and the private repo
  `Medivade-v1-archive`.

---

## Log

### 2026-12-08 — The full model study approved, with the deadline known
**Did**
- Read the latest proposal and the instructor's announcements; the final project is due
  2026-12-20. Ran the four-command gate at `e980d97`: green.
- Rewrote `intent/model-study.md` for II-G in full; Kaan approved it with open questions 1–5
  answered yes (caps $317 in all; the 2026-10-17 data egress; Ollama through Homebrew and
  `qwen3.5:4b`; the `.gitignore` line; three rows at once inside a model).
- **The spec, approved the same day:** Kaan chose option (a) for all seven conflicts, which adds
  `replay.py` (agent attribution on non-Anthropic wire formats), `runner.py`, `trace.py` and
  `taxonomy.py` (malformed output and over-ceiling requests end a task, not the batch), the
  kept first line of each prompt, and `medivade run --resume` to the allowed changes.
- **`prereg-models.md`, approved the same day:** 50 train and 50 held-out tasks, 8 rounds,
  keep at held-out +4, recursion after rounds 3 and 6; two Holm families (on against off for
  P and S, 14 tests; P against S per model, 7 + 7); run 0 of both conditions before runs 1–2
  and the health-blind check. The train, held-out and instruction hashes go into the freeze
  commit, before the tag `eval-models`.
- **The plan, approved the same day,** with 15 amendments found by reading the code against
  the documents (an independent planning agent, each finding checked by Claude): split
  prompt folders `eval-v2/p` and `eval-v2/s`; unparsed responses recorded at worst-case
  cost (`client.py`); runs refuse unless the code equals the tag; spikes before the tag;
  the Improver's whole request under the ceiling; cut-off reports on tasks every row
  finished; Holm families over the tests that ran. OpenRouter's public endpoint list
  (2026-12-08) shows every pinned provider exists; Qwen3.8-Flash is now $0.113/$0.382.

**Why**
- **Full scope** is Kaan's choice over Claude's recommended medium scope (P and S run 0 off on
  five models, self-improvement on six, local model dropped, about $50), made after Claude's
  estimate that Full may not finish by the deadline because of the local model.
- **One model per account at once,** not one at a time as the proposal says: one at a time needs
  about 4.3 days nonstop for the remote models alone. Solver results do not depend on load
  (`solver/model.py:296-298`: deterministic time, one worker, fixed seed).
- **S self-improves too:** eval-v2 tuned P and S equally; without a loop for S, P-on against S
  would be confounded.

**Found**
- The repo is private; the paper never mentions II-G; `repro.tex:19` says 264 tasks where the
  files hold 262.
- Seven `proposal.pdf` copies sit on the Desktop. The submitted build is `~/Desktop/proposal.pdf`
  (2026-10-26 11:17); the copy in a Desktop folder named `21` is a one-page print.
- From a subagent survey, not run: the global `protect-tests.sh` pattern
  `(^|/)(tests?|__tests__|specs?|Tests)/` also matches this repo's `spec/` folder.

- **Build, 2026-12-08:** steps 0–11 done and pushed. The baseline report regenerates byte for
  byte; prompts live in `instructions/eval-v2/{p,s}` and every row reads them (marker test;
  three real eval-v2 traces replay byte-equal); error stops, replay formats, `--resume`.
- **Engine spike, 2026-12-08:** MiMo, Qwen3.8, GLM and the local qwen3.5:4b pass. Ollama
  0.40.21 was found already installed and pinned (14:05) with `qwen3.5:4b` pulled (14:08),
  not by this session; the server runs with `OLLAMA_CONTEXT_LENGTH=16384` (`~/.ollama/serve.log`)
  and served a 44,649-token prompt whole, so it does not cut under our 12,384 ceiling.
  GPT-6 Luna: HTTP 401, the OpenAI key in `.env` is rejected (Kaan to replace it).
- **DeepSeek host (Kaan, 2026-12-08):** DeepSeek's own host fails `data_collection: "deny"`
  (a project rule from A1, enforced by OpenRouter), so DeepSeek is pinned to `deepinfra/fp8`
  through the same OpenRouter key; reported as a design choice (spec section 5, prereg
  deviation 5, plan A16, and the paper's setup and threats). No DeepSeek-V4.1 without Flash
  exists on OpenRouter; V4-Pro is another, dearer model.

- **Build, later on 2026-12-08:** steps 12–17 done and pushed (`871fd57`..`4cc67d5`): `train` and
  `heldout` (50 each; R-gold 50/50); seven `budget.models-*.toml`; `medivade study run|spike|
  report|compare`. `study report` reproduces eval-v2's report byte for byte from its traces, and
  `compare` reproduces P against S p = 0.4177 exactly. Gate: 707 passed, mypy and ruff clean.
- **GPT-6 Luna:** spiked on the new key once `OPENAI_API_KEY` was unset: the session's
  environment still exports the old, rejected key (it wins over `--env-file`). Until Claude
  Code is restarted from a terminal without it, every paid command runs as
  `env -u OPENAI_API_KEY uv run --env-file .env ...`.

- **Build steps 18–25, 2026-12-08** (`eec2c99`..`2dc6627`): the Improver's write tool and seed
  `improver.md`, the digest, the agent, the resumable loop, `study improve`, and the freeze record
  in `prereg-models.md` held by `tests/test_freeze.py`. Two smoke rounds on Haiku ($0.161 of
  $0.25): the first had no failures to read and made no edit; the second, fed R's training
  failures, rewrote `clinical.md`, ran the candidate from its own folder (4 of 5 held-out
  against 5) and reverted it. Gate: 748 passed, mypy and ruff clean.
- **Found while smoking:** eval-v2's P solved all 10 hard training tasks; with +4 on 50
  held-out tasks and P near 90%, expect few keeps and early futility stops (a registered
  threat, not a bug).

- **Freeze, 2026-12-08:** two independent verifier passes before the tag. The first found 16
  problems (`089dc78`, `4f815d5`); the second found three blockers the fixes caused or left:
  the account lock had refused a model's second loop, which the prereg runs side by side; the
  wider gate would have refused a cap raise; `compare` crashed on a report without S
  (`694dbbb`, `a13285f`). Every fix has a test seen failing on its mutant. Gate 777 passed.
  **Tag `eval-models` = `a13285f`, pushed and read back from GitHub; the study's gate is open.**
- **How to stop a queue** (second verifier, measured): Ctrl-C in its terminal or
  `kill -INT -<pgid>` records every started run; `kill <pid>` orphans the runs unrecorded.

**Stopped at** The code is frozen. Next is step 27, the runs: Kaan confirms the top-ups and
says go; then the local queue starts first, and the three paid queues follow, each model with
its spike first.

### 2026-10-26 — The novelty claim verified; the proposal made final
**Did**
- **Section I's novelty sentence** now says only what the search found:
  - Kaan searched in the Claude desktop app.
  - Claude Code opened each of the four works it cited at its source: Lawless et al. 2024
    (Crossref), ParetoChat 2026, Ou et al. 2025 and Xu et al. 2026 (arXiv).
  - The four are in `refs.bib`, and `paper/litsearch.md` records the check.
- **II-G was retitled at Kaan's request**, first to "Recursive Self-Improvement on Seven Models",
  then to "Six New Models, and Recursive Self-Improvement On and Off".
  - The recursive level (the Improver rewrites its own instructions) moved from "still open"
    into the plan, so the title is true.
  - "The *off*/*on* condition" replaced a bare italic *Off*/*On*, which read as a typo.
  - autoresearch is credited "by Andrej Karpathy".
- **The byline names Kaan.** The English-only scan gained his surname as a proper name; a new
  assertion, seen failing first, shows that other Turkish letters are still caught.
- **The global `~/.claude/CLAUDE.md` gained the no-pipe rule** for checks (backup:
  `~/.claude/backups/CLAUDE.md.2026-10-26-before-tail-rule`). Piping into `tail` had hidden
  mypy's exit code that day.

**Verifier 12** (fresh, read-only) checked the RSI text. It found six problems, all fixed:
- "no prompt tuned" was false for Haiku;
- the "open" list hid the training set;
- dev and the pilot are near the ceiling, so they cannot judge edits;
- a grammar slip;
- "the conditions differ only in the files" was false for Haiku's earlier runs;
- McNemar with Holm was stated, though it was not Kaan's choice.

**Didn't work**
- The desktop app gave Lawless et al. as "art. 22", which is not in Crossref, so the entry leaves
  it out.
- Each addition pushed the body one line onto page 4. Each time, only Claude's own II-G phrases
  were shortened, never Kaan's sections.
- Git's `index.lock` appeared twice for a moment, probably an editor polling git. The retry
  passed, and nothing was deleted.

**Checked** in the final state:
- tectonic exit 0; 4 pages, with the body ending on page 3;
- `pytest` 576 passed; mypy, ruff and format all exit 0;
- the paper builds at 10 pages.

**Stopped at** the proposal is ready. Kaan submits it tonight.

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
