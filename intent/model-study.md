# Model study: the eval-v2 protocol on six more engines

Status: draft 2026-10-24, on hold. Kaan first asks the instructor about the project proposal,
which is being rewritten to list this study as a further development. Nothing is approved, installed or spent.

Parent: `intent/personalized-health-financing.md`. This revives SC7 of amendment A1, which A2
moved to stretch, at a larger size. Kaan's decisions of 2026-10-24 are logged in
`.claude/updates.md`.

## Problem

- **One model behind every number.** Every LLM result in the paper comes from Claude Haiku 5.5.
  The paper names this as a threat to validity ("the ranking of P and S may differ with another
  model") and lists another model as future work.
- **The other engines were never used.** `engines.toml` configures six more engines, with
  adapters for the OpenAI Responses API and for OpenAI-compatible endpoints. None has made a real
  call: all 49,745 spend-ledger rows are `haiku-5-5`.
- **The planned study was cut.** A1 planned SC7: P, S and S-Pi on a 60-task subset with seven
  engines. A2 moved it to stretch. On 2026-10-24 Kaan chose to run the whole eval-v2 protocol on
  each engine instead.
- **Rubric line:** experimental evaluation, with the comparison against baselines repeated on
  seven models. The paper's results and threats to validity, if Kaan decides the results go
  there (open question).

## Proposed outcome

**Same work, other models.** For each engine below, the protocol of `prereg.md` (v2) runs with
nothing changed but the engine. One model finishes before the next starts, in this order:

1. `gpt-6-luna` (OpenAI)
2. `deepseek-v4-1-flash-1017` (OpenRouter, pinned to DeepSeek)
3. `mimo-v2-6-flash` (OpenRouter, pinned to Xiaomi)
4. `qwen3-8-flash` (OpenRouter, pinned to Alibaba)
5. `glm-5-3-flash` (OpenRouter, pinned to Z.AI)
6. `qwen3-5-4b-local` (Ollama on this Mac)

**The protocol for each model**, as for Haiku:
- **Spike:** one dev task with S, to check the adapter, the routing and the thinking setting
  before anything larger runs.
- **Dev:** the 22 dev tasks on the six LLM rows, with no tuning.
- **Test:**
  - run 0 of P, S, P−plan, P−feedback, P−solver and NoTools on the 200 test tasks;
  - runs 1 and 2 of P and S;
  - the health-blind check: P, S and NoTools on the 20 flipped cases, and a second NoTools run of
    the originals.
- **R and R-gold** call no model. They are rerun into each model's folder at no cost, so every
  per-model report has all eight rows.
- **The same analysis:**
  - exact McNemar of P against each other row on run 0, Holm-adjusted;
  - Wilson and Newcombe intervals;
  - the spread over three runs;
  - failure stages.

**Comparison.** One table of the seven models: Haiku's eval-v2 results plus the six new ones.
For each row it gives:
- success, with intervals;
- P − S, with its McNemar p;
- the ablation gaps;
- the run-to-run spread;
- cost, latency and tokens;
- failure stages.

**Success criteria.** Results are reported whatever they are.
- **MS1.** Each model's run folders are complete: 200 traces per test run, 20 per health-blind
  run, 22 per dev run. Otherwise the stop is recorded, with the count reached. A stop is one of:
  - the budget cap;
  - a provider stop;
  - an adapter failure handled under the policy below;
  - the model could not run.
- **MS2.** Each model has `runs/results/models/<engine>/report.{json,md}`, written by the
  existing `medivade report` code.
- **MS3.** A new comparison command builds the seven-model table from the seven `report.json`
  files. A test shows it fails on a missing or altered report. Every number in the table is a
  number in one of those files.
- **MS4.** The system did not change: between `eval-v2` and the study's tag `eval-models`, the
  diff touches only the allowed paths (see Constraints).
- **MS5.** No model spends past its cap. Each model's ledger total is reported next to its
  estimate.
- **MS6.** A fresh, read-only checker compares the results with `plan/model-study.md` and
  reports every mismatch.

## Affected users and systems

- **Kaan:**
  - approvals;
  - account top-ups (OpenAI, OpenRouter);
  - the Ollama install.

  The grader too, if the results go into the paper.
- **External services:**
  - the OpenAI API;
  - OpenRouter, with each model pinned to one provider;
  - Ollama on this Mac (`qwen3.5:4b`, 3.3 GB);
  - GitHub release assets for the traces, uploaded only with Kaan's yes.
- **Repo, added:**
  - run folders under `runs/models/<engine>/`;
  - `runs/results/models/<engine>/` and the comparison table;
  - one budget file and one ledger per model;
  - a tracked run script for the protocol;
  - the comparison command and its tests;
  - `prereg-models.md`;
  - this intent, its spec and its plan.
- **Repo, changed:**
  - `.gitignore`: `runs/*/traces/` becomes `runs/**/traces/`. The current line matches only one
    folder level, so nested trace folders (about 250 MB per model) would enter git.
  - Adapter or transport files, only under the policy below.
- **Not touched:**
  - the agents, prompts, tools, solver, tasks, simulated patient, oracle and checker;
  - the scoring, statistics and report code;
  - the app;
  - the paper and the README, until Kaan decides.

## Constraints

- **Nothing in the system changes.**
  - The code stays at `eval-v2`. Today `git diff eval-v2 HEAD -- src` changes only result-path
    strings.
  - No tuning per model, and no prompt is adapted.
  - No sampling parameters are sent, as for Haiku: `engines.toml` sets none, and the adapters
    send `temperature` and `top_p` only when set.
  - Thinking runs at the lowest setting each model supports (A1). That is off for every model
    except GLM-5.3-Flash, which cannot switch it off and runs at "low"; its reasoning tokens are
    counted and reported.
- **Adapter bugs (Kaan, 2026-10-24, option a).** This covers a model stopping because our request
  is wrong, for example a parameter the API rejects or a response field read wrongly.
  - The fix goes only into `src/medivade/llm/adapters/chat.py`,
    `src/medivade/llm/adapters/responses.py` or `src/medivade/llm/transport.py`.
  - Each fix comes after a failing test that reproduces the bug.
  - `anthropic.py` is not touched, so Haiku's results stay valid.
  - Each fix is a dated deviation in `prereg-models.md`, and that model restarts at its spike.
  - A model's own behaviour, such as a malformed tool call or a wrong answer, is never fixed. It
    scores as a failure.
- **Order and concurrency.**
  - Models run one at a time.
  - Inside one model, at most three LLM rows run at once, and at most one of them is S, as for
    Haiku (Kaan to confirm).
  - The local model runs one request at a time.
- **Money.**
  - **The estimate:** Haiku's own tokens per row times each engine's price. On Haiku's prices this
    predicts $11.54, against the $11.42 Haiku spent ($10.82 on test, $0.60 on English dev).
  - **Its limits:** other tokenizers and other behaviour can move the real cost by 30% or more.
    The estimate assumes no prompt caching, and GLM's reasoning tokens are not in it.
  - **Proposed caps:** 1.4 × the estimate, rounded up to the dollar, which is close to the ratio
    Haiku had ($15 on $10.82). GLM gets $3 more for its reasoning tokens.

  | Engine | Estimate | Proposed cap | Account |
  |---|---|---|---|
  | `gpt-6-luna` | $11.54 | $17 | OpenAI |
  | `deepseek-v4-1-flash-1017` | $16.40 | $23 | OpenRouter |
  | `mimo-v2-6-flash` | $13.60 | $20 | OpenRouter |
  | `qwen3-8-flash` | $15.61 | $22 | OpenRouter |
  | `glm-5-3-flash` | $15.79 | $26 | OpenRouter |
  | `qwen3-5-4b-local` | $0 | $0 | none (Ollama) |
  | **Total** | **$72.93** | **$108** | |

  - **OpenRouter's fee:** 5.5% on card top-ups, about $3.38 on the expected $61.39.
  - **What a cap is:** a ceiling, not a spend. Each model's budget file funds only that model's
    provider, so a call to any other provider is refused.
  - **Approval:** each cap needs Kaan's yes before that model runs.
- **Accounts.** Before each model, Kaan checks the OpenAI credit and monthly limit, or tops up
  OpenRouter. Haiku's test run stopped twice on these: once when the credit ran out, once at the
  monthly limit.
- **Data leaving the machine.**
  - Synthetic data only. It goes to OpenAI, and to OpenRouter, which forwards it to DeepSeek,
    Xiaomi, Alibaba and Z.AI. Kaan approved this on 2026-10-17 (A1).
  - Every OpenRouter request pins its provider, allows no fallbacks and sets
    `data_collection: "deny"`.
  - A provider that refuses this stops that model. A1 named `deepinfra/fp8` as DeepSeek's
    fallback.
- **Installs.** Ollama, through Homebrew with a pinned version, only with Kaan's yes.
- **Time and machine.**
  - **Remote models:** about a day each. Haiku's test runs took 5 h 40 m, including two stops.
  - **The local model:** 3–5 days by estimate, not measured.
  - **During runs:** the Mac stays awake (`caffeinate`), and nothing else runs during the local
    model's runs.
  - **Disk:** 22 GiB free on 2026-10-24.
- **Out of scope:**
  - S-Pi, whose code A2 froze;
  - a model selector in the app;
  - new rows, new tasks, a mixed-model team.

## Open questions

| Question | Who answers | By |
|---|---|---|
| The `.gitignore` change: the only edit to an existing file outside the adapter policy | Kaan | approving this intent |
| At most three rows at once inside a model, at most one of them S | Kaan | approving this intent |
| The caps above | Kaan | approving this intent, and again for each model before it runs |
| Does the data-egress approval of 2026-10-17 still hold? | Kaan | approving this intent |
| If a model solves nothing on dev (for example, it cannot call tools), does its test still run, or is it recorded and skipped? | Kaan, on Claude's recommendation | `prereg-models.md` |
| Does each pinned provider accept `data_collection: "deny"`, honour thinking off and report reasoning tokens? | Claude, reviewed by Kaan | each model's spike |
| The local model's time limit, and what happens to a request over its ceiling (16,384 context − 4,000 = 12,384 input tokens) | Kaan, after the local spike and dev measure its speed | before its test runs |
| Do the results go into the paper, the README or the app? | Kaan | after the comparison |

## Draft order of work

This is the stage outline Claude gave Kaan on 2026-10-24. It is kept here until
`plan/model-study.md` replaces it.

**Stage 0: documents, no spend.** This intent, then `spec/model-study.md`, `prereg-models.md`
and `plan/model-study.md`, each approved by Kaan before the next.

**Stage 1: preparation, no spend.**
1. The `.gitignore` line.
2. The comparison command and its tests, tried first on Haiku's own report.
3. The tracked run script. It runs only tasks that have no trace yet, so it can be restarted
   safely after a stop. It is tried first on R, which costs nothing.
4. One budget file per model, with Kaan's yes on its cap.
5. The freeze: a commit and the tag `eval-models`. From then on `prereg-models.md` binds.
6. Kaan: the OpenAI credit and monthly limit, the OpenRouter top-up.

**Stage 2: for each model in turn, seven steps.**
1. **Live check:** the price and the endpoint. A changed price goes into the prereg before
   anything runs.
2. **Spike:** S on one dev task, under one cent. It checks five things:
   - the adapter;
   - the tool calls;
   - the routing, from the trace's served-by field;
   - that `data_collection: "deny"` is accepted;
   - that thinking tokens are 0 where thinking is off.

   A failure here falls under the adapter policy.
3. **Dev:** the 22 tasks on the six LLM rows, untuned. The results go into the prereg.
4. **Test, in Haiku's order:**
   1. run 0 of every row;
   2. runs 1 and 2 of P and S;
   3. the health-blind check and NoTools' second run.

   Rules while the test runs:
   - at most three rows at once, at most one of them S;
   - the Mac kept awake with `caffeinate`;
   - after a provider stop, only the tasks with no trace are rerun, logged as a deviation;
   - at the cap the runs stop, and the report covers what finished.
5. **Counts:**
   - 200 traces per test run folder, 20 per health-blind folder;
   - the ledger total against the estimate.
6. **Scoring** and the model's report.
7. **Commit and push.**
   - The traces go up as a release asset only with Kaan's yes.
   - A short summary goes to Kaan, then the next model starts.

**Stage 3: the local model.**
1. Ollama through Homebrew with a pinned version, and `ollama pull qwen3.5:4b` (3.3 GB), both
   with Kaan's yes.
2. Its spike and dev measure its speed. Kaan then sets its time limit and decides what happens
   to requests over its 16k context.
3. Its test runs with nothing else running on the Mac.

**Stage 4: the comparison.**
1. The seven-model table.
2. A fresh read-only verifier checks it against `plan/model-study.md`.
3. The proof that the system did not change: `git diff eval-v2 eval-models` touches only the
   allowed paths.
4. Kaan decides whether the results go into the paper, the README or the app.
