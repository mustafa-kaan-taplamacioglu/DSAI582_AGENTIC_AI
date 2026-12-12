# Updates — DSAI 582 Agentic AI (final project: Medivade)
_Where this project stands. CLAUDE.md holds how it works._

## Now
- **The model study: all six remote models are done (2026-12-12 18:53); only the local model runs.**

  | Model | Loops kept an edit | On condition | Spend (recorded) |
  |---|---|---|---|
  | Haiku | no (futility) | skipped (deviation 2) | $2.47 of $29 |
  | GPT-6 Luna | no | skipped (deviation 2) | $2.68 of $45 (cache writes undercounted; the OpenAI dashboard is the reference) |
  | DeepSeek | no | skipped (deviation 2) | $4.56 of $64 |
  | MiMo | P (38 to 43) and S (36 to 40) | ran | $5.23 of $53 |
  | Qwen | P (39 to 43) | ran | $23.26 of $61 |
  | GLM | P (39 to 43) and S (42 to 50) | ran | $17.08 of $65 |

  - Recorded total: $55.28 of the $317 of caps.
  - OpenRouter reports $42.78 against our $50.13 for its four models (A14: the ledgers err high).
  - Every finished model has off reports (test and dev) in `runs/results/models/<E>/`, each
    covering 200/200 test tasks and 20 blind cases. MiMo, Qwen and GLM also have on reports.
- **Local (`qwen3-5-4b-local`), process group 61904:**
  - off dev and off run0 are done (all 8 rows × 200 by 2026-12-12 19:30);
  - its P loop started then, and its S loop follows (A12);
  - at about 3 to 7 min per task its on condition will likely not be reached by the cut-off,
    2026-12-17 18:00.
- **How the queues run:**
  - Launcher: `tools/study_queue.py` at `8900547`. It applies deviation 2 and redacts OpenRouter's
    `user_id` from logs before committing them.
  - Logs are in `runs/models/queues/<queue>.log`.
  - Stop a queue: `kill -INT -$(cat runs/models/queues/<queue>.pgid)`, never `kill <pid>`.
  - Restart a queue (it resumes): `uv run --env-file .env python tools/study_queue.py start
    <queue>`.
  - Restarts re-make the finished models' final commits (log growth only).
  - The launcher commits under `runs/` but does not push; Claude pushes.
  - The watch: run `python3 -I tools/watch_queues.py` from the repo under Claude Code's Monitor
    tool, re-armed every 30 minutes. It covers stops, model ends, commits, power and
    `BATTERY LOW`.
- **Power:** the charger connection is unreliable; since 2026-12-10 it has repeatedly failed to
  register or dropped out. Stop the queues cleanly at about 35% on battery (deviation 14). Never
  restart on battery without that safeguard.
- **Deviations during the runs, all in `prereg-models.md`:**
  1. the local restart onto the fixed launcher;
  2. no on condition when no loop kept an edit;
  3. the 70-minute battery hibernation, the connection-error resumes and GPT-6 Luna's blocked
     request;
  4–6 and 10–13. stops while the Mac was moved;
  7. the local model's request rejected for a null content;
  8. the Ollama-only adapter fix `93d93d7` (Kaan: traces kept, spike rerun);
  9. MiMo's provider connection reset, and the account-id redaction;
  14. the stop on a low battery.

  Each stop records what was in flight and when the queue restarted.
- **Code:**
  - Tag `eval-models` = `a13285f`. The only change to frozen code is the listed adapter fix
    `93d93d7`, and the study gate is open.
  - Gate at `93d93d7`: 818 passed; mypy (`src tests`, and both tools), ruff check and format
    clean.
- **Finishing the submission: `plan/final-submission.md`** (Kaan approved it on 2026-12-12). The
  paper is written now with the results we have, and the local model is added at the cut-off.
  - Steps 1–12 are done (2026-12-12): the code, the prose of every section, the October fixes,
    the README's study commands with a 5-minute video outline, and `docs/rubric.md`.
  - The provisional local off report and `summary.json` are on `main` (`162993b`; the prereg's
    notes say the cut-off rerun replaces them). Local off run0: P 29.5%, S 45.5%.
  - A15 now also covers the loop logs (Kaan, `9cb0b4e`).
  - Branch `feat/paper-models` (worktree `.claude/worktrees/paper-models`) is at `5831007` and
    pushed, with the gate green (829 passed). The paper compiles to 14 pages with no overfull box
    (underfull warnings remain).
  - An independent read-only check (2026-12-12) found every number right and about ten claims
    stronger than their sources. `5831007` fixes them, among them: the local `too_large`
    failures come from the harness's estimate of three characters to a token, which counts
    about 1/0.82 of Ollama's real count, so most refused requests would have fit.
  - Two sentences carry `% Recheck ... step 15` comments (`setup.tex`, `discussion.tex`); they
    assume that the local model is still running at the cut-off and never reaches its on
    condition.
  - `repro.tex`'s platform paragraph no longer types "42 of the 262" (no record of that Linux run
    is in the repo). It now says what is verified: the six task files regenerate byte for byte on
    macOS on Apple silicon, CP-SAT may pick another plan of equal cost elsewhere, and the
    committed files are the reference (Kaan, 2026-12-12: "write it informatively"). A recorded
    Linux count is possible after the cut-off: regenerate in a `linux/amd64` Docker container and
    diff. Docker Desktop is installed but was not started, so as not to slow the local model.
  - The author block is in (`4f068b1`). It says "Institute **for** Data Science and Artificial
    Intelligence", as the course outline writes it; Kaan wrote "of". City "Istanbul, Turkey"
    was added by Claude.
  - Branch head `e70c9e5`; the paper has 14 pages.
  - **Still unmet, Kaan said keep it (2026-12-12):** `prereg-models.md` (A14, GPT-6 Luna) says
    "the paper reports both figures", the ledger and the OpenAI dashboard.
    - The ledger says $2.6818 (29,266 records, 2026-12-08 20:54 to 2026-12-09 02:17 UTC).
    - OpenAI's own usage fields in the traces (`input_tokens_details.cache_write_tokens`, which the
      frozen adapter folds into input) total 4,720,715 cache-write tokens. That adds $0.118 at
      $0.125/M, for about $2.80.
    - The OpenAI costs API answered 403 (it needs an admin key), and the Chrome extension was not
      connected. So the dashboard figure must come from Kaan, from platform.openai.com/usage.
    - Then: a small committed record of both figures, read by `latex.py` as `\res` keys, and a
      sentence in the Costs threat.
  - At step 15, also check the local rows of `table-loops.tex`. On 2026-12-12 local P's loop was
    evaluating its start without a `log.jsonl` yet, so it showed "not run by the cut-off".
  - The branch merges into `main` only after the local model stops, since the gate refuses
    `src/` changes. All paper prose goes on the branch, because its `models.*` keys exist only
    there.
  - `main` is merged into the branch, never rebased, so it needs no force-push.
