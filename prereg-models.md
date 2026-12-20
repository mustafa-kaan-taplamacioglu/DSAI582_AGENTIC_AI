# Pre-registration — Medivade model study (seven models, self-improvement off and on)

Status: approved by Kaan 2026-12-08 · Binding from the commit tagged `eval-models`.
Intent: `intent/model-study.md` · Spec: `spec/model-study.md` (both approved 2026-12-08).
`medivade study run` refuses test and health-blind runs without this file and that tag (RN-5).

## What this adds to eval-v2

- **`prereg.md` (v2) stays binding** for eval-v2. Haiku's eval-v2 results are this study's
  Haiku off condition. Nothing already run is rerun or overwritten.
- **This file fixes, before any run of the study:** the models and their order; the rows and
  runs of each condition; the self-improvement loop and its parameters; the tests; the caps; and
  the rules for problem cases.
- **The proposal predicts no direction** (Section IV). Every test below is two-sided.

## What is frozen

- **Code:** the commit tagged `eval-models`.
  - `git diff eval-v2 eval-models -- src` may touch only the paths the intent and the spec
    allow: the instruction files and their loader; the three prompt-reading files;
    `groundtruth/` (two splits); `cli.py`; `replay.py`, `runner.py`, `trace.py` (spec C1, C2);
    `llm/client.py` (amendment A3); the adapters and the transport (adapter policy only); and
    the new packages `improve/` and `study/`. `evaluation/taxonomy.py` is unchanged (A4). The
    four `ui/` files and `cli.py` that eval-v2's results commit `75df5ea` changed after its tag
    are known exceptions (A10), and so are the app's Start here page, `ui/screens/start.py`,
    and its model choice in `ui/live.py`, `ui/screens/new_case.py` and
    `ui/screens/samples.py`, added on 2026-12-20 after the study (notes of that date), and the
    removal on that date of `pi/` and `tools/mcp_server.py`, which no row used. The
    paper's formatting code (`evaluation/latex.py`) is written
    after this tag: it formats `summary.json` and computes nothing (A15).
  - `data/` may differ only by `train.jsonl` and `heldout.jsonl`; `engines.toml` only by
    DeepSeek's host (A16).
  - The scoring rule, the checker, the oracle, the simulator, the tools, the solver and the
    statistics code are unchanged.
- **The off instructions:** `src/medivade/instructions/eval-v2/`, equal byte for byte to the
  eval-v2 constants (IN-1). Its hash is recorded here in the freeze commit.
- **The Improver's seed instructions:** `src/medivade/instructions/improver.md`, the same for
  every model. Its sha256 is recorded here in the freeze commit.
- **Tasks:**
  - unchanged from eval-v2: `test.jsonl` (sha256 `a36a51076bada5abcf9b77f0ffa2f27f3b609e494abfb716429569dadbd17616`),
    `healthblind.jsonl` (`cd2022532da147493cb09fa7d4f473da4b8fe8518e5527c96670de2f1e922da5`),
    `dev.jsonl` (`efb0ea39f1d41edc5042288cc52d5902dbbef9a1bf24fd972debcd82adcba2c2`) and
    `pilot.jsonl` (`66e549c4508e7206086e8a0657781e7d0ac3757ec8bb7b94bd04735dc37a3e27`);
  - new: `train.jsonl` and `heldout.jsonl`, 50 tasks each (TK-1). Their sha256 values are
    recorded here in the freeze commit.
- **Limits per case, as eval-v2:** 30 LLM calls and 60 tool calls; in P, 8 turns per agent and
  4 feedback rounds; 3 questions to the patient.
- **Scoring:** as eval-v2. A task that ends in `model_error` or `too_large` (RN-1) is a failure,
  staged by eval-v2's taxonomy like every stop but `submitted` (amendment A4).

## Models, accounts and order

| Engine | Model ID | Provider (pin) | Thinking | Account queue |
|---|---|---|---|---|
| `haiku-5-5` | `claude-haiku-5-5` | Anthropic | off | Anthropic (on only) |
| `gpt-6-luna` | `gpt-6-luna` | OpenAI | off | OpenAI |
| `deepseek-v4-1-flash-1017` | `deepseek/deepseek-v4.1-flash-1017` | OpenRouter (`deepinfra/fp8`: DeepInfra, FP8) | off | OpenRouter, 1st |
| `mimo-v2-6-flash` | `xiaomi/mimo-v2.6-flash` | OpenRouter (`xiaomi`) | off | OpenRouter, 2nd |
| `qwen3-8-flash` | `qwen/qwen3.8-flash` | OpenRouter (`alibaba`) | off | OpenRouter, 3rd |
| `glm-5-3-flash` | `z-ai/glm-5.3-flash` | OpenRouter (`z-ai`) | low (cannot be off) | OpenRouter, 4th |
| `qwen3-5-4b-local` | `qwen3.5:4b` | Ollama on this Mac | off | local, starts first |

