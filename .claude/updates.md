# Updates — DSAI 582 Agentic AI (final project: Medivade)
_Where this project stands. CLAUDE.md holds how it works._

## Now
- **Where things stand (2026-12-12 22:50):**
  - The six remote models are done.
  - The local model is in its P loop.
  - The paper is written with the results we have, on the branch `feat/paper-models`. It waits
    for the cut-off (2026-12-17 18:00) to add the local model's final state and merge.
- **The model study's results** (`runs/results/models/summary.md`; the local cells are
  provisional):

  | Model | P / S off (%) | Loops kept an edit | On condition | Recorded spend |
  |---|---|---|---|---|
  | Haiku 5.5 | 88.0 / 91.0 | none (starts 48, 47) | skipped (deviation 2) | $2.47 of $29 |
  | GPT-6 Luna | 84.5 / 80.0 | none | skipped | $2.68 ledger, $2.80 with cache writes |
  | DeepSeek | 87.5 / 94.0 | none | skipped | $4.56 of $64 |
  | MiMo | 82.0 / 81.5 | P 38→43, S 36→40 | P 78.0, S 85.0 | $5.23 of $53 |
  | Qwen3.8 | 75.0 / 86.0 | P 39→43 | P 76.5, S 86.5 | $23.26 of $61 |
  | GLM | 82.0 / 87.5 | P 39→43, S 42→50 | P 84.0, S 93.0 | $17.08 of $65 |
  | local | 29.5 / 45.5 | P loop running | not run by the cut-off (expected) | $0 |

  - **P against S, Holm-adjusted:**
    - P is significantly ahead on no model;
    - S is significantly ahead off on Qwen3.8 and local, and on on Qwen3.8 and GLM.
  - **On against off:** none is significant; the smallest Holm p is GLM S at 0.313.
  - **Local `too_large`:** NoTools 146/200 and S 25/200 ended `too_large`. The harness's estimate
    of three characters to a token counts about 1/0.82 of Ollama's real count, so most of those
    requests would have fit. The registered rule was followed, and the paper says so.
- **Local (`qwen3-5-4b-local`), process group 61904, on AC power:**
  - **The P loop ended at 2026-12-12 23:57 by futility,** with no edit kept. Its start was 14
    of 50 held-out tasks; it ran 3 rounds, rewrote its own file after round 3, and every edit
    was refused. The refusals:
    - the 4B Improver never kept a file's first line exactly, which the code requires;
    - rounds 1 and 3 also hit the estimated request ceiling (13,069 and 12,763 against 12,384).
  - This is evidence for the paper's "a weak model may also be a weak editor"; write it in at
    the cut-off.
  - The S loop started at 23:57 and measures its start first (100 tasks, about 6 hours).
  - **If the S loop also keeps no edit,** deviation 2 skips the on condition. The launcher then
    runs off repeats and blind, so the two `% Recheck` sentences change: "skipped", not "not
    run by the cut-off".
- **The paper, on `feat/paper-models`** (worktree `.claude/worktrees/paper-models`, head
  `d599c70`, pushed):
  - The gate is green (832 passed). `tectonic` exits 0 with no overfull box. 14 pages.
  - **Written:**
    - setup "The model study";
    - method "Self-improving instructions";
    - results "Seven models" with three generated tables (models, loops, tests);
    - two discussion paragraphs and five threats;
    - repro;
    - the abstract, intro and conclusion;
    - related work on self-improving instructions (APE, OPRO, Promptbreeder, autoresearch,
      checked at their sources in `paper/litsearch.md`);
    - the author block;
    - the README's study commands with a 5-minute video outline;
    - `docs/rubric.md`.
  - **Code on the branch only:** `latex.py` reads `summary.json`, the loop logs and
    `cost.json`; `cli.py` gains `paper --models`.
  - **It merges into `main` only after the local model stops,** since the gate refuses `src/`
    changes. `main` is merged into the branch, never rebased, so no force-push.
  - **An independent read-only check** (2026-12-12) found every number right and about ten
    claims too strong. All are fixed (`5831007`).
