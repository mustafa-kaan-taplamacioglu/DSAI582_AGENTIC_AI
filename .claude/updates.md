# Updates — DSAI 582 Agentic AI (final project: Medivade)
_Where this project stands. CLAUDE.md holds how it works._

## Now
- **Where things stand (2026-12-20, the deadline):**
  - **Kaan, 2026-12-17 evening: the submission email went to the instructor** (Kaan's report;
    Claude did not see the email).
  - **Kaan, 2026-12-20: the repo is PUBLIC** (`gh repo edit --visibility public`, read back
    PUBLIC). Without signing in, the repo page, the release page and both asset links answer
    206, and the PDF downloaded anonymously has the release's sha256. So the email's links open
    for the instructor now. This reverses the 2026-12-17 decision; Kaan confirmed after being
    told that the course outline (tag `submission`, 2 commits), the OpenRouter account id (3
    queue logs), the ku.edu.tr address on every commit and the Claude co-author lines are now
    public.
  - **2026-12-20, after the instructor's feedback (Next 4):** the paper (15 pages) names the
    harness, keys Table I and explains the solver; the app has Start here, a Results key, a
    model choice and a task-graph choice. The release's `Project_Paper_IEEE_Medivade.pdf` is now built from `ddf16ba`
    (134,228 B, 15 pages, sha256 `066985f2...`, downloaded back signed out, equal); the notes
    say so. **Kaan, 13:50: the tag `submission` moves** from `b921f69` to the commit that
    records this, so that the tag, the code and the PDF agree; the paper is unchanged since
    `ddf16ba`.
    The interval sentence fix of the morning (`e074ebf`) is in it.
  - **Kaan, 2026-12-17:** the final video is `Project_Presentation_Demo_Video_Medivade.mp4`
    (4:59; "this video is good"). It and the paper's PDF go into a GitHub Release `submission`,
    linked from the README's Submission section, and are not committed (43 MB; Kaan chose the
    release over a commit).
  - **The release `submission` exists** (read back 2026-12-17 17:03): tag `submission` on
    `b921f69`, not a draft; assets `Project_Presentation_Demo_Video_Medivade.mp4` (43,084,028 B,
    sha256 `33f66f03...`) and `Project_Paper_IEEE_Medivade.pdf` (130,410 B, 14 pages, built
    from `b921f69`, sha256 `7cf07911...`); both downloaded back and equal to the uploaded files.
  - **Kaan, 2026-12-17 evening:** the repo stays private (reversed 2026-12-20, above).
    `CourseOutline DSAI 582.pdf` (the
    instructor's document) is no longer tracked: it is ignored and stays on disk. Commits carry
    no `Co-Authored-By: Claude` trailer from now on: Kaan wants to be the only one in GitHub's
    contributor list. The 449 earlier commits keep it: Kaan chose not to rewrite history
    (below). `c45b0b9` only added the ignore rule (a commit with a pathspec took the file from
    the working tree); `c626eaf` untracked the file. The tag `submission` (`b921f69`) still
    holds it.
  - **History scan before the visibility question (2026-12-17):** no API key, token or private
    key in any commit; `.env` never committed; the eval-v2 traces release holds no key, account
    id or email. The OpenRouter account id is in three queue logs before `02bfadf` (9 lines);
    the id in `tests/study/test_study_queue.py` is a fake one.
  - **Read live at 10:40:** `uv run pytest -q` gave 835 passed; `tectonic paper/main.tex`,
    built into a scratch folder, gave 14 pages with exit 0. `HEAD` = `origin/main`; nothing runs.
  - **The model study is complete.** Every queue ended before the cut-off; the local one last,
    on 2026-12-16 at 23:50, with its reports (`2848054`). The final `study compare` (`e06a479`)
    differs from the provisional one only in the local on cell, now skipped (deviation 2); no
    rate, test or Holm p moved.
  - **The paper is on `main`** (`47fde6d`; the checker's fixes `771a8a4`; Kaan's last changes
    `b4801dd`, `170e299`): 14 pages, gate 835 passed, `tectonic` with no overfull box. The
    branch `feat/paper-models` (`771a8a4`) is fully merged; `main` is ahead of it (last work
    commit `eda9b9a`, then this checkpoint). Its worktree `.claude/worktrees/paper-models` can go (Next 2).
  - **Nothing runs now:** no queue, no watch, no background task. Ollama still answers on
    `localhost:11434` but nothing needs it; Kaan can quit it.
  - **All work Claude can do is done.** What is left is Kaan's (Next 3) and two optional items.
  - `plan/paper-additions.md` is done (parts A and B), and so are steps 13–16 of
    `plan/final-submission.md`.
  - **The study gate now refuses study commands on `main`** (`cli.py` and `latex.py` differ from
    `eval-models`). This is expected: no study command is needed any more.
  - **Kaan, 2026-12-17:** the author block reads "Institute of"; the abstract and the
    introduction now name the fixed-pipeline result across models; `read_transfer` checks each
    report's sha256 against its `coverage.json`; scene 7 of the video gets its two new
    sentences; the video is updated by rebuilding only its still scenes; the Turkish guide gets
    a one-page addendum; three lines were added to the global CLAUDE.md (gate every push,
    copy identifiers verbatim, write decisions to `updates.md` in the same turn).
- **The model study's results** (`runs/results/models/summary.md`, final):

  | Model | P / S off (%) | Loops kept an edit | On condition | Recorded spend |
  |---|---|---|---|---|
  | Haiku 5.5 | 88.0 / 91.0 | none (starts 48, 47) | skipped (deviation 2) | $2.47 of $29 |
  | GPT-6 Luna | 84.5 / 80.0 | none | skipped | $2.68 ledger, $2.80 with cache writes |
  | DeepSeek | 87.5 / 94.0 | none | skipped | $4.56 of $64 |
  | MiMo | 82.0 / 81.5 | P 38→43, S 36→40 | P 78.0, S 85.0 | $5.23 of $53 |
  | Qwen3.8 | 75.0 / 86.0 | P 39→43 | P 76.5, S 86.5 | $23.26 of $61 |
  | GLM | 82.0 / 87.5 | P 39→43, S 42→50 | P 84.0, S 93.0 | $17.08 of $65 |
  | local | 29.5 / 45.5 | none (starts 14, 23) | skipped (deviation 2) | $0 |

  - **P against S, Holm-adjusted:** P is significantly ahead on no model; S is significantly
    ahead off on Qwen3.8 and local, and on on Qwen3.8 and GLM.
  - **On against off:** none is significant; the smallest Holm p is GLM S at 0.313.
  - **P against P-plan** (within each model's family, not across models; noticed after the
    reports were read): P-plan ahead on all six models but Haiku; significant on MiMo (0.033),
    GLM (0.040) and local (0.002). Paper Table VIII.
  - **Local:** both loops stopped for futility after 3 rounds; every candidate refused before
    measurement (a rewritten file did not keep its first line), some rounds over the estimated
    ceiling. `too_large`: NoTools 146/200 and S 25/200 by the 3-characters-a-token estimate.
- **Records on `main`:**
  - `prereg-models.md`: deviations 1–20 (16–20: the local queue stopped for the lid and
    restarted); notes, the last of 2026-12-17 00:15 on the final comparison and Table VIII's
    source. A 10-minute switch to battery on 2026-12-16 (14:56–15:06) stopped nothing.
  - `plan/final-submission.md` and `plan/paper-additions.md`, both done.
- **The video (2026-12-12; scenes 1 and 7 rebuilt 2026-12-17):**
  `~/Desktop/Medivade-video-4m59s.mp4`, 299.003 s, 1920x1080 H.264 and AAC, with captions burned
  in and an `.srt` beside it.
  - 2026-12-17: `/tmp/medivade-video` had been cleared, so only the still scenes were rebuilt
    (`speech` and `stills` in a scratch folder) and spliced into the old video: scene 1 for the
    title card's "Institute of", scene 7 for the final tables and its two new sentences. The
    other scenes keep their frames, sound and captions; no live run, $0. Captions outside scene
    7 are identical to the old ones.
  - Source: `tools/video/script.md`, with 1,240 words in nine scenes.
  - Builder: `tools/video/build.py` (`15e54f2`; title card `da1c563`; scene 7's sentences in
    `script.md`, `1ea3610`), work folder `/tmp/medivade-video` by default.
    It records the app headlessly over Chrome's DevTools protocol, with one live run of P
    ($0.0056, `46d4b98`), and renders the paper's figure and tables.
  - The submitted file is `Project_Presentation_Demo_Video_Medivade.mp4` (release `submission`),
    approved by Kaan on 2026-12-17; it keeps this video's picture and captions.
- **On the Desktop only, outside the repo** (Kaan: save there, send nowhere):
  `~/Desktop/Medivade-Proje-Rehberi.pdf` (a Turkish guide, 2026-12-12, with a one-page
  addendum of 2026-12-17: the local loops, the P-plan table, what did not change) and
  `~/Desktop/Further-Developments.md` (2026-12-13; its (a), (3) and (b) are now in the paper).
- **The queues are all done.** Launcher `tools/study_queue.py` at `8900547`; logs in
  `runs/models/queues/`. Ollama (`OLLAMA_CONTEXT_LENGTH=16384`) is no longer needed.
- **Deadline 2026-12-20:** a GitHub link (the repo is public since 2026-12-20), a video of at
  most 5 minutes, the IEEE article.

## Next
0. [ ] **After a context reset:** nothing to restart. Read Now, Next and Open questions; answer
   Kaan in Turkish; wait for Kaan's items below. Before any push, the four-command gate chained
   with `&&` (global CLAUDE.md). The study gate refuses study commands on `main` by design.
   Commits carry no `Co-Authored-By: Claude` trailer (Kaan, 2026-12-17).
1. [ ] **Optional:** a recorded Linux count for `repro.tex`'s platform paragraph (regenerate the
   tasks in a `linux/amd64` Docker container and diff them with the committed files).
