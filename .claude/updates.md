# Updates — DSAI 582 Agentic AI (final project: Medivade)
_Where this project stands. CLAUDE.md holds how it works._

## Now
- **The model study (proposal II-G) is built and frozen; no study run has started.**
  - Tag `eval-models` = `a13285f`, pushed and read back from GitHub; `prereg-models.md` binds
    from it, and the study's gate reports open.
  - Documents, all approved 2026-12-08: `intent/model-study.md`, `spec/model-study.md`,
    `prereg-models.md`, `plan/model-study.md` (29 steps; amendments A1–A16).
  - Gate at `87bdf69`: `uv run pytest -q` 777 passed; mypy, ruff check and format clean.
- **Nothing runs except the Ollama server** (`ollama serve`, PID 64850 when started 2026-12-08
  15:30, `OLLAMA_CONTEXT_LENGTH=16384`, log `~/.ollama/serve.log`). A reboot stops it; restart it
  with that variable set (`brew services` would not pass it).
- **Spent on preparation:** engine spikes $0.000666 (`budget.spike.toml`); two smoke rounds on
  Haiku $0.161 (`budget.approved.toml`). The seven study budgets (`budget.models-*.toml`, $317 in
  all) are untouched.
- **Deadline 2026-12-20:** a GitHub link (the repo is still private), a video of at most 5
  minutes, the IEEE article. Run cut-off for the paper: 2026-12-17 18:00. Viva date not announced.
- **eval-v2** (tag `eval-v2`): P 176/200, S 182/200, not significant. The paper (10 pages) does
  not yet mention II-G.

## Next
1. [ ] **Access checks before any paid run** (print no secret, only key names, last four
   characters and status codes):
   - `.env` holds `ANTHROPIC_API_KEY`, `OPENAI_API_KEY` and `OPENROUTER_API_KEY`;
   - the shell exports no older key: on 2026-12-08 the session exported an `OPENAI_API_KEY`
     ending `NWgA` (rejected), while `.env`'s ends `qcoA`. The shell wins over `--env-file`; if
     it still exports one, prefix every paid command with `env -u OPENAI_API_KEY`;
   - free key checks, status codes only: Anthropic `GET /v1/models`, OpenAI `GET /v1/models`,
     OpenRouter `GET /api/v1/key` (it also shows the key's usage and limit);
   - Ollama answers at `http://localhost:11434/api/version`;
   - the study's gate is open and the four-command gate is green;
   - Kaan confirms credit: OpenAI at least $45 with its monthly limit at or above it, OpenRouter
     about $255, Anthropic $29 of headroom.
2. [ ] **On Kaan's go: a launcher outside the frozen code, and the four queues**, each in its own
   process group (`setsid`), under `caffeinate -dims`, logging to a file:
   - local `qwen3-5-4b-local` first; Anthropic `haiku-5-5` (on condition only); OpenAI
     `gpt-6-luna`; OpenRouter `deepseek-v4-1-flash-1017` → `mimo-v2-6-flash` → `qwen3-8-flash` →
     `glm-5-3-flash`;
   - each model, in the prereg's order: its price checked on the provider's page (a change goes
     into the prereg before the run) → `medivade study spike --engine E` → `study run
     --condition off --stage dev`, then `--stage run0` (not Haiku) → `study improve --system p`
     and `--system s` side by side (the local model's one after the other) → `study run
     --condition on --stage dev`, then `run0` → off `repeats` and `blind` (not Haiku) → on
     `repeats` and `blind` → `study report --engine E --condition off|on` (and `--prefix dev`);
   - exits: 0 done, 2 refused, 3 the cap, 4 a rejected request, 5 the provider unreachable;
     every command is safe to rerun (`--resume`, the loop's log).
3. [ ] **Each day:** trace counts per folder, ledger totals against the caps, the provider
   dashboards reconciled; after each model, its reports committed and pushed (traces as a
   release asset only with Kaan's yes).
4. [ ] **Re-plan** after the first OpenRouter dev run, from its seconds per task.
5. [ ] **At the cut-off, 2026-12-17 18:00:** stop each queue with Ctrl-C in its terminal or
   `kill -INT -<pgid>`, never `kill <pid>`; `study report` for every condition with runs; `study
   compare --cut-off`.
6. [ ] **The paper (A15):** the study's keys and tables in `evaluation/latex.py`, written in a
   worktree after the tag and merged only after the local model stops; the study in the setup,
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
- **The model study:** `medivade study run|spike|report|compare|improve`; a study command runs
  only from code equal to the tag `eval-models` (`medivade.study.guard`), one model per
  provider account at a time (locks under `runs/models/locks/`); paid commands read keys from
  `.env`, and the shell's variables win over it.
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