- **Records on `main`** (head `f7da438`):
  - `prereg-models.md`:
    - deviations 1–15 (15: GPT-6 Luna's cost from our data, not the dashboard; Kaan);
    - notes: the provisional comparison, and A15 widened to the loop logs.
  - `tools/gpt_cost.py`, with `runs/results/models/gpt-6-luna/cost.json`.
  - `plan/final-submission.md` (approved 2026-12-12; steps 1–12 done).
- **The video is built (2026-12-12):** `~/Desktop/Medivade-video-4m59s.mp4`, exactly 299.000 s,
  1920x1080 H.264 and AAC, with captions burned in and an `.srt` beside it.
  - Source: `tools/video/script.md`, with 1,240 words in nine scenes, voiced by macOS Samantha.
  - Builder: `tools/video/build.py` (`15e54f2`). It records the app headlessly over Chrome's
    DevTools protocol, with one live run of P ($0.0056, `46d4b98`), and renders the paper's
    figure and tables.
  - The README's video section points to `tools/video/`.
  - Kaan has not watched it yet; whether it is understandable is his judgement.
- **How the queues run:**
  - Launcher: `tools/study_queue.py` at `8900547`. It applies deviation 2 and redacts
    OpenRouter's `user_id` from logs.
  - Logs are in `runs/models/queues/<queue>.log`.
  - Stop a queue: `kill -INT -$(cat runs/models/queues/<queue>.pgid)`, never `kill <pid>`.
  - Restart (it resumes): `uv run --env-file .env python tools/study_queue.py start <queue>`.
  - The launcher commits under `runs/` but does not push; Claude pushes.
  - Claude's own commits on `main` take `runs/models/queues/git.lock` (`fcntl.flock`).
  - The watch: `python3 -I tools/watch_queues.py` under the Monitor tool, re-armed every 30
    minutes.
- **Power:** the charger connection is unreliable. Stop the queues cleanly at about 35% on
  battery (deviation 14).
- **Code:**
  - Tag `eval-models` = `a13285f`; the only change to frozen code is the listed fix `93d93d7`.
  - The study gate is open on `main`.
- **Ollama:** PID 64850, `OLLAMA_CONTEXT_LENGTH=16384`, log `~/.ollama/serve.log`.
- **Deadline 2026-12-20:** a GitHub link (the repo is private), a video of at most 5 minutes, the
  IEEE article.

## Next
0. [ ] **Resume after a pause or a shutdown:**
   1. Plug the Mac in, lid open; `pmset -g batt` must say AC Power.
   2. If `curl -s localhost:11434/api/version` does not answer, run `OLLAMA_CONTEXT_LENGTH=16384
      nohup ollama serve >> ~/.ollama/serve.log 2>&1 &` and check that `qwen3.5:4b` is listed.
   3. Check that the shell exports no API key (key names only) and that `guard.refusal` is
      `None`.
   4. Run `uv run --env-file .env python tools/study_queue.py start local`.
   5. Write a dated deviation with what was in flight and the restart time; commit and push.
   6. Re-arm the watch.
1. [ ] **Each check:**
   - the process group is alive, and `grep -E 'STOPPED|FAILED|refused'
     runs/models/queues/local.log` finds nothing;
   - push the launcher's commits;
   - before committing any `runs/models/queues/*.log`, check that no `'user_id': 'user_` is
     left.
2. [ ] **At the cut-off, 2026-12-17 18:00** (`plan/final-submission.md`, steps 13–16):
   1. Stop local with `kill -INT -<pgid>`, unless Kaan keeps it running for the viva. If it
      keeps running, the merge waits.
   2. Record the stop in the prereg.
   3. Run `uv run medivade study report --engine qwen3-5-4b-local --condition off`, and again
      with `--prefix dev`; the same for `on` if it has runs.
   4. Run `uv run medivade study compare --cut-off`.
   5. Commit `runs/models/qwen3-5-4b-local` (loop logs and rounds; check every `log.jsonl` line
      parses) and `runs/results/models/`; push.
   6. Merge `main` into the branch and run `uv run medivade paper`.
   7. Diff the provisional `summary.json` against the final one. Reread every sentence that
      reads a significance, since Holm depends on the family.
   8. Write the local-only sentences (its loops). Settle the two `% Recheck ... step 15` lines
      (`setup.tex`, `discussion.tex`) and the local rows of `table-loops.tex`.
   9. Merge the branch into `main`; run the gate, tectonic and `git ls-remote`; then a fresh
      read-only MS8 checker; then `updates.md`.
3. [ ] **After the cut-off, rebuild the video's stills and assembly** (no cost): run
   `uv run python tools/video/build.py stills` and then `assemble`, so that the loop table
   shows the local model's final rows. Run it once the branch is merged, or pass
   `--paper .claude/worktrees/paper-models/paper` before that.
4. [ ] **Optional, after the cut-off:** a recorded Linux count for `repro.tex`'s platform
   paragraph. Regenerate the tasks in a `linux/amd64` Docker container and diff them with the
   committed files. Docker Desktop is installed but not started, so as not to slow the local
   model.
5. [ ] **Kaan:**
   - watch the video (`~/Desktop/Medivade-video-4m59s.mp4`);
   - read the paper (`.claude/worktrees/paper-models/paper/main.pdf`) and review the wording;
   - give the grader repository access;
   - `/security-review` on `8e827fc` and `fcd33f2`;
   - submit by 2026-12-20.

## Open questions
- **The account id in git history (Kaan to decide):**
  - OpenRouter's `user_id` was committed in three queue logs before `02bfadf`.
  - It is redacted from `HEAD` since `02bfadf`, and the launcher redacts it since `8900547`.
  - Removing it from history needs a force-push. Claude recommends leaving it: the repo is
    private, and the id is an identifier, not a credential.
- Whether the local model keeps running past the cut-off, for the viva (Kaan, at the cut-off).
- **The author block** says "Institute **for** Data Science and Artificial Intelligence", as the
  course outline writes it. Kaan wrote "of"; switching is one line in `paper/main.tex`.
- **The page limit** for the paper is unknown. It is 14 pages now.
- **Proposed global CLAUDE.md line** (2026-12-12): "Before pushing, run the full gate, not a
  subset." The branch was red for two commits after only the paper tests were run.
- Traces as release assets, per model (Kaan's yes each time).
- **FACTCHECK:** whether the TDB 2026 tariff is a binding minimum stays open. No rubric line
  depends on it.
- **Not fixed, noted (2026-12-08, the launcher's independent check, lower priority):**
  - `study spike` turns exits 3 and 5 into 1 (`cli.py:547-551`), so a provider outage at a
    model's spike stops its queue instead of being retried.
  - `launch`, `start` and `openrouter_price` are checked only by scratch runs; `git_commit` and
    the stagger have tests.
  - `runs/models/queues/*.pgid`, `git.lock` and `runs/models/locks/` stay untracked, and are not
    ignored.
  - What `caffeinate` does on SIGINT is unverified; it does no harm either way.
  - The launcher does not know the cut-off (Next 2 stops the queue by hand).
  - The launcher's tests are in `tests/study/test_study_queue.py`, not `tests/` as the plan said.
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
- **The model study:**
  - Commands: `medivade study run|spike|report|compare|improve`.
  - A study command runs only from code equal to the tag `eval-models` (`medivade.study.guard`),
    one model per provider account at a time (locks under `runs/models/locks/`).
  - Paid commands read keys from `.env`, and the shell's variables win over it.
  - The queues: `uv run --env-file .env python tools/study_queue.py start <queue>`. The launcher
    is outside the frozen code, so mypy needs it named: `uv run mypy --strict
    tools/study_queue.py`.
- **Standing facts:** Medivade runs in English (`plan/english-system.md`); the app is
  `uv run --env-file .env medivade app`; graph re-planning after feedback is not built (Kaan,
  2026-10-19); v1 lives in `~/Desktop/Medivade-v1-archive/` and the private repo
  `Medivade-v1-archive`.

---

## Log

### 2026-12-12 — The paper written without waiting for the local model
**Did**
- **The plan:** `plan/final-submission.md` (Kaan approved). Steps 1–12 done.
- **Provisional numbers:**
  - the local off report and `study compare --cut-off` on `main` (`162993b`);
  - neither command checks the gate or takes a lock, so the queue was untouched.
- **Code on the branch:**
  - the loop table and keys read from the loop logs (A15 widened, Kaan);
  - the cost keys read from `cost.json`;
  - each tested first, and each seen failing on mutants.
- **Prose:** every section, as listed in Now.
- **October fixes:**
  - four overstated sentences corrected;
  - the novelty wording matched to the proposal;
  - "42 of the 262" replaced by what is verified.
- **GPT-6 Luna's cost:** `tools/gpt_cost.py`; deviation 15.
- **Checking:** an independent read-only check; its ten findings were verified and fixed.

**Why**
- **The prose is on the branch:** its `models.*` keys exist only there, and `\res` stops the
  compile on an unknown key.
- **Merge, not rebase:** a rebase would need a force-push.
- **Loop numbers as keys:** the prose may type no result number, and `summary.json` holds none
  of the loops.

**Didn't work**
- **The UTF-8 university name in the author block:** the Times font has no g with breve (U+011F),
  so the g was dropped from the printed name.
  The LaTeX spelling is now allowed by the English-only test.
- **Reading OpenAI's dashboard:** the costs API needs an admin key (403), and the Chrome
  extension was not connected.
- **Running only the paper tests after a change:** the full suite was red for two commits.

**Stopped at** the branch at `d599c70`, waiting for the cut-off (Next 2).

### 2026-12-08 to 2026-12-12 — The model study: build, freeze, runs
**Did**
- **Build and freeze:** steps 0–27 (A1–A16); tag `eval-models` = `a13285f`.
- **The launcher** `tools/study_queue.py`:
  - it went through two independent checks;
  - the fixes: the final commit and copy failures stop the queue; a restart honours the skip
    rule; parallel loops are staggered by 15 s; the price check is tolerant and covers cache
    writes; logs are redacted.
- **Step 28** (the study's `\res` keys and tables) is on `feat/paper-models`.
- **The runs:** all six remote models finished; local is in its loops. Every dev triage is done:
  0 `model_error` in any model; local has 19 registered `too_large`.

**Why**
- **Deviation 2 (Kaan):** the +4 keep rule cannot be met from 47/50, so a model with no kept edit
  would rerun its off prompts as "on".
- **The parallel queues (Kaan):** they save time and no money is lost (caps per model).
- **The adapter fix (Kaan):** Ollama-only, so no OpenRouter request changes (proven byte-equal in
  every message shape); traces kept.

**Didn't work**
- A general `chat.py` fix would also have changed OpenRouter requests in a rare case. It was
  scoped to Ollama after Kaan asked "only local?".
- `git cherry-pick -q` is not a flag.
- An `exit` inside an `until` condition ends the shell.
- A Monitor notice once arrived six hours late, so stop on battery at 35%, not 30%.
- The scratchpad is cleared by a reboot, so the watcher moved into `tools/`.

**Stopped at** local in its P loop (group 61904).

### Earlier (2026-10-12 to 2026-10-26)
- **The design that holds:** a hierarchical P (Orchestrator, Intake, Clinical, Credit, Planner,
  Compliance, Explainer); a plain-Python dispatcher with code guards (kept over LangGraph, Kaan
  2026-10-24); a CP-SAT solver with an infeasibility core; a feedback loop with a revision log,
  4 rounds and a futility stop; a rule-based patient; an oracle; an independent checker; 8 rows;
  McNemar with Holm, Wilson and Newcombe; an error taxonomy; a health-blind check; every paper
  number a `\res` key.
- **eval-v2 (2026-10-19/20):** the system moved to English (`plan/english-system.md`); untuned
  English dev P 21, S 21 of 22; `prereg.md` v2 with a $15 cap; tag `eval-v2`; P 176/200, S
  182/200 (McNemar p 0.418), written as weak evidence of parity (16 + 22 discordant tasks, no
  equivalence test). v1 lives in the private repo `Medivade-v1-archive`.
- **The proposal (2026-10-24/26):** the instructor's six-part format; II-G "Six New Models, and
  Recursive Self-Improvement On and Off" from the instructor's suggestion; the novelty sentence
  checked at its sources (`paper/litsearch.md`); submitted 2026-10-26 (`~/Desktop/proposal.pdf`).
- **Kaan's decisions:** rubric-first v2 (2026-10-18); a relaxed preference is softened, not
  dropped; a rule-based simulator; bundles stay; harder tasks; compound and negotiation kept
  after the pilot; equal tuning for P and S; step records in the trace; re-planning not built;
  adapter bugs fixed only in `chat.py`, `responses.py` or `transport.py` after a failing test
  (2026-10-24); the Improver built into Medivade on the same model, with a recursive level, and
  never during a test run, whose feedback would come from hidden truth (2026-10-26).
- **Claude's decisions (flag if wrong):** medicines are paid by card only; the oracle's order is
  red flag, then decline, then the solver; `pathway.build` is unpriced and `price.quote` prices
  it; `credit_assess` takes no arguments; `catalog_search` is not tuned on unseen phrasings.
- **Bugs worth remembering:** linked loans once priced without KKDF and BSMV; the last instalment
  carries kurus rounding; CP-SAT's assumption core is not minimal; the monthly-cap bypass through
  deferred months (`8e827fc`); `comply()` spinning forever (`fcd33f2`); `Toolbox.specs(())`
  returning every tool; Claude once shortened `deepseek/deepseek-v4.1-flash-1017` to a different
  model's ID.
- **Didn't work:** six LLM rows at once hit Anthropic's 500k input tokens a minute (at most three,
  one of them S); piping the gate into `tail` hid its exit code; zsh does not split an unquoted
  variable; the letter scan alone missed Turkish without Turkish letters (a dictionary pass found
  it); Chrome's `--screenshot` for Streamlit (drive Chrome over the DevTools protocol); a `pages/`
  folder (Streamlit runs it as navigation; use `ui/screens/`); a plain `curl` to mevzuat.gov.tr
  hangs (use `-A 'Mozilla/5.0'` and `--max-time`).
- **Lessons:** the English catalog search words were written with the unseen test phrasings in
  view, so that split is not held out for catalog search or R; R-gold is not an oracle (it fails
  `dev-020`); Streamlit's magic draws any bare expression, and `$…$` renders as LaTeX (`plain()`
  escapes it); tell verifiers which ports and PIDs to leave alone (one killed Kaan's server);
  parallel Bash calls share one shell, so use absolute paths.
- **Working habits:** see every new check fail on a mutant; rerun mutants after `ruff format`;
  delete `__pycache__` after each restore; measure numbers with the solver; macOS `sed` has no
  `\b`; tests share helpers through `tests/support/`; a test thread that may spin must be a daemon.
- **Environment:** under `uv run --env-file .env` the shell's variables win; Haiku 5.5 rejects
  temperature, top_p and top_k and runs with thinking disabled; bddk.org.tr omits its
  intermediate certificate (fetch GlobalSign's and verify; never `-k`); Kaan turned idle
  compaction off (`"idleCompaction": false`, 2026-10-24).