- **Identifiers** are copied from `engines.toml`.
- **No sampling parameter** is sent to any model.
- **Every OpenRouter request** pins its provider, allows no fallbacks and sets
  `data_collection: "deny"`.
- **Queues:** one model per account at a time; the four queues run side by side (Kaan,
  2026-12-08).
- **Each model's sequence**, with the runs both confirmatory families need (run 0) first, so
  that a cap or the cut-off costs only descriptive runs:
  1. the price check;
  2. the spike (RN-8);
  3. off: dev, then test run 0 of every row (not for Haiku);
  4. the loops for P and S, side by side;
  5. on: dev, then test run 0 of every rerun row;
  6. off: runs 1–2 of P and S, and the health-blind check (not for Haiku);
  7. on: runs 1–2 of P and S, and the health-blind check;
  8. the reports.

  Inside each condition this keeps eval-v2's order (dev, run 0, runs 1–2, health-blind).

## Rows and runs

**Off condition, for each of the six new models** (the eval-v2 protocol):
1. dev: the 22 dev tasks on the six LLM rows, run 0, untuned;
2. test, run 0 of P, S, P−plan, P−feedback, P−solver and NoTools;
3. test, runs 1 and 2 of P and S;
4. health-blind: P, S and NoTools on the 20 flipped cases, and NoTools' second run of the
   originals;
5. R and R-gold on dev and test, at no cost.

**On condition, for all seven models:**
- The same tasks and runs as off for P, P−plan, P−feedback, P−solver and S, each with its
  model's improved instruction folder.
- P−feedback and P−solver read P's improved shared files and their own eval-v2 Planner files
  (spec C5).
