# Model study — build and run plan

Spec: `spec/model-study.md` · Pre-registration: `prereg-models.md` · Intent:
`intent/model-study.md` (all approved 2026-12-08) · Status: approved 2026-12-08, with
amendments A1–A15, the engine spike (under $0.05) and the Haiku smoke round (under $0.25)

## Context

Proposal II-G promises seven models with self-improvement off and on; none of it exists. The
final project is due 2026-12-20. The spec says what to build and the prereg fixes the
parameters. This plan gives the order, the checks, the risks and the proof.

It also lists 15 amendments to the spec and prereg. These were found when the code was read
against the documents: an independent planning agent's review, then Claude's checks of each
finding at its file:line.

**Dates:**
- build: 12-09 to 12-11;
- tag `eval-models`: 12-11, evening;
- runs: 12-12 to the cut-off on 12-17 at 18:00;
- results and paper: 12-17 to 12-18;
- package: 12-19.

## Amendments to the spec and prereg (approved with this plan)

Each is written into the spec or the prereg, dated, in the freeze commit before the tag.

| # | Finding (checked) | Amendment |
|---|---|---|
| A1 | IN-1 puts the nine files in one folder; IN-3 says a P folder holds eight files and an S folder one. The two contradict each other. | `instructions/eval-v2/p/` (8 files) and `instructions/eval-v2/s/react.md` |
| A2 | C5 holds only if P's Improver cannot edit the two ablation Planners | P's allow-list is the six files P runs: orchestrator, intake, ask, clinical, planner, explainer |
| A3 | A response that fails to parse raises before the budget records it (`client.py:77` against `:81`), so spend is undercounted | Add `llm/client.py` to the allowed paths. A response that fails to parse is recorded at the call's worst-case cost. |
| A4 | The taxonomy checks the pathway and intake stages before "gave up" (`taxonomy.py:145-160`); the prereg says the new stops land in "gave up" | No code change. The new stops are staged by eval-v2's rule, like every stop but `submitted`. Correct the prereg line and AN-2. `taxonomy.py` drops out of the changed files. |
| A5 | Each `medivade run` loads the working tree when it starts, so an edit during the runs changes live code | `study run` refuses unless `src`, `data` and `engines.toml` equal the tag, apart from adapter-fix commits listed by hash in the prereg. Runs go from the main checkout; work after the tag goes in a worktree. |
| A6 | No remote or local engine has ever been called. A refused pin or adapter bug found after the tag drops a model or restarts it. | Before the tag: the two-turn spike of `spikes/engines.py` on the 5 remote engines, under `budget.spike.toml` ($5 cap, $0.0005 spent; **under $0.05, needs your yes**), and the local spike (free). Ollama is installed on 12-09, already approved. |
| A7 | IM-5 limits only the digest. The whole Improver request (prompt files, own instructions, log, conversation) can pass the local ceiling of 12,384 tokens, and 4,096 output tokens is more than the 4,000 headroom every engine keeps (`engines.py:20`). | The files go in the first message. The tools are `write_file` and `finish`. The whole request must fit under the ceiling, the log shows the last 3 rounds, and output is capped at 4,000 tokens. An Improver request over the ceiling ends the round as "no edit". The digest takes failures round-robin across failure stages, then by task ID: IDs 000–009 are all hard tasks, so taking IDs in order would bias the digest. |
| A8 | The import contract sees direct imports only, and `runner` and `evaluation` reach `groundtruth` | `improve/` may not import `groundtruth`, `runner`, `evaluation` or `study`. Scoring and the digest are passed in. |
| A9 | The unchanged report code counts n from the traces present but treats missing tasks as failures, and crashes on a missing health-blind original (`report.py:115, 151-154, 373-374`) | A report at the cut-off covers the tasks every row of that condition finished. `study` builds that filtered input; the report code stays unchanged. |
| A10 | `git diff eval-v2 HEAD -- src` already shows `cli.py` and four `ui/` files, from the eval-v2 results commit `75df5ea` | Those are listed as known exceptions in the allowed-paths check |
| A11 | `compare` "refuses a missing report", while the prereg skips models and stops at the cut-off. The Holm family sizes assume every test ran. | Each Holm family is the tests that ran. A missing report must match a recorded skip or stop. "Altered" means the report's sha256 differs from the one recorded when it was written. |
| A12 | The prereg's "loops for P and S side by side" conflicts with "the local model runs one row at a time" | The local model's two loops run one after the other |
| A13 | `--resume` that checks only that a trace exists could reuse a candidate's traces for another candidate | A trace is skipped only if it is complete and its `Start` matches the row, run, engine and prompt-set hash. Traces are written atomically: a temporary file, then `os.replace`. |
| A14 | Qwen3.8-Flash's live price (OpenRouter, 2026-12-08) is $0.113/$0.382 per million, against $0.15/$0.47 in `engines.toml` | Recorded in the prereg. `engines.toml` is left as it is: spend is recorded at the higher of the table and the provider's reported cost, so it errs high. |
| A15 | Writing the paper's formatting code before the tag costs a day the runs need | `latex.py`'s study tables and keys are written after the tag, in a worktree. They only format `summary.json`; every statistic is computed by `compare`, which is frozen at the tag. |
| A16 | The engine spike (2026-12-08): DeepSeek's own host fails `data_collection: "deny"` ("Filter by Data Policy removed deepseek") | Pin `deepinfra/fp8` (Kaan, 2026-12-08), reported as a design choice: `spec/model-study.md` section 5, the prereg's model table and deviations, and the paper's setup and threats |

