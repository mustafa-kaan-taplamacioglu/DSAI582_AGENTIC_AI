# Updates — DSAI 582 Agentic AI (final project: Medivade)
_Where this project stands. CLAUDE.md holds how it works._

## Now
- **Where things stand (2026-12-20, read 21:07; the final submission is due tonight; Kaan closes
  the laptop now, nothing is left half-done):**
  - **Submitted state (read 21:02):** tag `submission` = `3c17a67`, CI (`.github/workflows/gate.yml`)
    green on Linux, Windows and macOS; commits after the tag are log-only. Release
    `submission`, not a draft: `Project_Paper_IEEE_Medivade.pdf` (19 pages, 155,781 B, sha256
    `92a4b46f...`, built from a `git archive` of `3c17a67`) and
    `Project_Presentation_Demo_Video_Medivade.mp4` (43,084,028 B, unchanged since 2026-12-17; it
    shows the app of that day, as the notes and the README say). The notes name `3c17a67`; PDF,
    page, video and README read back signed out. The repo is PUBLIC; its GitHub description reads
    "DSAI 582 Agentic AI final project: Medivade (public)".
  - **Done today after the feedback work** (the Log has each, newest first): the project guide's
    content in the paper and the README (`plan/guide-into-paper.md`: Fig. 2, IV-I "Calling the
    models", the rows' parts, the models' table, Table XI); forgiving live runs and P-plan as the
    local model's default in the app; OpenRouter's data rule and why DeepSeek ran on DeepInfra; the
    oracle and what needs a key; a post-hoc margin-3 paragraph (not pre-registered); an
    Acknowledgment of the coding assistant (Claude Opus wrote; the agents call Haiku 5.5, never
    Opus); a fresh reader's small fixes; the choices' reasons; no model is trained and the
    Improver never sees a held-out task; Table I's caption names Haiku 5.5 and why; Section IX,
    Limitations and Further Improvements (`plan/limitations-section.md`); the Pi proxy, the MCP
    server and S-Pi removed from the code, the paper and the README (a note in `prereg-models.md`).
  - **Checks:** 846 tests (19 left with the Pi proxy and the MCP server), mypy strict and ruff clean; the paper builds with no overfull box.
  - **App (seven pages):** a live run picks one of the study's seven models and P or P-plan
    (P-plan preselected for the local model); live runs are forgiving (`ui/live.py::live_arm`), the
    evaluation's rows never are. `budget.live.toml`: $4 total, $0.1401 spent.
  - **Nothing runs.** CI read at 21:07: green on `main` `5d9f06c` (log-only) and on the tag
    `3c17a67`. Local branches: `posthoc-margin3` (merged, never pushed), `ci-platforms` and
    `feat/paper-models` (merged); on GitHub, `ci-platforms` and `feat/paper-models` (both merged).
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
  `runs/models/queues/`. Ollama is needed only for the app's local model: start it with
  `OLLAMA_CONTEXT_LENGTH=16384 ollama serve`, as the study did.
- **Deadline 2026-12-20:** a GitHub link (the repo is public since 2026-12-20), a video of at
  most 5 minutes, the IEEE article.

## Next
0. [ ] **After a context reset:** nothing to restart. Read Now, Next and Open questions and the
   newest Log entries; answer Kaan in Turkish; wait for Kaan's items. Before any push, the
   four-command gate chained with `&&` (global CLAUDE.md). Commits carry no `Co-Authored-By:
   Claude` trailer (Kaan, 2026-12-17). Files on Kaan's Desktop stay there, off the record. Read
   clock times from `date`; never guess them.
1. [ ] **If the code, the paper or the app changes after `3c17a67`** (a log update alone does not
   count): gate, push, wait for CI on `main`, then move the tag `submission` to the new commit
   and name it in the release notes; rebuild and replace the release PDF only if `paper/` changed
   (build from a `git archive` export, upload with `--clobber`, download back signed out, compare
   sha256). The current notes' text is in the release itself (`gh release view submission`).
2. [ ] **Kaan's yes:** delete the merged branches `ci-platforms` and `feat/paper-models` on
   GitHub (`git push origin --delete <branch>`) and `ci-platforms` locally; the local
   `posthoc-margin3` too (`feat/paper-models` goes with its worktree, Next 3).
3. [ ] **Optional, Kaan's yes:** remove the merged worktree `.claude/worktrees/paper-models`.
4. [ ] **Kaan:** `/security-review` on `8e827fc` and `fcd33f2` (optional).
5. [ ] **Kaan's yes, proposed 2026-12-20:** one line in the global `~/.claude/CLAUDE.md`, under
   "Done means verified": "A clock time written to any file comes from `date` run in that same
   command; never write a time later than the last `date` output." (times were guessed four
   times today, the last at 21:02). Also open: the key scan flagging account ids; a CLAUDE.md line against AI
   attribution lines in commits.