- NoTools, R and R-gold are not rerun; their off trace folders are copied (for Haiku, eval-v2's).

**For every run:**
- **Concurrency:** inside a model, at most three LLM rows at once, at most one of them S. The
  local model runs one row at a time, and its two loops one after the other (A12).
- **No task is excluded.** A run that gives up, hits a limit, or ends in `model_error` or
  `too_large` counts as a failure.
- **Resuming:** a batch stopped by a provider error after the client's retries, a rejected
  request or the cap is resumed with `--resume`. Only tasks with no complete trace are rerun,
  and the stop is listed as a deviation.

## The self-improvement loop

**Parameters, the same for every model and for P and S:**
- **Sets:** `train` (50 tasks) to show the Improver failures; `heldout` (50 tasks) to decide
  keeps. Both are seen phrasings only, 10 easy, 20 medium and 20 hard, and share no request
  with dev, pilot or test.
- **Rounds:** at most 8.
- **Keep rule:** a candidate is kept only if its held-out successes are at least the
  champion's + 4. Otherwise it is restored.
  - *Why +4:* two runs of the same P differed on 13–19 of 200 test tasks. On 50 tasks about 4
    differ by chance, and +4 keeps an edit with no effect in about 4% of rounds.
- **Recursion:** after rounds 3 and 6, the Improver rewrites its own instruction file from the
  log of kept and reverted edits.
- **The Improver's limits:** at most 12 LLM calls and one valid edit per round; at most 4,000
  output tokens per call (amendment A7: the headroom every engine keeps below its context).
  Its digest is at most half the engine's request ceiling, cases taken round-robin across
  failure stages; a request over the ceiling ends the round with no edit (A7).
- **What the Improver sees** of a failed train task: the score fields, the failure stage, the
  end note and a condensed transcript; never the task's truth record (spec IM-4).
- **Stops:**
  - 8 rounds;
  - the cap;
  - three consecutive rounds that end with no valid edit (no edit, or refused);
  - an error that stops a batch.
- **The result:** the champion folder at the stop is that model's on instructions. It is
  committed before any on run.

## Hypotheses and tests

- **Confirmatory family 1, self-improvement:**
  - Tests: for each of the seven models, P-on against P-off and S-on against S-off. Each is an
    exact two-sided McNemar test on test run 0, paired by task.
  - Size: 14 tests, Holm-adjusted at α = 0.05, over the tests that ran (A11).
- **Confirmatory family 2, P against S across models:**
  - Tests: the P − S exact McNemar test on test run 0 for each model, once in the off and once
    in the on condition.
  - Size: two families of 7, each Holm-adjusted at α = 0.05, over the tests that ran (A11).
  - A model or condition with no report is listed with its recorded skip or stop; a report
    whose sha256 differs from the one recorded when it was written is refused (A11).
  - Disclosed: Haiku's off result is eval-v2's and was known before this registration
    (p = 0.418).
- **Within each model and condition:** eval-v2's analysis, unchanged (`prereg.md`, "Hypotheses
  and tests"):
  - P against each other row, Holm over 7;
  - Wilson and Newcombe intervals;
  - the spread over runs 0–2 of P and S;
  - breakdowns by difficulty, kind, vertical and phrasing;
  - the secondary metrics;
  - the error taxonomy;
  - the health-blind check.
- **Descriptive only:**
  - per loop: the edits kept, by model and file; the Improver's two rewrites; the held-out
    successes by round;
  - the held-out gain against the test gain, as a check for overfitting;
  - the shares of `model_error` and `too_large`;
  - cost, latency and tokens by model and condition.

## Rules for problem cases

- **A model that cannot work:** if P and S both solve 0 of the 22 dev tasks in the off
  condition, that model's off test runs and its whole on condition are skipped and recorded.
- **`model_error` triage:** in each model's spike and dev run, every `model_error` note is
  read.
  - If our parse or request is wrong, the adapter policy applies: a failing test, then the fix
    in `chat.py`, `responses.py` or `transport.py` (never `anthropic.py`), a dated deviation
    here, and a restart at that model's spike.
  - If the model's output is wrong, it stays a failure.
- **`too_large`:** a request over the engine's ceiling fails its task; the share is reported
  per model and row (spec C6). This mainly concerns the local model (12,384 input tokens).
- **Prices:** before each model's first paid call, its price is checked on the provider's
  page. A change is recorded here before the run. A cap is not raised without Kaan's yes; a raise
  is a dated deviation here that names its commit, without which the study's gate refuses (A5).
- **The cut-off, 2026-12-17 18:00:**
  - Runs still going are stopped.
  - Each report covers the tasks every row of that condition finished, and each incomplete
    folder is reported with its count (A9).
  - Whether the local model keeps running after the cut-off, for the viva, is Kaan's decision
    at the cut-off; anything after it is not in the submitted paper.

## Budget and stop rule

Caps approved by Kaan on 2026-12-08 (intent, open question 1). One budget file and ledger per
model (RN-4).

| Engine | Budget file | Ledger | Cap |
|---|---|---|---|
| `haiku-5-5` | `budget.models-haiku-5-5.toml` | `runs/spend/models-haiku-5-5.jsonl` | $29 |
| `gpt-6-luna` | `budget.models-gpt-6-luna.toml` | `runs/spend/models-gpt-6-luna.jsonl` | $45 |
| `deepseek-v4-1-flash-1017` | `budget.models-deepseek-v4-1-flash-1017.toml` | `runs/spend/models-deepseek-v4-1-flash-1017.jsonl` | $64 |
| `mimo-v2-6-flash` | `budget.models-mimo-v2-6-flash.toml` | `runs/spend/models-mimo-v2-6-flash.jsonl` | $53 |
| `qwen3-8-flash` | `budget.models-qwen3-8-flash.toml` | `runs/spend/models-qwen3-8-flash.jsonl` | $61 |
| `glm-5-3-flash` | `budget.models-glm-5-3-flash.toml` | `runs/spend/models-glm-5-3-flash.jsonl` | $65 |
| `qwen3-5-4b-local` | `budget.models-qwen3-5-4b-local.toml` | `runs/spend/models-qwen3-5-4b-local.jsonl` | $0 |

- **The estimate the caps rest on:** $223.30 in all (`intent/model-study.md`, Constraints). Spend
  on the project before the study was $25.61.
- **At a cap:** that model's runs stop, its reports cover what finished, and the stop is a
  deviation. The sequence under "Models, accounts and order" puts the confirmatory runs first.

## Before the tag (2026-12-08)

**Amendments.** Found by reading the code against this file and the spec, approved with
`plan/model-study.md` (A1–A15), and Kaan's decision on DeepSeek's host (A16); each is written into
this file or `spec/model-study.md`:
- A1 one prompt folder per system (`eval-v2/p`, `eval-v2/s`); A2 P's Improver edits the six
  files P runs, never the ablation Planners;
- A3 a reply that does not parse is recorded at its worst-case cost; A4 the new stops are staged
  by eval-v2's taxonomy, unchanged;
- A5 a study run refuses unless the code equals the tag; A6 every engine spiked before the tag;
- A7 the Improver's whole request stays under the ceiling, its output at most 4,000 tokens; A8
  the Improver's package imports nothing that reaches the ground truth;
- A9 a report at the cut-off covers the tasks every row finished; A10 eval-v2's results commit is
  a known exception to the allowed paths; A11 families over the tests that ran, and altered
  reports refused;
- A12 the local model's loops one after the other; A13 `--resume` only for traces of the same
  run, written atomically; A14 live prices recorded below; A15 the paper's formatting code after
  the tag; A16 DeepSeek served by DeepInfra in FP8.

**Steps done before the tag.**
- **Engine spikes:** a two-turn tool exchange under `budget.spike.toml` on each of the six
  engines not yet called (Haiku's ran on 2026-10-18); all answered through their adapters,
  served by the pinned hosts, with no thinking tokens where thinking is off. Spend on 2026-12-08
  $0.000666 (`runs/spend/w1-spike.jsonl`); the recordings are in `tests/fixtures/llm/`.
- **The local model:** Ollama 0.40.21 with `OLLAMA_CONTEXT_LENGTH=16384` served a 44,649-token
  prompt whole, so no request under the 12,384-token ceiling is cut.
- **Free runs:** R and R-gold on `train` and `heldout`; R-gold solved 50 of 50 on both.
- **Smoke rounds on Haiku** (build step 24), under `budget.approved.toml`, one round each on 10
  hard training tasks and 5 held-out tasks. In the first, eval-v2's P solved all 10, the digest
  was empty, and the Improver declined to edit. In the second, given R's ten training failures
  as its digest so that the edit path would run, it rewrote `clinical.md` with a general rule;
  the candidate ran from its own prompt folder, solved 4 of 5 held-out tasks against the
  champion's 5, and was reverted. Spend $0.161 in all ($0.25 approved). Neither led to a change
  of the seed instructions or the code, and nothing of them carries into the study, whose loops
  start from eval-v2's files. Afterwards, on the pre-tag verifier's finding, the seed's opening
  sentences were reworded to describe S's single agent too; no rule in it changed.

**Live prices (A14),** OpenRouter's endpoint list on 2026-12-08: Qwen3.8-Flash (Alibaba)
$0.113/$0.382 per million tokens against `engines.toml`'s $0.15/$0.47; DeepSeek on DeepInfra
$0.098/$0.294 against DeepSeek's $0.15/$0.60 in `engines.toml`; MiMo (Xiaomi) and GLM (Z.AI) as
`engines.toml`. Recorded spend is the higher of the table's and the provider's reported cost, so
it errs high. Anthropic's and OpenAI's prices are checked before each model's first paid call.

**Price checks before the first paid calls (2026-12-08, evening),** after the tag:
- OpenRouter's endpoint list: the four pinned endpoints' input and output prices are as above.
  Cache reads cost $0.00294 per million tokens for DeepSeek on DeepInfra and $0.014 for
  Qwen3.8-Flash on Alibaba, against `engines.toml`'s $0.003 and $0.016, so they too err high.
  MiMo's and GLM's equal `engines.toml`. Alibaba also lists a Qwen3.8-Flash cache write at
  $0.177, against `engines.toml`'s $0.20 (it errs high); the other three endpoints list none.
  The queue launcher (`tools/study_queue.py`) checks these four prices again before each
  OpenRouter model's spike and stops that queue on any change.
- Anthropic's page for Haiku 5.5: as `engines.toml` ($0.10 in, $0.50 out, $0.01 cache read,
  $0.125 cache write, for prompts up to 100,000 tokens).
- OpenAI's page for GPT-6 Luna: input $0.10, cached input $0.01 and output $0.50, as
  `engines.toml`. The page also lists cache writes at $0.125, which `engines.toml` does not
  carry. OpenAI reports `cache_write_tokens`; the frozen adapter counts them at the input price,
  and OpenAI reports no cost. GPT-6 Luna's recorded spend can therefore undercount, by at most a
  quarter of its uncached input cost: at its $32.08 estimate the true spend stays under about
  $40.10, inside the $45 cap. This is not fixed, because the price would have to go into
  `engines.toml`, which the freeze does not let change. OpenAI's dashboard is the reference for
  this model's cost, reconciled each day; the paper reports both figures.

## Freeze record

The sha256 of each frozen file, and the loader's hash of each eval-v2 prompt set
(`medivade.instructions.folder_hash`); `tests/test_freeze.py` holds them to the files.

- `data/tasks/train.jsonl`: `e6b9d5a106b6f0f69db588a3d210e5030e0584440ebe30b183cc3c553e0a9eab`
- `data/tasks/heldout.jsonl`: `f8869bd00e7f3ed7b809c4a6b21e0b408a9feaa6963ee9aed1342b55d3f1c967`
- `src/medivade/instructions/improver.md`: `385a5c09295b0de0a0d71ad315cec98162119811005644b970b3f8f7beab1360`
- `src/medivade/instructions/eval-v2/p`: `4292ae94fd98a4f55f2024d718bb1857d49ffb927160b4daa4cce307a96dd7b5`
- `src/medivade/instructions/eval-v2/s`: `75a024c5dd4c49184f2fe637c39fe427c4e484cd87d37174d8630e5605d0076d`
- `runs/results/test-v2/report.json`: `7ad26c33ba3d122ba923203e3b4aea400292be61c8eeff571c2ced5abf21715d`

## Deviations

**From the proposal, known at registration:**
1. The models run one per account at once, not one at a time (Kaan, 2026-12-08).
2. S self-improves under the same loop as P. The proposal left "a loop for S" open.
3. A model's malformed output and an over-ceiling request end the task as a failure instead
   of stopping the batch (spec C2).
4. Replay reads the system prompt from every adapter's wire format (spec C1). Haiku's report
   is unchanged.
5. DeepSeek-V4.1-Flash-1017 is served by DeepInfra in FP8, not by DeepSeek's own host, which
   fails the `data_collection: "deny"` rule (Kaan, 2026-12-08; `spec/model-study.md`,
   section 5). The other OpenRouter models are served by the labs that made them.

**During the runs:** each is added here, dated, with its reason, before any result is read.
1. 2026-12-08 23:54: the local queue was stopped with SIGINT during its off dev stage and
   restarted at once, so that it runs on the queue launcher's fixed version (`a8ddae0`). It had
   started at 23:34 on `5764c5d`. P had 10 of 22 dev tasks complete; the task in flight left no
   trace and was rerun with `--resume`; the other rows had not started. The restart came from an
   independent check of the launcher, not from any result.
2. 2026-12-09, 02:20 (Kaan): **a model whose loops kept no edit does not run its on condition.**
   - *Why:* the keep rule needs the champion's held-out count + 4, and the champion's count is
     measured once. From 47 of 50 upward no candidate can be kept. Haiku's loops measured 48 (P)
     and 47 (S). Then the on instructions are eval-v2's files, so the on condition would rerun
     the off prompts: its two confirmatory tests would be null by construction, and they would
     dilute family 1.
   - *The rule:* the loops still run as registered. When both `instructions-on/p` and
     `instructions-on/s` hash equal to eval-v2's `p` and `s` folders, the on stages are not run.
     The off stages still run. When the model ends, `runs/models/<E>/skipped.json` records the
     reason, so `study compare` lists the on condition as skipped. If either loop kept an edit,
     the on condition runs in full.
   - *Decided from:* the loops' held-out baselines only. No test run had been scored.
3. 2026-12-09, 00:33–02:15: **stops and resumes.** Each batch resumed with `--resume`; only
   tasks with no complete trace were rerun.
   - *00:33:26 to 01:43:48:* this Mac hibernated on an empty battery (it was not on AC power),
     so every queue paused for 70 minutes. On waking, the batches in flight stopped on
     connection errors after the client's retries (exit 5): GPT-6 Luna's off run0 P, P-plan and
     P-feedback, two of DeepSeek's off run0 rows, and one evaluation in each of Haiku's two
     loops. The frozen runner and loop resumed each after 60 s.
   - *Before 02:12:* GPT-6 Luna's off run0 NoTools stopped at `test-110` on HTTP 400 "Request
     blocked." (exit 4, a rejected request). On resume at 02:15 the same task completed normally
     (submitted, 2 calls), so it is not an adapter fault.
   - *02:12:52:* all four queues were stopped with SIGINT, then restarted at 02:14 on the
     launcher that applies deviation 2 (`31224b9`). In flight at the stop:
     - local: off dev P-plan (1 of 22 complete);
     - GPT-6 Luna: off run0 S (65) and P-solver (57);
     - DeepSeek: off run0 P (175), P-plan (175) and P-solver (23);
     - Haiku: the P loop in round 3, whose Improver call is made again on resume. Haiku's S loop
       had already ended (futility).
   - *Seen during the triage of the rejected request:* a few per-task outcome lines of GPT-6
     Luna's off run0 in the queue log. No report was made and no run was scored.
4. 2026-12-09, 08:47: **both running queues stopped with SIGINT so this Mac could be moved**
   (Kaan). In flight:
   - local: off run0 P, 29 of 200 complete;
   - MiMo: off run0 P (63), P-plan (72) and P-feedback (81).

   The other rows were recorded as not started. Haiku, GPT-6 Luna and DeepSeek had already
   ended. Restarted 2026-12-09 09:36 on the same launcher (`31224b9`); the tasks in flight are
   rerun with `--resume`.
5. 2026-12-09, 17:43: **both running queues stopped with SIGINT, again so this Mac could be
   moved** (Kaan). In flight:
   - local: off run0 P, 180 of 200 complete; the other rows not started;
   - MiMo: both loops. The P loop was in round 1 (baseline 38 of 50, no round finished). The S
     loop was in round 2, after round 1 kept an edit (40 of 50 against 36). On resume each
     round in progress is redone, with a new Improver call.

   Restarted 2026-12-09 20:55 on the same launcher (`31224b9`).
6. 2026-12-10, 08:42: **both running queues stopped with SIGINT, again so this Mac could be
   moved** (Kaan). In flight:
   - local: off run0 P-plan, 194 of 200 complete; P done, the later rows not started;
   - MiMo: off repeats, P run 1 (54), P run 2 (59) and S run 1 (77). Its on dev and on run0
     were done.

   Restarted 2026-12-10 09:46 on the same launcher (`31224b9`).
7. 2026-12-10, 14:50: **local's off run0 P-feedback stopped at `test-181` on HTTP 400** "invalid
   message content type: <nil>" (exit 4, a rejected request). P-feedback had 181 of 200
   complete; the later rows had not started.
   - *Cause:* `llm/adapters/chat.py` sends an assistant reply that has neither text nor a tool
     call as `"content": null`. A direct request to Ollama confirmed that `null` gives this 400
     and `""` is accepted. This is an adapter fault under the adapter policy.
   - *No complete trace is affected:* any request carrying such a turn was rejected, and no
     complete trace of any model holds a reply with neither text nor a tool call.
   - *Resumed:* the queue was restarted at 14:51 with `--resume` while the fix is decided.
8. 2026-12-10, 15:10: **the adapter fix `93d93d778c59fd66445e18a3c10ca47e53e0facb`** (Kaan).
   - *The change:* `llm/adapters/chat.py` now sends **Ollama** an assistant turn that has
     neither text nor a tool call as `""`. Every other provider is sent exactly what it was sent
     before, `null` included. Its test, `tests/llm/test_chat_empty_turn.py`, was seen failing
     first; the gate then passed (818).
   - *Only the local model is affected:* old and new `chat.py` give byte-identical requests for
     DeepSeek, MiMo, Qwen and GLM in every message shape, the empty turn included. Haiku and
     GPT-6 Luna use other adapters.
   - *The restart at the spike, as Kaan read the adapter policy:* the local model reruns its
     spike on the fixed adapter, and its complete traces are kept. No complete trace of any model
     holds a turn with neither text nor a tool call (126,150 replies scanned). So every complete
     local trace came from requests the fixed adapter sends byte for byte.
   - *Done:* the local queue was stopped at 15:11 (off run0 P-feedback, 189 of 200) and
     restarted. Its spike reran on the fixed adapter and passed all five checks at 15:12, then
     the queue resumed with `--resume`. The OpenRouter queue (MiMo) ran on, untouched.
9. 2026-12-10, 16:59: **MiMo's on repeats: P run 2 and S run 2 stopped on HTTP 400** from
   OpenRouter (exit 4).
   - *Cause:* the raw body is the provider's own network failure ("recvAddress(..) failed:
     Connection reset by peer", Xiaomi). The client classified it as a rejected request; it is not
     an adapter fault.
   - *The stop:* the queue was stopped with SIGINT at 17:01. On repeats stood at P run 1 186
     (interrupted), P run 2 189 and S run 2 72; S run 1 was done. The queue was restarted at 17:02
     with `--resume`.
   - *Before the restart:* the launcher now redacts the provider account id that OpenRouter quotes
     in its error bodies (`8900547`). That id had been committed in three queue logs. It is
     redacted from `HEAD` (`02bfadf`) and stays in git history.
10. 2026-12-10, 20:06: **both running queues stopped with SIGINT, again so this Mac could be
    moved** (Kaan). In flight:
    - local: off run0 P-solver, 32 of 200 complete; P, P-plan and P-feedback done; the later
      rows not started;
    - Qwen: off run0 P (81), P-plan (86) and P-feedback (93); the other rows not started.

    Restarted 2026-12-10 22:04 on the same launcher (`8900547`).
11. 2026-12-11, 09:15: **both running queues stopped with SIGINT, again so this Mac could be
    moved** (Kaan). In flight:
    - local: off run0 P-solver, 144 of 200 complete; P, P-plan and P-feedback done; the later
      rows not started;
    - Qwen: on run0 P-solver, 191 of 200; the other on run0 rows done. Qwen's loops had ended,
      with P keeping an edit in round 4 (43 against 39 + 4).

    Restarted 2026-12-11 09:56 on the same launcher (`8900547`).
12. 2026-12-11, 19:08: **both running queues stopped with SIGINT, again so this Mac could be
    moved** (Kaan). In flight:
    - local: off run0 S, 15 of 200 complete; P, P-plan, P-feedback and P-solver done; NoTools,
      R and R-gold not started;
    - GLM: off run0 P (118), P-plan (108) and P-feedback (136); the other rows not started.

    Restarted 2026-12-11 21:39 on the same launcher (`8900547`).
13. 2026-12-12, 12:10: **both running queues stopped with SIGINT, again so this Mac could be
    moved** (Kaan). In flight:
    - local: off run0 NoTools, 116 of 200 complete; P, P-plan, P-feedback, P-solver and S done;
      R and R-gold not started;
    - GLM: off repeats, P run 1 (142), P run 2 (149) and S run 2 (11); S run 1 done. GLM's on dev
      and on run0 were done; both its loops had kept an edit.

    Restarted 2026-12-12 14:09 on the same launcher (`8900547`).
14. 2026-12-12, 16:26: **both running queues stopped with SIGINT on a low battery** (34%). The
    Mac had reported battery power since the 14:09 restart, although Kaan had plugged it in.
    The queues were stopped before the battery could force the Mac to hibernate (deviation 3).
    In flight:
    - local: off run0 NoTools, 153 of 200 complete; R and R-gold not started;
    - GLM: on repeats, P run 1 (67), P run 2 (72) and S run 1 (91). Its off repeats and off blind
      were done.

    Restarted 2026-12-12 16:28 on AC power, on the same launcher (`8900547`).
15. 2026-12-12, 23:10 (Kaan): **GPT-6 Luna's cost is reported from our own data, not from
    OpenAI's dashboard.** A14 above made the dashboard the reference and said the paper reports
    both figures. The dashboard was not read; Kaan's decision was that the figures stay as our
    data gives them.
    - *What the paper reports instead:* the ledger's total, and the total with the cache writes
      priced at their list price. The cache writes are the tokens OpenAI reported in each
      response as `usage.input_tokens_details.cache_write_tokens`, which the frozen adapter
      priced as input ($0.10 per million instead of $0.125).
    - *How:* `tools/gpt_cost.py` reads the ledger and every trace into
      `runs/results/models/gpt-6-luna/cost.json`. Its result: ledger $2.6818 over 29,266
      calls; 4,720,715 cache-write tokens over the 29,226 traced calls; with them, $2.7998.
    - *A lower bound:* the ledger holds 40 calls that no trace holds: the Improver's 30 (its
      loop logs count them), and 10 more with no complete trace, likely calls of tasks or rounds
      a stop interrupted. Their cache writes are not in the correction.