**Threats added to the paper:**
- The champion's held-out score is never re-measured, so later keeps are harder; expect futility stops.
- The local model's NoTools requests often pass 12,384 tokens, so they fail as `too_large` by
  construction. The planning agent counted 46 of Haiku's 355 NoTools requests over that ceiling;
  Claude rechecks the count in step 0.

## Files that change

**New:**
- **Prompt files:**
  - `src/medivade/instructions/__init__.py`: the loader, the `PInstructions` and
    `SInstructions` types, and a hash with a pinned encoding;
  - `src/medivade/instructions/eval-v2/{p,s}/*.md`;
  - `src/medivade/instructions/improver.md`.
- **`src/medivade/improve/`:** the Improver agent, `write_file` and `finish`, and the loop.
- **`src/medivade/study/`:** the digest, `study run`, `study improve`, `study spike` and
  `study compare`.
- **Budget files:** `budget.models-<engine>.toml` × 7.
- **Tests:**
  - `tests/test_instructions.py`;
  - `tests/test_gitignore.py`;
  - `tests/test_freeze.py`;
  - `tests/improve/`;
  - `tests/study/`;
  - fixtures: 3 small real eval-v2 traces (P, P-solver, S) and the remote engines' spike turns.

**Changed:**
- **Agents:** `agents/system.py`, `agents/orchestrator.py` and `baselines/react.py`. Prompts
  come from the passed-in set; the constants stay as aliases.
- **Runner and traces:**
  - `runner.py`: the two error stops;
  - `trace.py`: the `Stop` values; `Start.instructions`, excluded when `None`; atomic
    `write_trace`;
  - `replay.py`: all three wire formats;
  - `llm/client.py`: A3.
- **Tasks:** `groundtruth/task.py` and `groundtruth/generate.py` (`train`, `heldout`).
- **CLI, `cli.py`:**
  - `make_arm`;
  - `run --instructions` and `run --resume`;
  - exit codes for errors that stop a batch: 3 budget, 4 rejected, 5 infrastructure;
  - the new splits;
  - the `study` subcommands.
- **Tests and config:** `tests/test_import_contracts.py` (`instructions`, `improve` and A8);
  `.gitignore`.
- **After the tag, in a worktree:** `evaluation/latex.py`, the paper's sections, the README.

