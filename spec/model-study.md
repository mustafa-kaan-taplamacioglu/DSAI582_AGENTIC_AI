# Model study: seven models, self-improvement off and on — spec

Intent: `intent/model-study.md` (approved 2026-12-08) · Status: approved 2026-12-08, with
conflicts C1–C7 resolved as option (a)

Every requirement names the intent's success criterion it serves (MS1–MS8) and its proof. The
facts about today's code below were read on 2026-12-08 at `e64d850`; file:line references are
to that commit.

## 1. Requirements

### Instruction files (IN)

| ID | Requirement | Serves | Proof |
|---|---|---|---|
| IN-1 | The nine system prompts live as files in `src/medivade/instructions/eval-v2/`: `orchestrator.md`, `intake.md`, `ask.md`, `clinical.md`, `planner.md`, `planner-single.md`, `planner-propose.md`, `explainer.md` (P's) and `react.md` (S's). Each equals its string constant at tag `eval-v2` byte for byte, trailing newline or not. | MS4 | A test reads each constant from `git show eval-v2:<file>` with `ast` and compares bytes; seen failing on a file with one added newline |
| IN-2 | Every LLM row reads its prompts from one instruction folder (`medivade run --instructions DIR`, default the eval-v2 folder). No agent reads a prompt constant. | MS4, MS5 | A folder whose every file carries a unique marker; one scripted case per row; each row's requests carry its files' markers and none of the default text |
| IN-3 | A folder holds exactly the files of its system (P: eight; S: one). A missing, extra or empty file is refused before any call. | MS5 | Loader tests, one per bad case |
| IN-4 | A trace's `Start` records `instructions`, the sha256 of the folder's sorted names and bytes. Traces without it read and re-serialize unchanged. | MS1 | A committed eval-v2 trace round-trips byte for byte; a new run records the hash |
| IN-5 | Replaying an eval-v2 trace with the default folder reproduces every recorded request. | MS4 | `tests/test_replay.py` passes unchanged |

### The Improver and its loop (IM)