16. 2026-12-13, 05:36: **the local queue stopped with SIGINT so the Mac's lid could be closed**
    (Kaan). Only the local queue was running. In flight:
    - local: off repeats, P run 1, 11 of 200 complete; S run 1 and both runs 2 not started.
      Both its loops had ended by futility with no edit kept (P 2026-12-12 23:57, S 2026-12-13
      04:59), so its on condition is not run (deviation 2).

    Restarted 2026-12-13 17:05 on AC power, on the same launcher (`8900547`). The Mac had been
    on battery from about 13:48 until then, so the restart waited for the charger.
17. 2026-12-14, 03:31: **the local queue stopped with SIGINT, again so the Mac's lid could be
    closed** (Kaan). Only the local queue was running. In flight:
    - local: off repeats, P run 1, 180 of 200 complete; S run 1 and both runs 2 not started.

    Restarted 2026-12-15 11:12 on AC power, on the same launcher (`8900547`).
18. 2026-12-15, 18:53: **the local queue stopped with SIGINT, again so the Mac's lid could be
    closed** (Kaan). Only the local queue was running. In flight:
    - local: off repeats, S run 1, 163 of 200 complete (P run 1 done); both runs 2 not started.

    Restarted 2026-12-15 19:40 on AC power, on the same launcher (`8900547`).