- **Ollama:** PID 64850, `OLLAMA_CONTEXT_LENGTH=16384`, log `~/.ollama/serve.log`.
- **Deadline 2026-12-20:** a GitHub link (the repo is private), a video of at most 5 minutes, the
  IEEE article. The paper's run cut-off is 2026-12-17 18:00.

## Next
0. [ ] **Resume after a pause or a shutdown:**
   1. Plug the Mac in, lid open; `pmset -g batt` must say AC Power.
   2. If `curl -s localhost:11434/api/version` does not answer, run `OLLAMA_CONTEXT_LENGTH=16384
      nohup ollama serve >> ~/.ollama/serve.log 2>&1 &` and check that `qwen3.5:4b` is listed.
   3. Check that the shell exports no API key (key names only) and that `guard.refusal` is
      `None`.
   4. Run `uv run --env-file .env python tools/study_queue.py start local` (the OpenRouter queue
      is done).
   5. Write a dated deviation with what was in flight and the restart time; commit and push.
   6. Re-arm the watch.
1. [ ] **Each check:**
   - the process group alive, and `grep -E 'STOPPED|FAILED|refused' runs/models/queues/local.log`;
   - push the launcher's commits;
   - before committing any `runs/models/queues/*.log`, check that no `'user_id': 'user_` is left.
2. [ ] **At the cut-off, 2026-12-17 18:00:**
   - stop local with `kill -INT -<pgid>` (unless Kaan decides it keeps running, for the viva;
     anything after the cut-off stays out of the paper);
   - `uv run medivade study report --engine qwen3-5-4b-local --condition off`, and again with
     `--prefix dev`; the same for `on` if it has runs;
   - `uv run medivade study compare --cut-off`;
   - commit and push `runs/results/models/` (`summary.json`, `summary.md`) and the deviation for
     the stop.
3. [x] **`plan/final-submission.md`, steps 5–12, on the branch** (done 2026-12-12; kept here for
   what the prose must cover):
   - the prose (WR-2): setup, method, results with the three tables, threats, repro, the
     abstract, intro and conclusion, related work;
   - the October fixes;
   - the README (WR-3) with a 5-minute video outline, and `docs/rubric.md`.

   The prose must cover:
   - the +4 keep rule's ceiling from 47/50;
   - deviations 1–14 (notably 2 and 8);
   - the local model's `too_large` failures, by construction;
   - DeepSeek on DeepInfra FP8;
   - GPT-6 Luna's cache-write undercount.

   Then steps 13–16 at the cut-off (Next 2): merge `main` in again, regenerate, write the
   local-only sentences, merge into `main`, the gate, tectonic, and an MS8 checker.
4. [ ] **Kaan:** repository access for the grader; the video (Claude drafts its outline); submit
   by 2026-12-20; read GPT-6 Luna's cost on the OpenAI dashboard.
5. [ ] **Still open from October:**
   - `repro.tex:19` says 264 regenerated tasks where the files hold 262;
   - the novelty paragraph in `related.tex` (from line 31);
   - the three overstated paper sentences (Open questions);
   - Kaan's list: read the paper, a demo rehearsal, the wording review, `/security-review` on
     `8e827fc` and `fcd33f2`, the paper's author block.

## Open questions
- **The account id in git history (Kaan to decide):**
  - OpenRouter's `user_id` was committed in three queue logs before `02bfadf`.
  - It is redacted from `HEAD` since `02bfadf`, and the launcher redacts it since `8900547`.
  - Removing it from history needs a force-push. Claude recommends leaving it: the repo is
    private, and the id is an identifier, not a credential.
- Whether the local model keeps running past the cut-off, for the viva (Kaan, at the cut-off).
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
  - The launcher does not know the cut-off (Next 5 stops the queues by hand).
  - The launcher's tests are in `tests/study/test_study_queue.py`, not `tests/` as the plan said.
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

**Stopped at** local in its P loop (group 61904); the next fixed point is the cut-off
(Next 2).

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
