# Updates — DSAI 582 Agentic AI (final project: Medivade)
_Where this project stands. CLAUDE.md holds how it works._

## Now
- **Where things stand (2026-12-15 13:30):**
  - The six remote models are done.
  - **Both local loops ended by futility with no edit kept** (P 2026-12-12 23:57, S 2026-12-13
    04:59). Deviation 2 applied: the on condition is not run (`660ae88`, pushed).
  - **The local queue runs its off repeats again** since 2026-12-15 11:12 (process group 49142).
    It was stopped for the lid 2026-12-13 05:36–17:05 (deviation 16) and 2026-12-14 03:31 to
    2026-12-15 11:12 (deviation 17).
  - Left: P run 1 (20), S run 1, P and S run 2, then blind. About 31 hours of running at the
    measured pace (P about 3.2 min, S 2.6 min a task): **expected end around 2026-12-16
    18:00**, a day before the cut-off. Kaan, 2026-12-15: it runs to the end; no early stop.
  - **`plan/paper-additions.md` (approved 2026-12-15): part A is done** on the branch
    (`ac72dda`, `b8fb4be`): the fixed-pipeline table (Table VIII) and paragraph, two
    discussion sentences, and a future-work paragraph. Part B waits for the local queue's end.
  - The video and a Turkish guide are on the Desktop.
  - **One decision is pending** (Open questions): the video's voice.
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
  | local | 29.5 / 45.5 | none (starts 14, 23) | skipped (deviation 2) | $0 |

  - **P against S, Holm-adjusted:**
    - P is significantly ahead on no model;
    - S is significantly ahead off on Qwen3.8 and local, and on on Qwen3.8 and GLM.
  - **On against off:** none is significant; the smallest Holm p is GLM S at 0.313.
  - **Local `too_large`:** NoTools 146/200 and S 25/200 ended `too_large`. The harness's estimate
    of three characters to a token counts about 1/0.82 of Ollama's real count, so most of those
    requests would have fit. The registered rule was followed, and the paper says so.
- **Local (`qwen3-5-4b-local`), process group 49142 since 2026-12-15 11:12, on AC power:**
  - **The P loop ended at 2026-12-12 23:57 by futility,** with no edit kept. Its start was 14
    of 50 held-out tasks; it ran 3 rounds, rewrote its own file after round 3, and every edit
    was refused. The refusals:
    - the 4B Improver never kept a file's first line exactly, which the code requires;
    - rounds 1 and 3 also hit the estimated request ceiling (13,069 and 12,763 against 12,384).
  - This is evidence for the paper's "a weak model may also be a weak editor"; write it in at
    the cut-off.
  - **The S loop ended at 2026-12-13 04:59 by futility,** with no edit kept. Its start was 23
    of 50 held-out tasks; 3 rounds, all refused (the first-line rule in each; round 3 also over
    the estimated ceiling, 12,770 against 12,384); its own rewrite after round 3 made no edit.
  - **So the two `% Recheck` sentences change:** the on condition was "skipped" (deviation 2),
    not "not run by the cut-off". The local rows of `table-loops.tex` get a full start and
    final, not "cut off".
  - The off repeats started 2026-12-13 04:59; blind follows, then the queue's reports.
- **The paper, on `feat/paper-models`** (worktree `.claude/worktrees/paper-models`, head
  `b8fb4be`, pushed):
  - The gate is green (834 passed). `tectonic` exits 0 with no overfull box. 14 pages.
  - **Written:** setup, method, results (three generated tables), discussion and threats,
    repro, the abstract, intro and conclusion, related work (sources in `paper/litsearch.md`),
    the author block, the README's study commands, and `docs/rubric.md`.
  - **Code on the branch only:** `latex.py` reads `summary.json`, the loop logs, `cost.json`
    and (2026-12-15) each model's off report for P against P-plan (`read_transfer`,
    `table-transfer.tex`, keys `models.<engine>.off.P-plan.{diff,diffci,p,holm}`; seven mutants
    killed); `cli.py` gains `paper --models`.
  - **It merges into `main` only after the local model stops,** since the gate refuses `src/`
    changes. `main` is merged into the branch, never rebased, so no force-push.
  - **An independent read-only check** (2026-12-12) found every number right and about ten
    claims too strong. All are fixed (`5831007`).
- **Records on `main`** (head `660ae88` before this checkpoint):
  - `prereg-models.md`:
    - deviations 1–17 (15: GPT-6 Luna's cost from our data; 16 and 17: the local queue
      stopped for the lid and restarted);
    - notes: the provisional comparison, and A15 widened to the loop logs.
  - `tools/gpt_cost.py`, with `runs/results/models/gpt-6-luna/cost.json`.
  - `plan/final-submission.md` (approved 2026-12-12; steps 1–12 done; steps 13–15 replaced by
    `plan/paper-additions.md` part B).
  - `plan/paper-additions.md` (approved 2026-12-15; part A done).