**Not touched:** the tools, solver, scoring, checker, oracle, simulator, statistics, report
code, taxonomy, the app, and `llm/adapters/anthropic.py`.

## Order of work

Each step is one commit, unless it says otherwise. Each ends in a check that can fail, run bare
and never piped. The "gate" is `uv run pytest -q`, `uv run mypy --strict src tests`,
`uv run ruff check .` and `uv run ruff format --check .`. The "report cmp" is
`uv run medivade report --runs runs --prefix test --out <tmp>`, then
`cmp <tmp>/report.json runs/results/test-v2/report.json` and the same for `report.md`.

**0. Baseline (no commit).** The gate at HEAD was green on 12-08 (576 passed). Run the report
cmp now. It must be identical before anything changes, or every later "unchanged" claim proves
nothing. Recheck the 46/355 NoTools count.

**A. Refactor with no behaviour change (12-09)**
1. **`.gitignore` (RN-7).** `test_gitignore.py` (`git check-ignore` on a nested trace) fails
   first, then passes.
2. **The prompt files (IN-1, A1).** Written as `constant.encode()` by a scratch script that is
   not kept. The byte-identity test reads `git show eval-v2:<file>` through `ast`, and is seen
   failing on an added newline.
3. **The loader and its pinned hash (IN-3).** Byte reads, with no newline translation. Tests
   cover the bad folders, a pinned eval-v2 hash, and `instructions` in the import contract.
4. **Plumbing (IN-2, IN-5).**
   - The marker test: a scripted LLM keyed by markers at the start of each file, one case per
     LLM row.
   - `ReplayLLM` replays the 3 committed real eval-v2 traces with no divergence and an equal
     `End`.
   - The 576 existing tests pass unchanged.
5. **`Start.instructions` (IN-4).** An eval-v2 `Start` line round-trips byte for byte, and
   `engine: null` is kept. `run_task` defaults to `None`, so `test_runner.py:157` stays green.
   Then the report cmp.
6. **`run --instructions`, `make_arm`, exit codes.** CLI tests: a bad folder exits 2 with an
   empty ledger, and each exit code is checked with a fake transport.

**B. Error stops, replay, resume (12-09)**
7. **RN-1 and A3.**
   - Scripted errors: `ModelOutputError` and `RequestTooLarge` end their task, including one
     raised in the parallel Clinical thread. The others still stop the batch.
   - A response that fails to parse is in the ledger at its worst-case cost.
   - Then the report cmp.
8. **AN-1.** One test per wire format, built with each adapter's `build_request`. Then the
   report cmp.
9. **RN-2 and A13.** A free R run on 3 dev tasks with one trace deleted, one truncated and one
   with a foreign hash. Exactly the right tasks rerun, or the run is refused.

**C. Engines before the tag (12-09; the paid part needs your yes, given with this plan)**

10. **The local model.**
    - Ollama through Homebrew at a pinned version, with `OLLAMA_CONTEXT_LENGTH=16384` in the
      server's environment. Then `ollama pull qwen3.5:4b`.
    - Then `spikes/engines.py qwen3-5-4b-local`.
    - Checks: `ollama ps` shows context 16384; `prompt_tokens` > 4096 on a request of about 10k
      tokens; the raw message has no reasoning; `reasoning_effort` is accepted.
11. **The remote engines.** `spikes/engines.py` on the five remote engines, under
    `budget.spike.toml`, under $0.05.
    - The fixtures are committed and `tests/llm/test_recorded.py` is extended to them.
    - An adapter bug gets its own commit, failing test first. Before the tag no deviation is
      needed, only a line in the prereg.

**D. Tasks (12-10)**
12. **TK-1, TK-2, TK-4.** The regeneration test, extended to six files, passes with the four
    old files byte-identical (sha256 equal to the prereg). The shape test checks 10/20/20 and
    every hard kind. The CLI parse tests pass.
13. **TK-3.** One regex per unseen phrase, with its placeholders as wildcards. Seen failing on
    a planted phrase.

