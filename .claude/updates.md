# Updates — DSAI 582 Agentic AI (final project: Medivade)
_Where this project stands. CLAUDE.md holds how it works._

## Now
- **Running since 2026-12-12 16:28 on AC power** (deviation 14, 16:26 to 16:28, a stop on a
  low battery, was the latest pause). Process groups: `local` 61904, `openrouter` 61928. If the
  queues stop or the Mac shuts down, see Next 0.
  - **The charger or its cable seems faulty:** the charger has failed to register several times
    since 2026-12-10.
  - At the pause, local was in off run0 (NoTools 116/200; R and R-gold left). GLM was in off
    repeats (P run 1 142, P run 2 149, S run 2 11); its on dev and on run0 were done.
  - GLM's loops both kept an edit in round 3: P 39 to 43, S 42 to 50. So GLM runs its full on
    condition.
  - Check AC power first: the charger has dropped out several times.
  - At the pause, local was in off run0 (P, P-plan, P-feedback and P-solver done; S 15/200), and
    GLM in off run0 (P 118, P-plan 108, P-feedback 136).
  - Check AC power first: the charger dropped out several times on 2026-12-10 and 12-11.
  - At the pause, local was in off run0 (P-solver 144/200). Qwen was in on run0 (P-solver
    191/200, the rest done); its P loop kept an edit, so it runs its full on condition.
  - The charger connection was unreliable on 2026-12-10 evening; check AC power before
    restarting.