2. [ ] **Optional, Kaan's yes:** remove the merged worktree `.claude/worktrees/paper-models`.
3. [ ] **Kaan:** `/security-review` on `8e827fc` and `fcd33f2` (optional). Instructor access is
   done: the repo is public (Now).
4. [x] **The instructor's feedback, before tonight's submission (2026-12-20):** Kaan reported a
   feedback session with the instructor: the harness, Table I and the solver, and the app's use
   (an onboarding page) must be clearer, with some additions. `plan/feedback-clarity.md`
   (approved by Kaan 2026-12-20 13:10, Start here as its own page with the freeze amendment): A1-A4 paper, B1-B2 app (Start here page,
   Results key), B3 a model choice (stretch), C release. Found while planning:
   `tests/test_freeze.py` allows `src/` changes since `eval-v2` only on its list (of the app:
   `app.py`, `overview.py`, `results.py`, `views.py`), so a new page file needs a dated
   amendment in `prereg-models.md`. A done (paper, 15 pages): the harness table is an
   unnumbered in-text table, because as a float it became Table I and pushed the results
   table, which Kaan and the instructor call Table I, to Table II.
   B1-B2 done (`9a14014`): `ui/screens/start.py` and the Results key; the freeze test was
   seen failing on the new path (it reads `git diff eval-v2 HEAD`, so only once committed),
   then passing after the note of 2026-12-20 in `prereg-models.md`. Screenshots taken with a
   scratch DevTools script (the Chrome extension was not connected) caught three docstrings
   Streamlit drew on the page; fixed. A read-only checker compares the new text with the
   code. Left: the checker's findings, then C (release).
   **Kaan, 2026-12-20 13:20: B3 yes** — a model choice on New case and Sample cases with the
   study's seven models (not Gemma), `budget.live.toml` caps of $1 for OpenAI and $1 for
   OpenRouter (total $4), and one paid check run per provider (the no-model-runs rule is
   lifted for these checks only).
   The checker's findings (13:25), checked against the code before fixing: the core example
   "a monthly budget and a finish day" cannot happen (the monthly total does not depend on
   start days, `solver/model.py`; test cores are mostly monthly + down), now "a monthly
   budget and a down-payment budget"; Start here said the page shows P asking and offering
   with the simulated patient, which it does not (`views.py`, only with a person); plus
   wording: final action unless a graph step escalated or declined, "of a plan", the
   Discussion summary names P's design as a whole, dev or pilot, the Wilson word. Not
   changed: "harness" used for both P's code and the evaluation harness (Setup names it).
   **B3 done** (`9e128e9`): checked by one live run per provider through the Sample cases page
   (AppTest driving the real client, dev-000 with the simulated patient, 13:23-13:28): Haiku
   5.5 offer, success, $0.0028, 14 s; GPT-6 Luna offer, success, $0.0014, 18 s; GLM-5.3-Flash
   (OpenRouter) offer, success, $0.0020, 22 s; qwen3.5:4b (Ollama, started for the check with
   `OLLAMA_CONTEXT_LENGTH=16384` and stopped after) gave up: the Orchestrator gave two invalid
   graphs, as the local model often did in the study; $0. Each trace records the picked engine.
   Live ledger now $0.0343 of $4.00. **C done:** README (seven pages, 15-page paper,
   `ddf16ba`); the release PDF from `ddf16ba` (Now). The tag `submission`
   moves from `b921f69` to the final commit (Kaan); the video is unchanged (C3).
   Proposed 13:40, waiting for Kaan: live checks of DeepSeek, MiMo and Qwen3.8 (not run yet,
   about $0.006), and a fixed-pipeline choice in the app for the local model. Why: today's local
   run emitted a one-step graph twice; in the study, local P's 200 test runs ended 95 submitted,
   49 with no valid report in an agent's turns, 38 on two invalid graphs, 7 at the call cap;
   local P-plan solved 44.0% against P's 29.5% (Holm 0.002). Rejected for tonight: a bigger
   local model (download, an eighth model, no evidence) and constrained decoding (changes the
   study's transport).
   **Kaan, 13:45: A only** (the fixed-pipeline choice); the three model checks are not run.
   **A done** (`b04ccce`): a Task graph choice (P or P-plan) on both live pages; test seen
   failing when the run ignored it. Local check (free, Ollama started and stopped): dev-000
   with P-plan passed the graph but gave up after 323 s, `report_plan: no valid report in 8
   turns`. The trace shows why: Intake dropped the patient's answer (5,000 TL up front) to
   null, the first plan asked the whole 61,905 TL up front, the patient countered, and the
   Planner tried five times to relax a preference it had never set instead of setting it.
   This is the model's state tracking, the study's commonest local failure; the fixed
   pipeline does not reach it. Not tried: a bigger local model (needs a download).
   Screens looked at, 13:50 (scratch DevTools script, app started and stopped): Sample cases
   and New case with the model and task-graph choices, Results with its key open; no
   defect. Not checked in the app: DeepSeek, MiMo, Qwen3.8 (Kaan chose not to run them).
   **Kaan, 13:55:** run the checks of DeepSeek, MiMo and Qwen3.8 too, and make the local model
   work acceptably without spending much time (Claude's time box: about 1-1.5 hours).
   Done, 14:20: DeepSeek offer, success, $0.0024, 16 s; MiMo offer, success, $0.0022, 43 s;
   Qwen3.8 gave up on dev-000 (Intake reported a 'priority' choice the catalog lacks; $0.0012),
   the path works. Local: the study's local P-plan failures were mostly plan_solve arguments
   the word None for null (~165) and names in a second pair of quotes (~40), so `Lenient` in
   `ui/live.py` repairs those two for the local model only (unit test seen failing without it).
   Local with P-plan then solved dev-000 (offer, 531 s), dev-004 (ask, offer, 495 s) and
   dev-002 (conflict, counter-offer, 449 s), all scored successes, $0; the repair fired on 0
   of 36 calls, so these successes are P-plan and sampling, and the repair's effect is
   unmeasured. Earlier the same day dev-000 with P-plan gave up (before the repair). Not
   done: '_kurus' field names for '_tl' (needs a guess of the unit). Ollama started and
   stopped for each check.
5. [ ] **Optional, Kaan's yes:** the key scan also flags account ids (`user_` plus a long id);
   the queue runtime files go into `.gitignore`; one line in the global CLAUDE.md, under Git:
   "No `Co-Authored-By` or other AI attribution lines in commit messages or PR descriptions."

## Open questions
- **Decided (Kaan, 2026-12-15), now done:** (a) and (3) are in the paper, (a) as a small
  generated table and a paragraph; the local model ran to the end.
- **No new model runs** (Kaan, 2026-12-13): nothing that runs a model again, or a new row.
- **Decided (Kaan, 2026-12-17): the account id stays in history.** The repo was kept private
  then; Kaan made it public on 2026-12-20, so the id in those logs is public now.
  - OpenRouter's `user_id` was committed in three queue logs before `02bfadf` (first in
    `adaafb9`, 2026-12-09); it is redacted from `HEAD` since `02bfadf`, and the launcher redacts
    it since `8900547`.
  - It grants nothing: the code authenticates with the API key alone (`llm/transport.py:47`)
    and never sends the id. Removing it would rewrite the 153 commits from `adaafb9` on.
  - Not done, Kaan's call: the key scan (`tests/test_secret_scan.py`) looks only for `sk-` keys,
    not account ids.
- **Decided (Kaan, 2026-12-17): history is not rewritten** to take Claude out of the contributor
  list. GitHub's API lists only Kaan; the repo page shows Claude because 449 of 456 commit
  messages carry the co-author trailer. A rewrite would change every hash, move the four tags
  and the `submission` release, and orphan the 43 commit hashes cited in 12 tracked docs,
  `prereg.md` and `prereg-models.md` among them.
- **The author block:** "Institute of Data Science and Artificial Intelligence" (Kaan,
  2026-12-17), in the paper and the video's title card.
- **The page limit** for the paper is unknown. It is 14 pages now.
- **Decided (Kaan, 2026-12-20), done:** Discussion VII-A(a) now says the interval [-9.2, +3.1]
  "rules out only a lead for P beyond its upper end or for S beyond its lower end" (it said
  only the P half; found 2026-12-17).
- **Narration notes in `tools/video/script.md`, found 2026-12-17, kept** (the captions are
  burned into the video, so a text change means new captions):
  - "pre-registered ... before any test run": the paper says before any test run of this version;
  - "Without the feedback loop, P loses 17.5 points": that ablation also drops the Planner's
    re-solve within a round;
  - "Everything is reproducible": the traces live outside the repo, and the task files
    regenerate byte for byte only on macOS on Apple silicon.
- **This file is past the ~300-line compaction mark** (about 430 lines). Compaction waits for
  Kaan's yes.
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
  - The launcher does not know the cut-off (moot: every queue ended before it).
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

### 2026-12-20 — The interval sentence, the release PDF, the repo public
**Did** Discussion VII-A(a) (`paper/sections/discussion.tex:10`): the interval `\res{S.diffci}`
(P − S, [-9.2, +3.1]) "rules out only a lead for P beyond its upper end or for S beyond its
lower end". Built into a scratch folder: `tectonic` exit 0, 14 pages, no overfull box, and the
PDF's text shows the new sentence. Then, on Kaan's yes, the release's PDF: built from a
`git archive e074ebf paper` export, uploaded with `gh release upload --clobber`, downloaded back
(sha256 equal); the notes now name `e074ebf` instead of "at this tag".
**Why** Kaan chose to replace the PDF over leaving the submitted one: the asset name, and so
the email's link, stays the same.
Then, on Kaan's confirmation, the repo made public (`gh repo edit --visibility public
--accept-visibility-change-consequences`); read back PUBLIC, and four links checked signed out
with `curl` (all 206; the anonymous PDF's sha256 equals the release's).
**Why public** The instructor had no access to the private repo on the deadline day; Kaan chose
public over adding the instructor as a collaborator, knowing what history holds (Now).
**Stopped at** nothing in progress; Kaan's new tasks to come.

### 2026-12-17 evening — Submission email sent; the repo stays private
**Did**
- Kaan emailed the instructor (Kaan's report).
- `CourseOutline DSAI 582.pdf` untracked and ignored (`c626eaf`); it stays on disk.
- Recorded Kaan's decisions: the repo stays private; history is not rewritten, neither for the
  account id nor for the co-author trailer; new commits carry no trailer.

**Why**
- Private: a public repo cannot be limited to the instructor, and everything in history (the
  account id, the outline, the email on every commit, the notes) would be open to anyone.
- The account id grants nothing: the code authenticates with the API key alone.

**Didn't work**
- `git rm --cached <file>` then `git commit -- .gitignore <file>` kept the file tracked
  (`c45b0b9`). A commit with a pathspec takes each path from the working tree, where the file
  still was. Commit the index (no pathspec) after `git rm --cached`, and read the tree back.

**Stopped at** the instructor has no access to the repo yet (Next 3); Kaan's new tasks to come.

### 2026-12-17 afternoon — The submission release
**Did** README section "Submission" (`b921f69`); release `submission` on `b921f69` with the
video and the paper's PDF, checked by downloading both back (sha256 equal).
**Why** A release keeps the 43 MB video out of git history (Kaan's choice over a commit); the
paper's PDF stays ignored in git and ships beside the video.
**Didn't work** `gh release create --target b921f69`: HTTP 422 "Release.target_commitish is
invalid"; the API needs the full hash (or a branch name). Nothing was created by the failed call.
**Stopped at** waiting for Kaan: the instructor's GitHub username for read access, then Kaan's
email.

### 2026-12-17 late morning — A read of the paper and the narration against the sources
**Did**
- Rebuilt the paper into a scratch folder (14 pages, `tectonic` exit 0) and ran
  `uv run pytest -q` (835 passed).
- Two independent read-only checks compared the paper and `tools/video/script.md` with the
  code, the result files and the video's frames. Their notes are under Open questions; the
  paper, the narration and the code were not changed.
- The counter-offer's softening order, checked in `solver/model.py:55-57` and `:299`: the
  preferences are given up least important first, and the overshoots are minimised in reverse,
  the last one given up first, the cost last. This matches the paper.
- The local model's Holm p for P against S is 0.000916 in `runs/results/models/summary.json`;
  `summary.md` rounds it to "0.001" and Table X prints "<0.001". It is one value, not a conflict.

**Stopped at** nothing in progress: waiting for Kaan (Next 3, and the Open questions above).

### 2026-12-17 morning — Kaan's last round: author block, abstract, video, guide, rules
**Did**
- Paper: "Institute of"; one clause on the fixed pipeline across models in the abstract and the
  introduction (`170e299`); `read_transfer` refuses a report whose sha256 is not the one its
  `coverage.json` records (`b4801dd`, a mutant fails the new test).
- Video: scene 7's two sentences in `tools/video/script.md` (`1ea3610`) and the title card's
  institute in `build.py`; scenes 1 and 7 rebuilt and spliced into the old video (Desktop).
- Guide: a one-page addendum appended to the Desktop PDF (now 7 pages).
- Global CLAUDE.md, after a backup in `~/.claude/backups/`: gate every push and chain it with
  `&&`; copy identifiers verbatim (a short commit hash is fine, Kaan's choice); write decisions
  to `updates.md` in the same turn unless Kaan asks to keep them off the record.
**Why**
- Splicing, not a full rebuild: the work folder was gone, and a full rebuild would need a new
  paid live run whose course could differ from scene 4's narration.
**Didn't work**
- The first abstract wording took the paper to 15 pages (one reference spilled over); a shorter
  clause, still saying "within the model", keeps 14.
**Stopped at** nothing in progress: the last work commit is `eda9b9a`, pushed, then this
checkpoint. Waiting for Kaan (Next 3).

### 2026-12-16 to 2026-12-17 — The study ends; the paper's last part (plan part B)
**Did**
- The local queue resumed after each lid stop (deviations 16–20) and ended 2026-12-16 23:50
  (`2848054`); final `study compare` (`e06a479`); only the local on cell changed, to skipped.
- Part B on the branch: the local loop sentences, the two `% Recheck` sentences, the captions
  (`47fde6d`); fast-forwarded into `main` and pushed.
- A fresh read-only checker: every number right; fixed its two overclaims (the conclusion's
  fixed-pipeline clause without "significant on three"; the discussion's "narrows the first
  reading" when the Orchestrator's step can also end a run) and its nits (`771a8a4`); a dated
  prereg note for the final comparison and Table VIII's source.
**Didn't work**
- Pushing the launcher's commit without the gate, then the summary with a red pytest: the push
  came after a `;`. The red was `test_study_improve`'s lock test reading the repository's
  `runs/models/qwen3-5-4b-local/skipped.json`, which the launcher had just committed. Fixed by
  giving the test its own model folder (`1cf2ee3`, a mutant shows the patch is read); `main`
  was red for about 15 minutes.
**Stopped at** Next 1, the video's stills and assembly, and Kaan's reading.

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
**Stopped at** part B, waiting for the local queue's end (expected 2026-12-16 around 23:00).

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