19. 2026-12-16, 08:32: **the local queue stopped with SIGINT, again so the Mac's lid could be
    closed** (Kaan). Only the local queue was running. In flight:
    - local: off repeats, S run 2, 23 of 200 complete (both runs 1 and P run 2 done); blind not
      started.

    Restarted 2026-12-16 09:18 on AC power, on the same launcher (`8900547`).
20. 2026-12-16, 19:55: **the local queue stopped with SIGINT, again so the Mac's lid could be
    closed** (Kaan). Only the local queue was running. In flight:
    - local: off blind, NoTools, 3 of 20 complete (P and S done); NoTools' rerun of the
      originals not started. The off repeats were done (2026-12-16 17:20).

    Restarted 2026-12-16 21:18 on AC power, on the same launcher (`8900547`).

**Notes (not deviations):**
- 2026-12-12, 20:45: **a provisional comparison, for drafting the paper** (Kaan: finish the
  paper without waiting for the local model). The local model's off report (`--prefix test` and
  `--prefix dev`) and `study compare --cut-off` were run while its P loop continued. They
  read traces only and start no run. The local model's on condition is listed as not run by
  the cut-off. The paper's numbers come from the reports and comparison rerun at the cut-off
  (2026-12-17 18:00), which replace these files.
- 2026-12-12, 21:15 (Kaan): **A15 now also covers the loop logs.** For the paper's loop table
  and its keys, `evaluation/latex.py` also reads each model's committed
  `runs/models/<engine>/improve-<p|s>/log.jsonl`. It takes the following as recorded: the
  start's held-out count, each kept candidate's held-out count, and the stop. It counts or sums
  the following from the records: the rounds, the edits kept, the best reverted candidate, and
  the Improver's cost. It computes no statistic: every test, interval and p-value still comes
  from `study compare`.