| ID | Requirement | Serves | Proof |
|---|---|---|---|
| IM-1 | The Improver runs on the engine of the system it improves, through `LLMClient`, under that model's budget and ledger. | intent | A scripted-LLM test checks the engine and ledger of every Improver call |
| IM-2 | Its only write tool replaces one allowed file of its own folder. A name outside the allow-list, a path, `..`, or a second write in a round is refused. It has no other tool that touches the file system or runs code. | MS5 | One test per refused input; the tool list is asserted |
| IM-3 | An edit must keep the file's first line, be non-empty, and stay within 3× the eval-v2 file's size; otherwise it is refused and the round counts as no edit. | MS5 | Tests with each bad edit |
| IM-4 | Its view of a failed training task: the score fields (expected action, action, stop, violation names, missed preference names, cost against the oracle's, conflict and grounding flags), the failure stage, the trace's end note, and a condensed transcript. Never the task's truth record. The `improve` package joins the import contract's arm packages. | intent Q7 | Import contract; a digest test where a kept-back value the patient never stated does not appear |
| IM-5 | The digest fits in half the engine's request ceiling. Failures past that are dropped in task-ID order, and the count is logged. | MS5 | A test with a small ceiling |
| IM-6 | Keep rule: a candidate is kept only if its held-out successes exceed the champion's by at least the pre-registered margin. Otherwise every file is restored byte for byte. | MS5 | A candidate one task short of the margin is reverted (the known-bad input); one at the margin is kept |
| IM-7 | After the pre-registered rounds, the Improver rewrites its own instruction file from the log of kept and reverted edits; only that file may be written in that step. | intent | Test |
| IM-8 | Every round appends a log record: round, file, unified diff, champion and candidate held-out successes, the outcome (kept, reverted, refused, or no edit) with its reason, Improver tokens and cost. The loop ends with the final folder at `runs/models/<engine>/instructions-on/<p\|s>/` and a terminal record naming its stop. | MS5 | A scripted loop's log and final folder are read back |
| IM-9 | The loop stops on: the round ceiling; the budget; futility (three consecutive rounds with no kept or valid edit); or an error that stops a batch (RN-1). An edit identical to one already reverted is refused. The loop resumes from its log after a stop. | MS1 | Tests for each stop; a loop stopped after round 2 resumes at round 3 |

### Tasks (TK)

| ID | Requirement | Serves | Proof |
|---|---|---|---|
| TK-1 | Two new splits, `train` and `heldout`, from the existing generator under their own task IDs. Each has 50 tasks, seen phrasings only, and its difficulty from `TEST_ROUNDS` (train rounds 0–4, held-out rounds 5–9), with every hard kind present. | intent | A shape test like `test_the_splits_have_the_planned_shape` |
| TK-2 | The four committed task files regenerate byte for byte; `tasks generate` also writes `train.jsonl` and `heldout.jsonl`, regenerated byte for byte. | MS4 | `test_the_cli_regenerates_the_committed_files`, extended to six files |
| TK-3 | No train or held-out request equals a dev, pilot, test or health-blind request, and none contains an unseen phrase of any section of `phrases.toml`. | intent | A new test, seen failing on a planted unseen phrase |
| TK-4 | `run`, `score` and `report` accept the new splits; the test and health-blind gate is unchanged. | — | CLI tests |

### Running (RN)

| ID | Requirement | Serves | Proof |
|---|---|---|---|
| RN-1 | A model's malformed output (`ModelOutputError`) and an over-ceiling request (`RequestTooLarge`) end that task as a failure with stop `model_error` or `too_large`, the message in the end note; the batch goes on. A rejected request, retries exhausted, and the budget still stop the batch. | MS1 | A scripted LLM raising each error; the batch continues or stops as stated |
| RN-2 | `medivade run --resume` skips tasks whose trace has an end record; without the flag, behaviour is unchanged. | MS1 | Test |
| RN-3 | `medivade study run --engine E --condition off\|on` runs one model's protocol in eval-v2's order: dev, run 0 of every LLM row, runs 1–2 of P and S, the health-blind check. At most three LLM rows at once, at most one of them S; each row is a `medivade run --resume` process under the model's budget file. Each stop is recorded with the count reached. | MS1 | A test on the free rows and a scripted row; `--dry-run` prints the commands |
| RN-4 | One budget file per model, `budget.models-<engine>.toml`, with ledger `runs/spend/models-<engine>.jsonl`, funding only that model's provider at its approved cap (Ollama: `"0"`). | MS6 | A file test; a call to another provider is refused (existing behaviour) |
| RN-5 | Study runs on test or health-blind refuse to start without `prereg-models.md` and the tag `eval-models`, in addition to eval-v2's gate. | prereg | CLI test |
| RN-6 | In the on condition, P, the three ablations and S run with the improved folders. NoTools, R and R-gold are copies of the off condition's trace folders (for Haiku, eval-v2's). | intent | A layout test |
| RN-7 | `.gitignore` ignores `runs/**/traces/`. | intent | `git check-ignore` on a nested path, in a test |
| RN-8 | Before a model's dev run, a spike: S on one dev task. It checks the adapter, the tool calls, the routing (`served_by`), acceptance of `data_collection: "deny"`, and zero thinking tokens where thinking is off. | intent | `runs/models/<engine>/spike.json` |

### Analysis (AN)

| ID | Requirement | Serves | Proof |
|---|---|---|---|
| AN-1 | Replay attributes an LLM step to its agent from the system prompt in all three wire formats: Anthropic `system`, Responses `instructions`, and the chat first message. Haiku's report regenerates byte for byte. | MS2 | A test per format; `medivade report` on the local eval-v2 traces gives `runs/results/test-v2/report.json` unchanged |
| AN-2 | The taxonomy puts `model_error` and `too_large` in the stage "gave up or hit a limit". | MS2 | Test |
| AN-3 | Each model and condition gets its report from the unchanged report code: `medivade report --runs runs/models/<engine>/<cond> --prefix test --out runs/results/models/<engine>/<cond>`. | MS2 | The study command's last step; files exist |
| AN-4 | `medivade study compare` reads the 13 reports and the per-task successes of P and S in both conditions, re-scored from the traces as `report` does. It computes the pre-registered tests and writes `runs/results/models/summary.{json,md}`. It refuses a missing or altered report, and every number in it comes from a report or a score. | MS3 | Tests with a missing and an altered report |

### Write-up (WR)

| ID | Requirement | Serves | Proof |
|---|---|---|---|
| WR-1 | `medivade paper` also writes `paper/generated/numbers-models.tex` (keys `models.<engine>.<off\|on>.<metric>`) and the study's tables from `summary.json`. The prose types no result number. | MS7 | `tests/evaluation/test_latex.py`, extended |
| WR-2 | The paper describes the study in its method, setup, results, threats and reproducibility sections, including every deviation from the proposal. | MS7, MS8 | Kaan reads; the read-only checker |
| WR-3 | The README lists the study's commands. | — | Kaan reads |

**Engineering, unchanged from spec v2:** strict mypy, ruff check and format, the English-only,
no-YAML and secret scans, and the existing suite, all green.