6. [ ] **Optional, Kaan's call, not for tonight:** the abstract is 311 words (IEEE asks for at most
   250); the local model's speed and reliability; Qwen3.8's Planner rate in the app (the last
   call fired once in three reruns; its effect is not measured).
7. [ ] **Kaan, on a Windows computer (optional):** follow the README's Quick start and look at the
   app; CI covers Windows Server only.
8. [x] **Done 2026-12-20 20:42:** the Limitations and Further Improvements section (Section IX), the
   README section, the tag at `52881f4` and the release (Log, same day).
9. [x] **Done 2026-12-20 21:02:** the Pi proxy, the MCP server and S-Pi removed from the code, the
   paper and the README; the tag at `3c17a67` and the release (Log, same day).

## Open questions
- **Decided (Kaan, 2026-12-15), now done:** (a) and (3) are in the paper, (a) as a small
  generated table and a paragraph; the local model ran to the end.
- **No new model runs for the study** (Kaan, 2026-12-13): nothing that reruns it, or a new row.
  On 2026-12-20 Kaan allowed live checks of the app's model choice; all seven models ran once.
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
- **The page limit** for the paper is unknown. It is 19 pages now (15 before the guide's content, 18 before Section IX).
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
- **This file is past the ~300-line compaction mark** (about 500 lines). Compaction waits for
  Kaan's yes.
- **Decided (Kaan, 2026-12-20 20:20): no traces are published.** The model study's traces
  (29,207 files, 3.4 GiB; about 4–70 MB a model as `tar.gz`, measured on Haiku and GLM) and the
  app's live traces (`runs/live-*`, 1.4 MB) stay on this machine. Why: the paper and the README
  already say so and match; publishing would change the paper the night of the deadline, and the
  re-scoring from an archive was never tried. A pattern scan found no key, no `user_id` and no
  home path in the traces. If asked again: a separate release after the deadline, one archive a
  model, with a dated README note, and the submitted paper left as it is.
- **`Lenient`'s effect is unmeasured:** it fired on 0 of 36 local calls on 2026-12-20; the
  local successes came from P-plan and sampling. Measuring it needs many local runs.
- **"Harness" names two things** in the paper: P's code (Method) and the evaluation harness
  (Setup, named so). The checker flagged it; left as it is.
- **FACTCHECK:** whether the TDB 2026 tariff is a binding minimum stays open. No rubric line
  depends on it.
- **Not fixed, noted (2026-12-08, the launcher's independent check, lower priority):**
  - `study spike` turns exits 3 and 5 into 1 (`cli.py:547-551`), so a provider outage at a
    model's spike stops its queue instead of being retried.
  - `launch`, `start` and `openrouter_price` are checked only by scratch runs; `git_commit` and
    the stagger have tests.
  - `runs/models/queues/*.pgid`, `git.lock` and `runs/models/locks/` are ignored since `725da3b`.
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

- **Left as it is (Kaan, 2026-12-20): v1.** The paper does not say why the first evaluation was
  withdrawn; `prereg.md` line 13 says v1's results are reported nowhere while line 91 cites 92.5%
  and 94% for P and S. Kaan chose not to mention v1.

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

### 2026-12-20 night — The video rebuilt from the current app and paper
**Did** Kaan (22:44): re-shoot the 5-minute video from the latest app, paper and fixes, Haiku 5.5
for the live run, the video and transcript made by Claude Opus in this terminal, as much shown as
possible; Kaan records the narration himself (8-9 minutes of content read fast) and Claude
matches it to the picture. `tools/video/script.md`: eleven scenes (299 s), adding Start here (14
s) and the limits (14 s); `build.py`: a `start` footage scene, an `engines` card (each model's host
and price; the paper's table has no host column, so the narration's "host" needed a card), a
`limits` card (Section IX's four groups), an up-to-date close card. Built in the scratchpad, not
over the Desktop's old video: the live run went the narrated way on its first attempt (core:
monthly and down budgets, a question, the monthly limit softened, an offer accepted,
`counter_offer`), $0.0058 from `budget.live.toml`. At 23:06 the evaluation scene gained a
plain account of each row (Kaan) and the scenes were re-timed by their words; at 23:15 Kaan asked
for a 7:30 reading sped up to the 4:59 picture. His recording (an `.m4a` on the Desktop,
23:35) is 542 s, so fitting it takes x1.81, not x1.5 (pauses over 0.6 s total a few seconds;
nothing to trim); `merge.sh` in the scratchpad applies `atempo`, `loudnorm` and the 299 s cut. The tag was first moved to `00e33bb` with the
paper (sha256 `086d9c0c...`, 157,084 B).

### 2026-12-20 night — The rows defined first; the local model and the loop made explicit
**Did** Kaan (22:33): the rows' explanations must come first and be clearer; the local model's
settings and the self-improvement loop must be clear in the paper and the README, without
repeating what is there. README: a table of the eight rows (what each is, what comparing it with
P shows) before "What the evaluation found"; the results table lost its "What it is" column and
the parts table its "Measures" column, which the new table now holds; a "Self-improvement" bullet
in How it is evaluated (the Held-out success row points to it); a "The local model" paragraph
after the engines (NVFP4 by `ollama pull`'s default, Ollama 0.40.21, `localhost:11434/v1`,
`OLLAMA_CONTEXT_LENGTH`, `reasoning_effort: "none"`, no sampling parameter, the 12,384 ceiling,
600 s against 120 s, the output caps, the Ollama-only fix). Paper: setup.tex's local-model
sentence gains the default build, the interface, the context variable, the timeout and "not
deterministic"; method.tex IV-J names P's six files and says each round first runs the champion
on the 50 train tasks and shows the last three rounds. Each fact checked in `engines.toml`,
`llm/adapters/chat.py`, `improve/agent.py` (`LOG_ROUNDS = 3`), `improve/loop.py` and
`prereg-models.md`. The paper stays 19 pages.

### 2026-12-20 evening — The Pi proxy, the MCP server and S-Pi removed
**Did** Kaan's option 1, no checker: removed `src/medivade/pi/` (the proxy), the `medivade proxy`
command, `src/medivade/tools/mcp_server.py`, `tools/pi/` (Pi's npm pin), `spikes/pi_spike.py`,
their 13 tests, and the `mcp` dependency (`uv remove mcp`: 8 packages left `uv.lock`, mcp,
mcp-types, pyjwt, cryptography, cffi, pycparser, pywin32, sse-starlette; no version changed,
none added). The paper's sentence in IV-I, the README's two Layout mentions and the
`.gitignore` line went with them. `test_installed_command_lists_its_subcommands` now checks the
eight real subcommands (it fails on the old CLI). The local `tools/pi/node_modules` (148 MB, npm
output) went to the Trash as `medivade-tools-pi-node_modules-2026-12-20`.
**Why** Kaan: out of the paper and the README if it breaks nothing. Nothing in the evaluation,
the study, the app or CI imported them; S-Pi is not in `prereg.md`; the tags `eval-v2` and
`eval-models` keep the code. History docs (`intent/`, `spec/`, `plan/`, this log) keep their
mentions.
**Didn't work at first** The gate failed on `tests/test_freeze.py::test_every_change_since_eval_v2_is_in_an_allowed_path`:
the three deleted `src/` paths were not allowed since `eval-v2`. Fixed as the five other
post-study notes of the day were (Kaan's yes, option 1): a dated note in `prereg-models.md`, half
a sentence in its "What is frozen", and the three paths in the test's allowed list. So
`prereg-models.md` names Pi, MCP and S-Pi; the paper and the README do not.
**Released** 846 tests pass; CI green on `3c17a67` on Linux, Windows and macOS (the lock change
installs everywhere); the tag moved from `52881f4`; the release PDF (155,781 B, 19 pages, sha256
`92a4b46f...`) and the notes (commit only; they name none of the removed parts) replaced; read
back signed out: the hashes match, and at the tag the README and `pyproject.toml` name neither,
and `src/medivade/pi/proxy.py` is a 404.

### 2026-12-20 evening — Limitations and Further Improvements, one section
**Did** `paper/sections/limitations.tex`, Section IX before the Conclusion (now X): the 14 threats
to validity, VII-B (re-planning) and the Conclusion's Future work merged into four groups (tasks
and patient; prompts and models; measurement and analysis; design), each limit with a *Further
improvement.* where one follows; VII-A's three self-improvement limits moved into IX-D. The
Discussion is now A results, B the case, C ethics; Method's "Limits" is "Caps per case". README:
"Limitations and further improvements" (six items, no numbers, a pointer to IX). `docs/rubric.md`
and PA-1 (`spec/personalized-health-financing.md`) amended; `SECTIONS` in `test_latex.py` gained
`limitations` (seen failing first). The paper is 19 pages. Plan: `plan/limitations-section.md`.
**Why** Kaan: one place, no repetition. Placement 1: the fewest renumbers, and the release notes'
"Section VIII" stays right.
**Checked** A scratch script: every removed sentence is in IX or merged there, and no sentence of
IX appears elsewhere. The prose scan covers the new file (a typed "3.0 points" failed it). A
fresh checker found nothing lost and every reference right; its slips are fixed: A1's implant
prices, A2's fix covering both causes, A4 claiming no effect, D3's "or ... we did not run one",
two inherited repeats inside IX, and "47 of 50" out of the README.
**Released** The gate's first try failed on `tests/test_english_only.py` (Kaan's Turkish words
quoted in the plan); they were paraphrased and the unpushed commit amended. CI green on `52881f4`
(three platforms); the tag moved from `cac8293`; the release PDF (155,996 B, 19 pages, sha256
`4414b6a5...`) and notes replaced; read back signed out, the hashes match; the video is unchanged.

### 2026-12-20 evening — Table I names its model and why
**Did** (Kaan, option B plus the tuning fact) Table I's caption: every LLM row on Claude Haiku
5.5, "chosen as a fast, low-cost model for the evaluation's many runs and the model the prompts
were tuned on". The table's caption named no model before; only Setup and the introduction did.

### 2026-12-20 evening — Held-out: no model is trained, and the Improver never sees it
**Did** (Kaan) Setup: "No model is trained here": train and held-out are the loop's two task
sets, named by analogy with a training and a validation set; the loop changes only instruction
files. Method: the Improver never sees a held-out task, only each earlier round's count. README:
the same in the "Held-out success" key. Checked in `improve/agent.py::round_message` (files,
the train failures' digest, the last rounds' log lines with "held-out X against Y") and
`improve/loop.py`.

### 2026-12-20 evening — The choices' reasons, the repo description, Haiku against Opus
**Did** (Kaan) The GitHub description now reads "DSAI 582 Agentic AI final project: Medivade
(public)" (read back signed out). Paper: the model families the seven models were chosen to
compare (RQ2 of `intent/personalized-health-financing.md`, A1, 2026-10-17); NoTools' 4,096-token
cap because its one reply carries the whole plan (commit `05eea7b`); P's 1,536 and S's 2,048
because a P agent's turn carries one step's report and S's the whole case (Kaan approved the
wording); Haiku 5.5 named in the introduction as the model every agent calls in the main
evaluation; the Acknowledgment and the README say the coding assistant (Claude Opus) is not
part of Medivade, whose agents call Haiku 5.5 or the study's other models. README: the 362 tasks
broken down.
**Open** Why Haiku 5.5 was the main evaluation's model: only a cost estimate is on record
(about 1,400 runs, 25-45 USD); Kaan has not chosen a wording, so the paper gives no reason.

### 2026-12-20 evening — A fresh reader's open questions, the small fixes
**Did** A read-only fresh reader went through the released paper, the README and the repo as the
instructor, an IEEE reviewer and a classmate. Kaan chose the small fixes and to leave v1 alone.
Paper: P, S, rows and run 0 defined in the introduction and Results; the evaluation harness set
apart from P's; Pi and the dropped S-Pi row named; Table I's shared Holm value explained; the
study's traces said to be unpublished (the text said "kept beside the repository, as for the
main evaluation", which was wrong); the 362 tasks broken down; "author's". README: the loop
result carries the re-solve clause; `tasks generate` warns that it rewrites `data/tasks/`;
Haiku's reports point to `test-v2`; the harness table split from "around it"; Layout explains
`spikes/`, `tools/`, `engines.toml`, the budgets, `CLAUDE.md` and `.claude/`, and that the PDF is
in the release; the video note says it shows the app of 2026-12-17. `docs/rubric.md`: the
2026-10-19 live trace is in the traces asset, not only local (checked in the tarball).
**Left, Kaan's call** Why v1 was withdrawn (Kaan: do not mention v1; `prereg.md` line 13 says v1's
results are reported nowhere while line 91 cites 92.5% and 94%); the reasons for Haiku, the six
models and the rows' output caps; the GitHub description still says "(private)"; the abstract
is 311 words (IEEE asks for at most 250).