- 2026-12-17, 00:15: **the final comparison, and the paper's table of P against P-plan.**
  - Every queue ended before the cut-off; the local one last, on 2026-12-16 at 23:50, with its
    reports. `study compare` then ran without `--cut-off` (committed 2026-12-16 23:52,
    `e06a479`). Against the provisional comparison of 2026-12-12 only the local on cell's status
    changed, to skipped (deviation 2); no rate, test or Holm p moved. The paper's numbers come
    from this comparison, not from a rerun at the cut-off as the note of 2026-12-12 20:45 said.
  - For its table of P against P-plan (Kaan, 2026-12-15), `evaluation/latex.py` also reads
    each model's off `report.json` (Haiku's is eval-v2's, as `study compare` reads it). It
    takes P's and P-plan's rates and their test as each report records them, Holm-adjusted
    within the model over its seven comparisons of P. It computes nothing and adjusts nothing
    across models; these tests are outside the two confirmatory families. The pattern across
    models was noticed after the reports were read, and the paper says so.
- 2026-12-20 (Kaan): **the app's Start here page, after the study.** After the instructor's
  feedback, the app gets a guide for a first visit, `src/medivade/ui/screens/start.py`
  (`plan/feedback-clarity.md`, B1), and a key of the rows and columns on its Results page
  (`ui/views.py`, `ui/screens/results.py`, already allowed by A10). The new path is added to
  the allowed list of `tests/test_freeze.py`. No module of `src/` outside `ui/` imports the
  app, only its tests do; it is started by its file path (`medivade app` or `streamlit
  run`). The page reads the live budget
  and nothing else, and starts no run, so no evaluation, study or replay result can depend
  on it. Every result was final before it was written.