## 2. Design

### 2.1 Instruction files

- **Loader:** `medivade.instructions.load(folder, system) -> Instructions`. It returns a frozen
  model with one field per prompt and the folder's hash, and refuses the IN-3 cases. The default
  folder is `Path(__file__).parent / "eval-v2"`; the repo already locates files through
  `Path(__file__)` (`cli.py:200,205`).
- **Plumbing:**
  - `MultiAgent` and `CaseRun` take `instructions`; each prompt site (`system.py:330, 333, 338,
    391, 394, 584, 595`; `orchestrator.py:79`) reads from it.
  - `ReactAgent` gains an `__init__(instructions)`.
  - `make_arm(row, task, instructions)`; `ui/live.py:118` keeps the default.
- **Stay in code, out of the Improver's reach:** both nudges, the report-tool descriptions, the
  tool schemas, the catalog-correction text, and NoTools' prompt. NoTools has no loop.
- **Constants:** the module names stay as aliases of the default folder, so the nine test files
  that import them keep working. IN-2's marker test proves no agent path reads them.

### 2.2 The Improver and its loop

**State, all on disk:** the champion folder, the log, the current round. Every value below is a
proposal; `prereg-models.md` makes it binding.

1. **Start:** copy the eval-v2 files of the system to the champion folder. Run the champion on
   `train` and on `heldout` (run index 0, `--resume`).
2. **Round r, from 1 to 8:**
   1. Build the digest of the champion's train failures (IM-4, IM-5), with the log of earlier
      rounds' edits and outcomes as feedback.
   2. The Improver edits one file (IM-2, IM-3), at most 12 LLM calls per round. No valid edit
      ends the round as "no edit".
   3. Run the candidate on `heldout`. Keep it if held-out successes ≥ champion + 4 (IM-6); else
      restore.
   4. After a keep, rerun the new champion on `train` for fresh failures.
   5. Append the log record (IM-8).
3. **Recursion:** after rounds 3 and 6, the Improver rewrites `improver.md` (IM-7).
4. **Stop** (IM-9): the round ceiling, the budget, futility, or a batch-stopping error. Then
   write the final folder and the terminal record.

**The margin, from the noise:**
- Two runs of the same P differed on 13–19 of 200 test tasks, about 8% of tasks.
- On 50 held-out tasks, about 4 tasks change between two runs of unchanged prompts.
- A margin of +4 keeps an edit with no effect in about 4% of rounds, by the binomial over the
  discordant tasks.
- The cost is power: only an edit worth about 8 points on held-out can be kept. The paper says so.

**The seed `improver.md`** is written once, the same for every model, and frozen at
`eval-models`. It states: the goal (fewer train failures without overfitting), one file per
round, keep the first line, and no task IDs or case-specific values in an edit.

**Package boundary:**
- `src/medivade/improve/` holds the agent, its two tools and the loop. It may not import
  `medivade.groundtruth`.
- `src/medivade/study/` holds the digest builder, the run command and `compare`. It may import
  the evaluation and ground-truth code and passes the Improver only text.

### 2.3 Tasks

- **The new branch:** `cells()` gains one for `train` and `heldout`. The difficulty is
  `TEST_ROUNDS[i // 10 + offset]` (offset 0 for train, 5 for held-out). Hard kinds and the
  conflict counter work as in the test branch. Phrasing is always "seen".
- **Mix:** each set is 10 easy, 20 medium and 20 hard tasks (rounds "HMEHM" and "HEMHM").
- **Seeds:** task IDs `train-000…049` and `heldout-000…049` seed their own RNGs
  (`generate.py:472, 517, 539`). The existing files cannot change: no RNG or counter is shared
  across splits.
- **Types:** `Split` becomes `Literal["dev", "test", "pilot", "train", "heldout"]`.

### 2.4 Runs, folders and budgets

```
runs/models/<engine>/
  spike.json
  off/   dev-<slug>-r0/  test-<slug>-r<k>/  hb-<slug>-r0/
  improve-p/  improve-s/        # loop runs on train and heldout, log.jsonl
  instructions-on/p/  instructions-on/s/  instructions-on/improver-*.md
  on/    same layout as off
runs/results/models/<engine>/<off|on>/report.{json,md}
runs/results/models/summary.{json,md}
```

- **Haiku's off condition** is eval-v2, read from `runs/test-*` and
  `runs/results/test-v2/`, and not moved.
- **Commits:** the instruction folders, logs, scores and reports are committed; traces are
  not (RN-7) and go up as release assets with Kaan's yes.