**E. Study infrastructure (12-10)**
14. **The budget files (RN-4).** A file test checks each cap against the prereg and refuses
    another provider.
15. **`study run` (RN-3, RN-5, RN-6, A5, A9).**
    - It takes `--stage` and `--dry-run`. It caps rows at 3 per model, at most 1 of them S (1
      row for the local model).
    - It makes the RN-6 copies, opens the gate (the tag and the prereg), runs the code-equals-
      tag guard, writes `steps.jsonl`, applies the 0/22 dev skip, and retries an
      infrastructure exit once after 60 s.
    - It builds the filtered report input.
    - Checks: an exact dry-run command list for off and on; the guard refusing on a dirty
      `src` in a temporary repository; 150 of 200 traces giving a report on the finished tasks.
      Then the free R and R-gold run on dev, train and held-out.
16. **`study spike` (RN-8).** A test against the committed fixtures, plus one S dev task with
    a scripted transport.
17. **`study compare` (AN-4, A11).** Tests for a missing report (refused unless recorded),
    an altered report and a skipped model. On Haiku's eval-v2 report it reproduces P against
    S, p = 0.418.

**F. The Improver (12-10/11)**
18. **`write_file` and `finish` (IM-2, IM-3, A2, A8).** One test per refusal: a path, `..`, an
    unknown name, an ablation Planner, a second write, an empty file, a changed first line,
    over 3× the size, an edit equal to one already reverted. Plus the import contract.
19. **The digest (IM-4, IM-5, A7).** A value the patient never stated is absent. The order is
    round-robin across stages. The whole first request fits at 12,384 tokens.
20. **The agent (IM-1, A7).** Checks the engine and ledger of every call, the 4,000-token
    output cap, and that an over-ceiling request ends the round as "no edit".
21. **The loop (IM-6 to IM-9).**
    - Mechanics: one folder per candidate; the champion swapped atomically.
    - Checks: a candidate one short of +4 is reverted, byte for byte; one at +4 is kept;
      recursion runs after rounds 3 and 6; each stop fires; a loop killed during round 3
      resumes without reusing a foreign hash's traces.
22. **The seed `improver.md`.** It passes the loader and the English scan.
23. **`study improve` wiring.** A test that its constants equal the prereg's numbers (50, 50,
    8, +4, rounds 3 and 6, futility 3, 12 calls).
24. **Smoke test, needs your yes with this plan.** One round on Haiku with 5 train and 5
    held-out tasks, under `budget.approved.toml` ($11.47 left), under $0.25. Checks the log
    record, the measured digest size, and the ledger. It is disclosed in the prereg as done
    before the tag.

**G. Freeze (12-11)**
25. **The prereg.**
    - A1–A15, dated.
    - The hashes: `train.jsonl`, `heldout.jsonl`, the p and s prompt sets, `improver.md`.
    - The live prices, and the steps done before the tag (spikes, smoke test).
    - Check: `test_freeze.py` matches the hashes to the files and the allowed paths to
      `git diff --name-only eval-v2 HEAD -- src` with the A10 exceptions. Gate.
26. **A fresh read-only verifier** checks the build against this plan and the spec. Its
    correctness findings are fixed. Then the gate, the commit, the tag `eval-models` and the
    pushes. Read back with `git ls-remote --tags origin eval-models`.

**H. Runs (12-11 evening to 12-17 18:00)**