- **The video is built (2026-12-12):** `~/Desktop/Medivade-video-4m59s.mp4`, exactly 299.000 s,
  1920x1080 H.264 and AAC, with captions burned in and an `.srt` beside it.
  - Source: `tools/video/script.md`, with 1,240 words in nine scenes, voiced by macOS Samantha.
  - Builder: `tools/video/build.py` (`15e54f2`). It records the app headlessly over Chrome's
    DevTools protocol, with one live run of P ($0.0056, `46d4b98`), and renders the paper's
    figure and tables.
  - The README's video section points to `tools/video/`.
  - Kaan has not watched it yet; whether it is understandable is his judgement.
  - Its builder has no option yet to take Kaan's own voice in place of `say`. The video plan
    said it had one; that was wrong, and adding it would take 45–60 minutes.
- **On the Desktop only, outside the repo** (Kaan: save there, send nowhere):
  - `~/Desktop/Medivade-Proje-Rehberi.pdf` (2026-12-12): a 6-page Turkish guide for the
    presentation. It covers the system, the rows, the metrics, every model's success on every
    row, the loops, and likely questions with answers. Its sources are the committed reports;
    the HTML source was in the scratchpad.
  - `~/Desktop/Further-Developments.md` (2026-12-13): proposals with time estimates and risks.
    (a) and (3) are done on the branch (2026-12-15); (b) is part B of
    `plan/paper-additions.md`.
    - **(a)** The paper's Orchestrator-transfer finding: P-plan beats P on all six non-Haiku
      models, significantly within each model's own Holm family on MiMo (0.033), GLM (0.040)
      and local (0.0015). Across models the multiplicity is not corrected, so do not claim
      "systematic".
    - **(3)** A concrete future-work list.
    - (a2) a matrix table, (c) Kaan's voice, and (d) an "S with the action in code" ablation
      (excluded: Kaan wants no new model runs).
    - The option to stop the local model when its S loop ends.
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
   5. Add the restart time to the stop's deviation ("Restarted ... on the same launcher
      (`8900547`)", as in 13 and 14); if the stop was not planned, write a new dated deviation
      with what was in flight. Commit and push.
   6. Re-arm the watch.
1. [ ] **Each check:**
   - the process group is alive, and `grep -E 'STOPPED|FAILED|refused'
     runs/models/queues/local.log` finds nothing;
   - push the launcher's commits;
   - before committing any `runs/models/queues/*.log`, check that no `'user_id': 'user_` is
     left.
2. [ ] **When the local queue ends** (`queue done` in `runs/models/queues/local.log`, expected
   2026-12-16 around 18:00): `plan/paper-additions.md` part B, steps B1–B8. In short:
   1. Check and push the launcher's commit (its reports; every `log.jsonl` line parses; no
      `'user_id': 'user_` in the queue logs). No stop and no deviation.
   2. `uv run medivade study compare` (no `--cut-off`); commit and push `runs/results/models/`.
   3. Merge `main` into the branch; `uv run medivade paper`; diff the summaries; check the
      transfer table's local row; reread every significance sentence.
   4. The local sentences, the two `% Recheck` lines (`setup.tex`, `discussion.tex`) and the
      captions of Tables VII and IX.
   5. Merge into `main`; gate, tectonic, `git ls-remote`; a fresh read-only checker; this file.
   If the queue stops or fails before it ends, `plan/final-submission.md` steps 13–14 apply.
3. [ ] **After part B, rebuild the video's stills and assembly** (no cost): run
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
- **Decided (Kaan, 2026-12-15):** (a) and (3) go into the paper, (a) as a small generated
  table and a paragraph (`plan/paper-additions.md`); the local model runs to the end.
- **Pending:** keep the TTS voice in the video, or record his own?
- **No new model runs** (Kaan, 2026-12-13): nothing that runs a model again, or a new row.
- **The account id in git history (Kaan to decide):**
  - OpenRouter's `user_id` was committed in three queue logs before `02bfadf`.
  - It is redacted from `HEAD` since `02bfadf`, and the launcher redacts it since `8900547`.
  - Removing it from history needs a force-push. Claude recommends leaving it: the repo is
    private, and the id is an identifier, not a credential.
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

### 2026-12-15 — The fixed pipeline across models, and future work (plan part A)
**Did**
- Kaan decided: the local model runs to the end; add the P-plan finding as a generated table.
- `latex.py` `read_transfer` and `table_transfer` (`ac72dda`), the prose (`b8fb4be`).
- Branch gate: 834 passed; tectonic: no overfull box; 14 pages.
**Why**
- A table, not inline numbers: the claim "on all six" must be visible to the reader.
- Keys named `models.<engine>.off.P-plan.*`, as eval-v2's `P-plan.*`; the plan said
  `PvsPplan`.