- **Concurrency:**
  - One `study run` per account at once (Kaan, 2026-12-08). Inside it, at most three row
    processes, at most one of them S.
  - The local model's `study run` starts first.
  - The budget guard is not atomic across processes (`budget.py:65-79`). As in eval-v2, three
    rows can overshoot a cap by at most two worst-case calls. The caps carry a 1.4× margin.

### 2.5 Error stops

`run_task` (`runner.py:82-88`) gains two `except` branches (RN-1); `Stop` gains `model_error`
and `too_large`.
- **Haiku cannot be affected.** None of the 2,480 local eval-v2 traces ends in anything but
  `submitted` (2,384), `gave_up` (77) or `call_cap` (19); either error would have stopped a
  batch.
- **Reading each `model_error`:** during each model's spike and dev run, every `model_error`
  note is read. One that shows our parse is wrong goes under the adapter policy; one that shows
  the model's output is wrong stays a failure.

### 2.6 Comparison and statistics

The analysis for each model and condition is eval-v2's (`prereg.md`, "Hypotheses and tests").
Across conditions, `compare` adds:
- exact McNemar for P-on against P-off and for S-on against S-off, on run 0;
- the edits kept per model and file, and the Improver's rewrites;
- cost, latency and tokens per model and condition.

The test families and their adjustment are fixed in `prereg-models.md`.

### 2.7 The paper

- **New results:** a subsection, "Seven models, self-improvement off and on", with a table of
  success by model and condition and the P − S and on − off differences.
- **Method:** a paragraph on the Improver.
- **Setup:** the models, the loop's parameters and the caps.
- **Threats:** the margin's power, the local model's context, the deviations.
- **Reproducibility:** the model IDs, run dates and costs.
- **Paper length:** it stays IEEE; no page limit has been given.

### 2.8 Decisions that are expensive to reverse

- **The instruction file names and the hash in `Start`.** The study's traces and its result
  folders name them.
- **The `train` and `heldout` definitions.** Changing a seed or a size after a loop has run
  invalidates that loop.
- **The keep margin, the set sizes and the rounds.** They are fixed in `prereg-models.md`
  before the tag, and cannot be tuned after a loop has run.
- **The run folder layout.** Reports, `compare` and the paper's keys read it.

## 3. Skills applied as constraints

- **loop-engineering:**
  - The loop's stopping conditions are all defined before round 1 and enforced in the
    harness, not by the model: the round ceiling, the budget, futility, and a batch-stopping
    error (IM-9).
  - Its end state is explicit: the final folder and a terminal record (IM-8).
  - Feedback flows into the next round through the log, and a retried edit must differ from
    one already reverted (IM-9).
- **eval-engineering:**
  - The keep rule is a mechanical check written before any run (IM-6, prereg). Its test
    includes a known-bad candidate that must be reverted.
  - The test set never enters the loop: the loop sees `train` and `heldout` only, and the on
    condition is measured on the 200 test tasks.
  - Every new check is seen failing first (IN-1, TK-3).
- **guardrail-engineering:**
  - The Improver's limits are code, not instructions: an allow-list write tool, no shell, no
    other file tool (IM-2), and the import contract (IM-4).
  - Spend is capped by the budget guard outside the model (RN-4).
  - Every outward step stays behind Kaan's yes: account top-ups, the release assets, each
    model's start.

## 4. Conflicts flagged

Kaan's decision, 2026-12-08: option (a) for all seven. The intent's allowed paths therefore also
include `replay.py`, `runner.py`, `trace.py`, `evaluation/taxonomy.py`, and the `--resume` flag
of `medivade run`.