27. **Order and setup.** The local queue starts first, from the main checkout, equal to the
    tag. Then Anthropic (Haiku on), OpenAI, and OpenRouter (DeepSeek, MiMo, Qwen, GLM), each
    in the prereg's order, under `caffeinate -dims`.
    - **Before the paid queues (your part):** top up OpenAI and OpenRouter.
    - **Daily:** trace counts per folder, ledger totals against the caps, and the provider
      dashboards reconciled.
    - **After each model:** reports, then commit and push. The traces go up as a release
      asset only with your yes.
    - **Re-plan:** after the first OpenRouter dev run, from its seconds per task.
    - > Note (2026-12-08, from the second pre-tag verifier): start each queue in its own
      process group (`setsid`), run every paid command as
      `env -u OPENAI_API_KEY uv run --env-file .env ...` while the session still exports the old
      key, and stop a queue only with Ctrl-C in its terminal or `kill -INT -<pgid>`: that
      records every started run in `steps.jsonl`, while `kill <pid>` leaves its runs orphaned
      and unrecorded. Merge the paper worktree into `main` only after the local model has
      stopped, since every run checks that the code equals the tag.

**I. Paper code, during the runs, in a worktree (A15)**

28. **`latex.py`.** `numbers-models.tex` holds `\@namedef` lines only, since `\res` already
    exists, plus the study's tables, built from a fixture `summary.json`.
    - The two directory-listing tests are updated (`test_latex.py:42`, `test_cli.py:179`).
    - The prose scan accepts the `models.*` keys.
    - No cap or cost is typed in the prose.

**J. Results (12-17/18)**

29. **`study compare` on the finished reports, and `medivade paper`.** The worktree branch is
    merged after the cut-off. Then the prose (WR-2) and the README (WR-3).
    - Checks: gate; `tectonic -X compile main.tex` exits 0; a fresh read-only checker for MS8.

## Risks (riskiest first)

1. **The build itself:** 26 steps in three days, the Improver being the largest piece.
   - Caught by: a checkpoint at the end of 12-10. If D and E are not done, Claude tells you and
     re-plans; one option is a parallel worktree for F, which is your call.
2. **Engines never called.**
   - Caught by: steps 10–11, before the tag, when a fix is cheap.
   - Pins checked for free on 12-08: every pinned endpoint exists and supports `reasoning` and
     `tools`. Acceptance of `data_collection: "deny"` is unknown until step 11.
3. **Live code changing during the runs.**
   - Caught by: the A5 guard in every `study run`; the paper work goes in a worktree.
4. **Schedule of the runs.** About 68 h on the OpenRouter queue at Haiku's speed.
   - Caught by: daily counts, run 0 first, and the re-plan after the first OpenRouter dev run.
5. **The local model:** a silent cut of the context, ignored `reasoning_effort`, `too_large`.
   - Caught by: step 10's checks.
6. **Prompt files not equal to eval-v2, or a prompt site still reading a constant.**
   - Caught by: steps 2 and 4 and the report cmp.
7. **Loop data mixed across candidates.**
   - Caught by: A13 and the kill-and-resume test.
8. **Budget.**
   - Undercounting: A3.
   - Three processes on one ledger can overshoot by two worst-case calls; accepted, as in
     eval-v2.
   - A half-written ledger line read by another process stops a batch; it is resumed.
9. **mypy strict in the new packages.**
   - Caught by: the gate in every step, and the `JSON_OBJECT` and `TypeAdapter` patterns.
10. **Model-written text in committed files** (prompt files, log diffs).
    - Caught by: the English-only scan before each commit.

## Proof

| Requirement | Proof |
|---|---|
| IN-1 to IN-5 | steps 2–5: the byte test (seen failing), the loader tests, the marker test, the real-trace replay, the `Start` round trip, the report cmp |
| RN-1, RN-2 | steps 7 and 9 |
| RN-3, RN-5, RN-6 | step 15, and the free R run |
| RN-4 | step 14 |
| RN-7 | step 1 |
| RN-8 | steps 10, 11 and 16; `spike.json` per model |
| TK-1 to TK-4 | steps 12–13 |
| IM-1 to IM-9 | steps 18–24 |
| AN-1, AN-2 | step 8 and the report cmp; AN-2 is restated by A4 |
| AN-3, AN-4 | steps 15 and 17 |
| WR-1 to WR-3 | steps 28–29 |
| MS4 | step 25's `test_freeze.py` |
| MS6 | ledger totals against the caps in each report |
| MS8 | step 29's checker |