**Didn't work**
- The new table first became Table VIII before the section's opening sentence named it, so the
  tables were cited out of order. Fixed by naming it in that sentence.
- `\paragraph{Future work}` in the conclusion printed a lone "a)"; it is `\emph{Future work.}`.
**Stopped at** part B, waiting for the local queue's end.

### 2026-12-12 night to 2026-12-13 — The video, the Turkish guide, the further developments
**Did**
- **The video:** `tools/video/` (`15e54f2`): a narration script, and a builder that speaks it
  with `say`, records the app headlessly over Chrome's DevTools protocol (one live run,
  $0.0056), renders the paper's figure and tables, and assembles exactly 299 s with burned-in
  captions.
- **The Turkish guide (6 pages):** written for the presentation, on the Desktop only.
- **`~/Desktop/Further-Developments.md`:** time estimates and risks; nothing started.

**Why**
- The video is made by code, not by screen recording: no permission is needed, nothing opens on
  Kaan's screen, and a change is a re-run.
- The guide and the further developments are on the Desktop only, at Kaan's request.

**Didn't work**
- **Fitting `say`'s rate by proportion:** duration does not scale linearly with the rate, so it
  oscillated. Bisection on the rate works.
- **The toggle in the live run:** clicking "Show how P worked on it" did not switch it, so the
  trace is shown from Replay instead, at no cost.
- **Choosing a case right after a run in Replay:** the rerun undid the choice. The case is now
  chosen only when it is not already shown.
- **Turkish letters:** written in `updates.md`, they turned `main`'s English-only test red
  between `f7da438` and `0fb66be`. The author's name in tools is written as HTML entities.

- **The local S loop** ended at 2026-12-13 04:59 by futility; deviation 2 skipped the on
  condition, and the queue moved on to its off repeats.

- **The local queue stopped** at 2026-12-13 05:36 with SIGINT for the lid (deviation 16), and
  restarted at 17:05: the Mac had stayed on battery from about 13:48, so the restart waited
  for AC power.

- **The local queue stopped again** at 2026-12-14 03:31 with SIGINT for the lid (deviation
  17), with P run 1 of its off repeats at 180 of 200.

- **Restarted** at 2026-12-15 11:12 on AC power.

**Stopped at** the local off repeats running again (expected end around 2026-12-16 18:00).
Three decisions pending (Open questions).

### 2026-12-08 to 2026-12-12 — The model study: build, freeze, runs, and the paper
**Did**
- **Build and freeze:** steps 0–27 (A1–A16); tag `eval-models` = `a13285f`.
- **The launcher** `tools/study_queue.py` (two independent checks):
  - the final commit and copy failures stop the queue;
  - a restart honours the skip rule;
  - parallel loops are staggered by 15 s;
  - logs are redacted.
- **The runs:** six remote models finished. The dev triage found 0 `model_error`.
- **The paper:** `plan/final-submission.md` steps 1–12 on `feat/paper-models`.
  - Provisional local numbers are on `main` (`162993b`). Neither command checks the gate or
    takes a lock.
  - The loop and cost keys come from the logs and `cost.json`, tested first.
  - The October fixes are done.
  - GPT-6 Luna's cost: `tools/gpt_cost.py`, deviation 15.
  - An independent check's ten findings were verified and fixed.

**Why**
- **Deviation 2 (Kaan):** the +4 keep rule cannot be met from 47/50, so a model with no kept
  edit would rerun its off prompts as "on".
- **Parallel queues (Kaan):** they save time, and the caps are per model.
- **The adapter fix (Kaan):** Ollama-only (proven byte-equal for OpenRouter); traces kept.
- **The prose is on the branch:** its `models.*` keys exist only there, and `\res` stops the
  compile on an unknown key.
- **Merge, not rebase:** a rebase would need a force-push.

**Didn't work**
- A general `chat.py` fix would also have changed OpenRouter requests in a rare case.
- `git cherry-pick -q` is not a flag.
- An `exit` inside an `until` condition ends the shell.
- A Monitor notice once arrived six hours late, so stop on battery at 35%.
- The scratchpad is cleared by a reboot, so the watcher lives in `tools/`.
- **The UTF-8 university name in the author block:** the Times font has no g with breve, so the
  LaTeX spelling is used and allowed by the English-only test.
- **OpenAI's dashboard:** the costs API needs an admin key (403), and the Chrome extension was
  not connected.
- **Running only a subset of the tests before pushing:** the full suite went red twice.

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