- **Finished (2026-12-09):** for all three, deviation 2 applied (no edit kept, so no on runs).

  | Model | Ended | Off reports | Spend (recorded) |
  |---|---|---|---|
  | Haiku | 02:32 | none (Haiku's off condition is eval-v2) | $2.47 of $29 |
  | GPT-6 Luna | 05:17 | test and dev written; coverage 200/200 and 20 blind cases | $2.68 of $45 (cache writes undercounted; the dashboard is the reference) |
  | DeepSeek | 07:25 | test and dev written; coverage 200/200 and 20 blind cases | $4.56 of $64 |

- **MiMo, done 2026-12-10 19:03,** with its full on condition. Both loops kept an edit: P 38 to 43
  (`planner.md`), S 36 to 40. Off and on reports were written, each covering 200/200 test tasks
  and 20 blind cases. $5.23 of $53.
- **All six remote models are done (2026-12-12 18:53); the OpenRouter queue has ended.**

  | Model | Loops kept an edit | On condition | Spend (recorded) |
  |---|---|---|---|
  | Haiku | no | skipped (deviation 2) | $2.47 |
  | GPT-6 Luna | no | skipped (deviation 2) | $2.68 (cache writes undercounted; OpenAI dashboard is the reference) |
  | DeepSeek | no | skipped (deviation 2) | $4.56 |
  | MiMo | P and S | ran | $5.23 |
  | Qwen | P | ran | $23.26 |
  | GLM | P and S (S 42 to 50) | ran | $17.08 |

  - Recorded total: $55.28 of the $317 of caps.
  - OpenRouter itself reports $42.78 against our $50.13 for its four models: the ledgers err
    high, as designed (A14).
  - Every model with runs has its off reports; the three with an on condition have their on
    reports.
- **Still to run: only the local model** (group 61904).
  - Its off run0 finished 2026-12-12 at about 19:30, all 8 rows × 200, so its off P-against-S
    test has its data.
  - Its P loop started then; the S loop follows (A12). At about 3 to 7 min per task each loop may
    take a day or more, so its on condition will likely not be reached by the cut-off,
    2026-12-17 18:00. At the cut-off: stop it (`kill -INT`), run `study report` for local's
  conditions with runs, then `study compare --cut-off` (Next 5).
- **Schedule (estimate from measured speeds, counted from the restart):**
  - MiMo, Qwen and GLM: about 6 to 8 h each, plus about 4 h for any model whose loop keeps an
    edit;
  - local off run0: about 2 days; local then runs on until the cut-off, 2026-12-17 18:00.
- **How the queues run:**
  - Launcher: `tools/study_queue.py` at `31224b9`, which applies deviation 2.
  - Logs: `runs/models/queues/<queue>.log`.
  - Stop a queue: `kill -INT -<pgid>`, never `kill <pid>`.
  - Restart a queue (it resumes): `uv run --env-file .env python tools/study_queue.py start
    <queue>`. Finished models and a passed spike are skipped.
  - The launcher commits under `runs/` by itself. It does not push; Claude pushes.
  - The watch: run `python3 -I tools/watch_queues.py` under Claude Code's Monitor tool, re-armed
    every 30 minutes. It prints one line for each of these:
    - a `STOPPED` line, a failed commit or a non-zero `END` line;
    - a model ending, or a dev run ending;
    - a new spike;
    - a queue's process group gone;
    - a new commit on `main`;
    - a change of power source.

    Its state is in `runs/models/queues/watch_state.json`.
- **This Mac must stay on AC power, lid open, while queues run.** On 2026-12-09 it hibernated at
  1% battery from 00:33 to 01:43 (deviation 3). `caffeinate` cannot prevent that.
- **Kaan's decisions, 2026-12-09:**
  - The queues stay parallel. One model end to end first would save no money, because the caps
    are per model, and the prereg counts any change after seeing results as a deviation.
  - **Deviation 2:** a model whose loops kept no edit does not run its on condition. Its off
    stages still run, and `skipped.json` records why. The +4 keep rule cannot be met from 47/50
    upward.
  - `test_freeze.py`'s allowed list gains `evaluation/latex.py` (A15), on `feat/paper-models`.
- **Frozen code:** tag `eval-models` = `a13285f`, and the gate reports open. Gate at `31224b9`:
  814 passed; mypy (`src tests`, `tools/study_queue.py`, `tools/watch_queues.py`), ruff check and
  format clean.
- **Ollama:** `ollama serve` (PID 64850 since 2026-12-08 15:30), `OLLAMA_CONTEXT_LENGTH=16384`,
  log `~/.ollama/serve.log`. A shutdown stops it. Restart it with that variable set (`brew
  services` would not pass it).
- **Deadline 2026-12-20:** a GitHub link (the repo is still private), a video of at most 5
  minutes, the IEEE article. Run cut-off for the paper: 2026-12-17 18:00. Viva date not announced.
- **eval-v2** (tag `eval-v2`): P 176/200, S 182/200, not significant. The paper (10 pages) does
  not yet mention II-G.

## Next
0. [ ] **Resume after the pause** (or after a shutdown):
   1. Plug the Mac in, lid open; `pmset -g batt` says AC power.
   2. If `curl -s localhost:11434/api/version` does not answer, run `OLLAMA_CONTEXT_LENGTH=16384
      nohup ollama serve >> ~/.ollama/serve.log 2>&1 &` and check that `qwen3.5:4b` is listed.
   3. Check that the shell exports no API key (key names only) and that `guard.refusal` is
      `None`.
   4. Run `uv run --env-file .env python tools/study_queue.py start local`, then the same for
      `openrouter`.
   5. Add the restart time to the newest pause deviation in `prereg-models.md` (deviation 14,
      the pause at 2026-12-12 16:26), commit and push.
   6. Watch with `tools/watch_queues.py`.
1. [ ] **Each check (at least daily):**
   - `ps -o pid,ppid,pgid -g <pgid>` for each queue;
   - `grep -E 'STOPPED|FAILED|refused|stopped by' runs/models/queues/*.log`;
   - trace counts per folder, and the ledger totals (`runs/spend/models-*.jsonl`) against the
     caps;
   - the provider dashboards reconciled. GPT-6 Luna's recorded spend can undercount its cache
     writes; OpenAI's dashboard is the reference (prereg, "Price checks before the first paid
     calls");
   - `git push` of the launcher's commits;
   - traces as a release asset only with Kaan's yes.
2. [ ] **`model_error` triage** after each model's off dev run. GPT-6 Luna's and DeepSeek's dev
   and run0 traces held no `model_error` and no `too_large` (checked 2026-12-09 01:55).
   - Local off dev, read 2026-12-09 07:30: 0 `model_error`; 19 `too_large` (NoTools 17/22,
     S 2/22). Every note reads "estimated N input tokens > ceiling 12384": the registered failure
     by construction (spec C6), not an adapter fault.
   - MiMo off dev, read 2026-12-09 08:02: 0 `model_error`, 0 `too_large`.
   - Qwen off dev, read 2026-12-10 19:28: 0 `model_error`, 0 `too_large`.
   - GLM off dev, read 2026-12-11 18:10: 0 `model_error`, 0 `too_large`. **Every model's dev
     triage is done.** read every `model_error` note
   (the prereg's rule). The queue does not pause for it (decision 3 of the launcher plan). A
   parse bug means: stop that queue, follow the adapter policy (worktree, failing test, fix,
   listing in the prereg back to back), delete that model's `spike.json`, set its runs aside,
   and restart the queue.
3. [x] **Re-plan** after DeepSeek's off dev run: done 2026-12-09 (Now, the schedule estimate).
   MiMo's, Qwen's and GLM's speeds are still unmeasured.
4. [ ] **A queue that stopped** (`STOPPED` in its log): read the reason, fix or record it (any
   stop of a batch is a prereg deviation), then `start` it again. A model ended at its cap
   resumes only after a cap raise Kaan approves, and only once its `queue.json` is deleted.
5. [ ] **At the cut-off, 2026-12-17 18:00:** stop each queue with Ctrl-C in its terminal or
   `kill -INT -<pgid>`, never `kill <pid>`; `study report` for every condition with runs; `study
   compare --cut-off`.
6. [ ] **The paper (A15):**
   - **Built, not merged:** the study's keys and tables in `evaluation/latex.py` (plan step 28),
     on branch `feat/paper-models` (`f543800`, worktree `.claude/worktrees/paper-models`).
     - `medivade paper --study runs/results/models` also writes `numbers-models.tex` (`models.*`
       keys), `table-models.tex` and `table-tests.tex` once `summary.json` exists.
     - The worktree gate passed: 819 tests; mypy and ruff clean.
     - Merge it only after the local model stops: every study run checks that the code equals the
       tag.
     - `test_freeze.py`'s allowed list gained `evaluation/latex.py`. Prereg A15 allows that file,
       but the list had not carried it (Kaan to note).
   - **Still to do:** `\input{generated/numbers-models.tex}` in `main.tex`; the study in the setup,
   results, threats (futility likely with +4 on 50 held-out tasks and P near 90%; the champion's
   score never re-measured; local NoTools `too_large` by construction; S near the local ceiling;
   DeepSeek on DeepInfra FP8) and reproducibility; the README.
7. [ ] **Kaan:** repository access for the grader; the video (Claude drafts its outline); submit
   by 2026-12-20.
8. [ ] **Still open from October:** `repro.tex:19` says 264 regenerated tasks where the files hold
   262; the novelty paragraph in `related.tex` (from line 31); the three overstated paper
   sentences below; Kaan's list (read the paper, a demo rehearsal, the wording review,
   `/security-review` on `8e827fc` and `fcd33f2`, the paper's author block).

## Open questions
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

### 2026-12-09, day — Two pauses for moving the Mac; MiMo's loops keep edits
**Did**
- **Deviations 4 and 5:** the queues were stopped with SIGINT while Kaan moved the Mac (08:47 to
  09:36, then 17:43 to 20:55). Each restart resumed cleanly.
- `tools/watch_queues.py` moved from the scratchpad, which a reboot clears, into the repo. It
  gained a `BATTERY LOW` event from 30% down.
- GPT-6 Luna and DeepSeek ended under deviation 2. MiMo's off dev triage is clean; local's off
  dev triage found 0 `model_error` and 19 registered `too_large`.

**Found**
- Each launcher restart re-makes the last finished model's final commit, because the queue log
  has grown. Harmless; it is noise in the history.
- 2026-12-09 22:57 to 2026-12-10 04:57: the watcher's expiry notice reached Claude only after six
  hours, so nobody watched. The queues ran on without a stop; MiMo's ledger shows no gap over
  2 minutes. Its persisted state reported the missed events on re-arm.
- 2026-12-10 04:55: a 143 s clamshell sleep (the lid closed briefly). Check for stops after it.

### 2026-12-09, night — Deviation 2, the battery hibernation, and a restart
**Did**
- **Deviation 2** (Kaan): when neither loop keeps an edit, the on condition is not run.
  - The prereg records it in `76e1122`, before the code that applies it.
  - The launcher applies it in `31224b9`: 37 tests, and five new mutants each fail a test.
  - `skipped.json` carries the reason, because the frozen `study compare` reports a missing on
    report as `skipped: <reason>` only through that file.
- **Deviation 3:**
  - the 70-minute hibernation on an empty battery;
  - the connection-error stops, which the runner and loops resumed on their own;
  - GPT-6 Luna's HTTP 400 "Request blocked." on NoTools `test-110`, which passed on resume;
  - all four queues restarted at 02:14 on `31224b9`.

**Why**
- Haiku's loops cannot keep an edit, because the champion's held-out count is never
  re-measured and 48 + 4 is more than 50. An on condition with eval-v2's prompts would only
  rerun off.

**Found**
- `study improve` has no stop for an unreachable keep: futility counts only rounds without an
  edit.
- Ruff now formats 254 files, not 229: the extra 25 are the loops' Markdown prompt files under
  `runs/models/`.

**Haiku, done at 02:32 (checked against the files):**
- Each loop: 3 reverted rounds, then 3 rounds with no edit, so futility. P's candidates scored
  48, 46 and 48 against 48; S's scored 43, 44 and 45 against 47.
- `instructions-on/p` and `/s` hash equal to eval-v2's; no `on` folder exists.
- `skipped.json` carries the deviation-2 reason.
- The launcher committed `2f30c8f` and `aff6b5c` (no traces), pushed.

**Stopped at** Three queues run on `31224b9`; the Anthropic queue is done. Step 28 is built on
`feat/paper-models`.

### 2026-12-08, evening — Access checks passed; the four queues run
**Did**
- **Access checks, all green:**
  - the three keys are in `.env`, and the shell exports none (the rejected `…NWgA` key is gone,
    so no `env -u OPENAI_API_KEY` prefix is needed);
  - Anthropic and OpenAI `/v1/models` answer 200; OpenRouter `/api/v1/key` answers 200 (limit
    $260);
  - Ollama is up, the gate is open, and the four-command gate passed with 777.
- **Kaan confirmed the credit and said go.**
- **Prices:**
  - OpenRouter's four pinned endpoints, and Haiku, match what was recorded. Two cache reads and
    Qwen's cache write are lower, and are now recorded in the prereg.
  - GPT-6 Luna's page lists cache writes at $0.125. The frozen OpenAI adapter counts OpenAI's
    `cache_write_tokens` at the $0.10 input price, so the recorded spend undercounts by at most a
    quarter of the uncached input cost: about $40 or less at the $32.08 estimate. This cannot be
    fixed inside the freeze (`engines.toml` is not listable in the guard), so the dashboard is
    the reference (`3876a88`).
- **The launcher,** `tools/study_queue.py`:
  - `5764c5d`: 26 tests, five mutants, a real-process SIGINT check, and a live price check.
  - An independent checker then found five problems, fixed in `a8ddae0` (33 tests, 11 mutants
    each failing a test): a failed final commit only logged and never retried; a failed copy
    (the frozen runner exits 0); a restart after a recorded dev skip; two loops refusing each
    other on the account lock (now started 15 s apart); a strict price parser.
- **Starts:** the local queue at 23:34, restarted at 23:54 on the fix (prereg deviation 1,
  `524a04d`); the three paid queues at 23:54–23:55. All four spikes passed.

**Why**
- **The launcher commits `runs/models/<E>` itself** after the loops, since the prereg says the on
  instructions are committed before any on run, and Claude is not always there to do it. It
  commits again at the model's end, with the reports, the ledger and the logs.
- **No pause for `model_error` triage after dev:** a 4B model would idle the local queue every
  time.
- **Exit 5 is rerun three times, 15 minutes apart.**
- **`start_new_session=True`,** because macOS has no `setsid` command.

**Didn't work**
- A zsh `until` loop whose condition runs `exit 1` exits the whole shell.
- A test harness that does not reap its child keeps the process group listed (a zombie) and
  looks like a hung stop.

**Stopped at** All four queues run. DeepSeek's off dev run is the first OpenRouter dev run, and
its seconds per task decide the re-plan (Next 3).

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

**Stopped at** The code is frozen at `eval-models` (`a13285f`); no study run has started.
The next session begins with the access checks (Next 1), then, on Kaan's go, the launcher and
the four queues (Next 2).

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