### 2026-12-20 evening — Merged the post-hoc margin; the AI-use acknowledgment
**Decided (Kaan)** Merge `posthoc-margin3` into `main` (fast-forward, `4a7aca8`) and add an
Acknowledgment and a README note on how the project was built, then gate, push, CI, tag, PDF.
**Verified** `main` had 508 commits; 449 carry a co-author line and all 449 name Claude Opus 5.5
(246 "(1M context)", 203 without); no other model name. Of the 59 without one, 52 follow
Kaan's rule of 2026-12-17; the other 7 (2026-10-19, 12-08, 12-12, 12-16) are not checked, likely
the queue launcher's log commits. `data/` 15/15, `instructions/` 4/4, `groundtruth/` 16/16. IEEE's
journal Author Center asks for AI-content disclosure in the acknowledgments, naming the system,
the sections and the level of use; the conference page answered 404.
**Not on record** The effort settings: the Acknowledgment states them as the author's own
account, as it does the author's role. The model is named by its ID (`claude-opus-5-5`) because
the prose scan reads "5.5" as a typed decimal.

### 2026-12-20 evening — Post-hoc: the keep margin at three (branch `posthoc-margin3`)
**Did** At Kaan's request, kept short: `diverges` and `chance_keep` in `evaluation/latex.py`, the
`posthoc.*` and `models.<e>.loop.<s>.margin3.*` keys, `Improvement.measured` (each measured
round: number, outcome, candidate count), a Discussion paragraph labelled "Post-hoc sensitivity
(not pre-registered)" and a dated note under "Post-hoc analyses" in `prereg-models.md`. No table.
Paper 18 pages before and after. Not pushed; no tag moved: waiting for Kaan's OK.
**Found** As Kaan expected: three loops diverge at +3 (DeepSeek P r4 45->48, GPT-6 Luna S r1
40->43, MiMo P r1 38->41); loops with a kept edit 5 -> 7, models 3 -> 5; ceiling 47 -> 48;
no-effect keep rate 3.9% at +4, 10.1% at +3 (binomial, D ~ Bin(50, 0.08)). At +4 no loop
diverges, which checks the walk against the logged decisions.