- 2026-12-20 (Kaan): **a model choice in the app's live runs, after the study.** New case and
  Sample cases let a person pick the model of a live run from the study's seven, Haiku 5.5
  first (`plan/feedback-clarity.md`, B3). This changes `src/medivade/ui/live.py`,
  `ui/screens/new_case.py` and `ui/screens/samples.py`, which are added to the allowed list
  of `tests/test_freeze.py`, and `budget.live.toml`, which now caps OpenAI and OpenRouter at
  $1.00 each and the local model at $0, $4.00 in all. Every model runs P's eval-v2
  instructions. The same pages let a person pick the task graph too: P's, or the fixed
  pipeline that the code already runs for P-plan (`MultiAgent()`); this changes only the
  same `ui/` files. For the local model only, the app's client repairs two slips in tool-call
  arguments before the agents read them (`Lenient` in `ui/live.py`); no run of the study
  went through it. Live runs take dev and pilot tasks and written cases only, as before, and no
  live run is part of any result; the study's runs, reports and comparison are unchanged.
- 2026-12-20 (Kaan): **the code on Windows, after the study.** For a reader's own computer
  (`plan/onboarding-platforms.md`): `.gitattributes` checks every text file out with LF line
  endings, so the hashes this file records hold on Windows too; the app starts Python in UTF-8
  mode (`cli.py::viewer_command`, already allowed); and `study/guard.py` (under `study/`,
  allowed) imports `fcntl` inside `account_lock`, so the module imports on Windows, where a
  study command now stops at that lock with a message. The lock and queue tests run only where
  `fcntl` exists. On macOS, where the study ran, the guard locks as before and UTF-8 was already
  the default; no run, report or comparison changes.