| # | What conflicts | Options | Claude recommends |
|---|---|---|---|
| C1 | The intent allows changes to the adapters, the transport, three prompt-reading files, `groundtruth/`, `cli.py` and `.gitignore`. **AN-1 changes `replay.py`** (analysis code). Without it, the loop statistics (rounds, revisions, graphs) are empty for every model but Haiku, because replay reads only the Anthropic `system` key (`replay.py:101-113`). | (a) change it, proving Haiku's report unchanged; (b) report loop statistics for Haiku only | (a) |
| C2 | The intent says a model's own malformed output "scores as a failure". Today it raises `ModelOutputError`, which `run_task` does not catch, so the batch stops and a resumed run hits the same task again. **RN-1 changes `runner.py`, `trace.py` and `taxonomy.py`**, outside the allowed list. | (a) RN-1 as written; (b) leave it, and a model that emits one malformed call can never finish | (a) |
| C3 | Replay finds an agent by the regex "You are the (\w+)" on the first line of its prompt. An Improver edit to that line would misattribute steps. | (a) IM-3: the first line is kept; (b) attribute by file hash instead, a larger change to replay | (a) |
| C4 | The proposal says "the agents' prompts move verbatim into Markdown files". This spec moves the nine system prompts only; the nudges, tool descriptions and NoTools' prompt stay in code. | (a) as written; (b) move them too, giving the Improver more to edit and the byte-identity proof more surface | (a) |
| C5 | Intent open question 6: P−feedback's and P−solver's own Planner prompts are never run by P, so the Improver never edits them. | (a) the on condition runs them with P's improved shared files and their eval-v2 Planners, disclosed; (b) leave the ablations out of the on condition | (a) |
| C6 | The local model's ceiling is 12,384 input tokens, and P's requests may pass it. With RN-1, such a task fails as `too_large` instead of stopping the batch. Intent open question 10 asked for this after the local spike. | (a) decide now: count it as a failure and report the share; (b) wait for the spike | (a), since the spike will only measure how often |
| C7 | `--resume` is a new flag on an existing command, close to but not quite "the new commands" the intent allows in `cli.py`. | (a) allow it, default off; (b) do the skipping inside `study run` instead | (a) |

## 5. Changes after approval

### 2026-12-08 — Which host serves DeepSeek (Kaan's decision)

**What happened.**
- The engine spike sent its two-turn exchange to `deepseek/deepseek-v4.1-flash-1017`, pinned to
  DeepSeek's own host.
- OpenRouter answered HTTP 404, "Filter by Data Policy removed deepseek".
- Its routing report: of the model's 55 endpoints, 51 passed the data-policy filter. Our pin,
  with fallbacks off, then removed all of them.

**The rule.** `data_collection: "deny"` is a project rule: prompts never go to a host that may
train on them (amendment A1 of `intent/personalized-health-financing.md`, approved 2026-10-17).
- Our adapter sends it with every OpenRouter request (`llm/adapters/chat.py`).
- OpenRouter enforces it: it routes only to hosts whose data policy meets it.
- DeepSeek's own host does not.

**The decision.** DeepSeek-V4.1-Flash-1017 runs on DeepInfra's FP8 endpoint
(`openrouter_provider_order = ["deepinfra/fp8"]`). DeepInfra is the fallback `engines.toml` has
named since 2026-10-17. Requests still go through OpenRouter, with the same key and billing; no
DeepInfra account is needed.

The respike: served by DeepInfra; a `finance_apr` call, then the right rate; no thinking
tokens; $0.000135.

**OpenRouter and DeepInfra are different kinds of service.**
- **OpenRouter is a router.** It offers one OpenAI-compatible API, one key and one bill, in front
  of many hosts that serve the same open-weight model. Each request can carry routing controls: a
  pinned host, no fallbacks, a data policy, and parameters the host must support.
- **DeepInfra is one of those hosts.** It runs the model's weights on its own hardware, here
  quantized to FP8.

Choosing a host is therefore a decision separate from choosing a model.

**Why it matters for an agentic system.**
- **A model ID does not fix the behaviour.**
  - The hosts of one ID differ in precision (the tags show FP4 and FP8, some state none), in
    context limit, in how they implement tool calls, and in which parameters they accept.
  - An agent's tool calls, its malformed outputs and its latency can change with the host.
  - Pinning one host with fallbacks off keeps every task of a model on one serving stack, and
    each LLM step's trace records the host that served it (`served_by`).
- **An agent sends its whole working context with every call:** the synthetic case, the health
  note (to Clinical), the prompts. The data rule is a guardrail on that context, and it binds per
  host, not per model.
- **Tool use must be supported by the host.** `require_parameters` makes OpenRouter skip a host
  that would drop the tools, and the spike checked tool calls on this host.

**Advantages.**
- The data rule holds for every model in the study.
- DeepSeek stays in, so the study keeps the seven models the proposal names.
- DeepInfra's price ($0.098/$0.294 per million tokens) is below DeepSeek's own ($0.15/$0.60),
  on which the cap rests.
- No new account or key.

**Disadvantages.**
- **The results are for DeepInfra's FP8 serving of the weights,** not for DeepSeek's own API,
  which may serve them at another precision. Quantization can change outputs.
- **An asymmetry:** MiMo, Qwen3.8 and GLM are served by the labs that made them; DeepSeek by a
  third party.
- **One host and no fallback:** an outage stops the model's runs until they resume.

**Where it is reported.**
- `prereg-models.md`: the model table and the deviations.
- The paper (WR-2): the setup's list of models and their hosts, as a design choice with the
  reasons above, and the threats to validity (FP8 serving, the asymmetry).