### 2026-12-20 evening — Qwen3.8 in the app: measured, then forgiving live runs
**Measured** (scratch script through `ui/live.py::LiveRun`, simulated patient,
`budget.live.toml`): Qwen3.8 P on the 22 dev tasks submitted 19 and gave up on 3 (dev-007,
dev-011, dev-020), each "report_plan: no valid report in 8 turns"; scored 18/22 (dev-021 missed
two preferences); 0.0816 USD.
**Did** `MultiAgent(forgiving=True)`, used by `ui/live.py::live_arm` only: an agent out of its 8
turns gets one last call in which only its report counts (`LAST` in `agents/system.py`), and
Intake's choices that are no choice of the treatment are dropped after its correction when no
other problem remains. `make_arm` never sets it (test). Note in `prereg-models.md`; one sentence
in the paper's app paragraph; README.
**Found** Intake's report that does not fit the catalog was already sent back once; the side
session's proposal to add that was moot. Rerun of the three gave-ups with the change: all three
submitted, 2/3 scored; the last call fired in one (dev-011, which succeeded); the other two
reported in time on this run, so the rate effect is not measured. 0.0186 USD.

### 2026-12-20 evening — The project guide in the paper and the README
**Did** `plan/guide-into-paper.md`: the guide's content minus the likely questions, the talk plan
and the feedback session. `medivade paper` now writes `table-study-rows.tex` (Table XI: each
model's P-feedback, P-solver, NoTools, failures, faithfulness, latency, spend) and
`table-engines.tex` (hosts and prices), with `models.*` and `spend.*` keys. The paper gained
Fig. 2 (P-plan's fixed graph), "Calling the models", the rows' parts, definitions, the code and
the spend; 18 pages. README: At a glance, How it works (`docs/architecture.png` cropped from the
paper), How it is evaluated, the engines table, a shallow-clone note.
**Found** P beat P-feedback and P-solver within every model's Holm family in all 10 reported
conditions (largest Holm p 0.013, Qwen3.8 off); R beat P on the local model only. The ledgers
total 81.04 USD without the app's live ledger, which is left out because live runs keep adding
to it; the study's seven models 55.29 USD under caps of 317 USD. A shallow clone fails 11 tests
(the `eval-v2` tag); `git fetch --unshallow --tags` fixes it.
**Didn't work / dropped** The guide says Gemma paraphrased the unseen phrasings: false, they are
hand-written in `data/tasks/phrases.toml`, and no ledger has a Gemma call. The guide's MCP server
"exposes the tools": it exposes `finance_apr` only. "Python 3.12" in the prose trips the
decimal scan, so the paper names no version. Typing the per-model numbers by hand was not an
option (`test_latex` scan), hence the generator change.

### 2026-12-20 evening — Onboarding, and the code on Linux and Windows

**Did** Kaan asked for onboarding in the app, the README and the paper, for the code to run on
the instructor's Mac or Windows, and for a check that every change reached the paper and
GitHub (`plan/onboarding-platforms.md`; D-1 A, D-2, D-3, D-4 approved before the first fix, `b2b93fd` at 15:56). Start here's
setup check; the README's Quick start with commands for each OS and the CI badge; the paper's
footnote, Getting started and measured Platform text; `docs/rubric.md` (it said six pages);
`.gitattributes`; a lazy `fcntl`; `-X utf8` for the app; the CI on three OSes. Tag and release
moved to `53574d4`.
**Why** On a fresh clone the README's app command failed with no `.env` ("No environment file
found"), and nothing had run on Windows. CI is the only way to run Windows from here, so the
no-YAML rule (D1) got a `.github/workflows/` exception.
**Measured** On this Mac a Latin-1 locale run passed 841 tests and a CRLF checkout failed 27;
`.gitattributes` took that to 0. On CI the encoding broke nothing on Windows. Three tests matched
`/` in paths and were fixed. The temporary `tools/platform_check.py` re-ran the oracle on all 362
tasks: 50 differ on Linux x86-64 and 51 on Windows x64, every one only in `solution.segments`.
Status, objective, phase starts and every label field match, so these are ties between optimal
plans. Scoring and `medivade paper` never run the solver.
**Decided (Kaan, before `d0af3ec` at 16:14)** The five exact-plan tests run on macOS on Apple silicon only, and
`tests/test_oracle_platform.py` checks the rest everywhere.
**Didn't work**
- The first push of `ci-platforms`, refused by `test_no_yaml` before the exception.
- `\thanks` in the title, which printed nothing: IEEEtran locks it out in conference mode, and
  then `\url` failed as a moving argument.
- `monkeypatch.setattr(guard.sys, ...)`, which mypy refused because `sys` is not exported.
**Not done**
- The encoding sweep of all 197 calls (option B): CI showed no need.
- The traces download, which is unverified (Next 8).

### 2026-12-20 afternoon — The instructor's feedback: paper, app, model choice, local model
**Did**
- Kaan reported a feedback session with the instructor: the harness, Table I with the
  solver, and the app's use had to be clearer. `plan/feedback-clarity.md` (approved 13:10;
  intent and spec folded into it for the deadline) is done:
  - paper (`ab33de6`, the checker's fixes `f1c329e`): the harness table, Table I's key, the
    solver paragraph, the Discussion summary, the evaluation harness, the app's pages;
  - app: Start here and the Results key (`9a14014`), the model choice (`9e128e9`), the
    task-graph choice (`b04ccce`), `Lenient` for the local model (`1a25033`);
  - README, the release PDF from `ddf16ba`, the tag moved to `c563fea`, the release notes.
- Proof: each new test seen failing on a known-bad input; the freeze test seen failing on each
  new path, then passing with the two notes of 2026-12-20 in `prereg-models.md`; screenshots of
  every changed page; a read-only checker against the code; one paid live check per model
  ($0.0120 in all; the live ledger is at $0.0400 of $4.00).

**Why**
- The harness table has no number: as a float it became Table I and pushed the results
  table, which Kaan and the instructor call Table I, to Table II.
- Start here is its own page (Kaan), which needs a freeze note; Overview could have held it
  without one.
- The fixed pipeline for the local model: in the study its P-plan solved 44.0% of the test
  tasks against P's 29.5% (Holm 0.002); today its P emitted a one-step graph twice.
- `Lenient`: the study's failed local P-plan runs were mostly `plan_solve` arguments with
  `None` written as a word (about 165) or a name in a second pair of quotes (about 40).

**Didn't work**
- The paper's first core example, "a monthly budget and a finish day", can never be a core:
  the monthly total does not depend on the start days (`solver/model.py`). Now a monthly and a
  down-payment budget, the commonest real core.
- Start here first said the page shows a simulated patient's turns live; it shows them only
  when a person answers (`views.py`).
- The freeze test reads `git diff eval-v2 HEAD`, so an uncommitted new file passes it; it
  fails only once committed.
- Headless Chrome's `--screenshot` with `--virtual-time-budget` caught only Streamlit's
  skeleton; a real-time DevTools script worked (the Chrome extension was not connected).
- Streamlit drew three docstrings below constants in `start.py` on the page; they are
  comments now (`test_no_page_script_draws_a_stray_string` catches it).
- Local with P-plan, before the repair, gave up on dev-000: Intake dropped the patient's
  down-payment answer to null, and the Planner tried five times to relax a preference it had
  never set. That is the model's state tracking, not fixable tonight.

**Stopped at** nothing in progress; Kaan is compacting the context before any further task.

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