- 2026-12-20 (Kaan): **Start here checks what this computer has.** For a first visit on another
  computer (`plan/onboarding-platforms.md`, D-4), the page (`ui/screens/start.py`, with
  `ui/views.py`, both allowed) now also reads which providers' keys are set (never their
  values), whether Ollama answers at the local engine's address, and which runs have traces,
  and says how to add what is missing. It still starts no run and writes nothing, so no result
  can depend on it.
- 2026-12-20 (Kaan): **forgiving live runs, after the study.** Two of the app's commonest
  gave-ups get a second chance in live runs only (`src/medivade/agents/system.py`, allowed;
  `ui/live.py::live_arm`): an agent that used its eight turns without a valid report gets one
  last call in which only its report counts, and Intake's choices that the treatment does not
  have are dropped after its one correction, when no other problem remains. Both sit behind
  `forgiving`, which defaults to off; `medivade.cli.make_arm`, the evaluation's and the study's
  rows, never sets it, and a test checks this. No run, report or comparison changes.

## Post-hoc analyses

- 2026-12-20 (Kaan): **the keep margin at three, post hoc.** Decided after every result was seen,
  and not pre-registered: what the loops would have kept had the margin been +3 instead of +4,
  computed from the committed loop logs alone (`evaluation/latex.py::diverges`, written by
  `medivade paper`). A loop's walk stops at the first round a margin of three decides otherwise,
  since every later round would start from another champion. Three loops diverge (DeepSeek P,
  GPT-6 Luna S, MiMo P); no round after them, and no on condition they would imply, was run. A
  binomial approximation of the no-effect keep rate is given beside it. `MARGIN` stays 4; no
  confirmatory test, table value or result changes. The paper's Discussion labels it as post hoc.
- 2026-12-20 (Kaan): **the Pi proxy and the MCP server removed, after the study.**
  `src/medivade/pi/` (a local proxy for Pi, another agent harness) and
  `src/medivade/tools/mcp_server.py` (the annual-rate tool over the Model Context Protocol) were
  written for the row S-Pi, dropped before `prereg.md`. No row of the evaluation or of this
  study used them, and no other module imported them. They are removed with the `medivade proxy`
  command, their tests, `tools/pi/`, `spikes/pi_spike.py` and the `mcp` dependency; the tags
  `eval-v2` and `eval-models` keep them. Their three paths are added to the allowed list of
  `tests/test_freeze.py`. Every result was final before this was written.
