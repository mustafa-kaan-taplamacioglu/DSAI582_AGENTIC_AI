# Model study: seven models, self-improvement off and on (proposal II-G)

Status: approved 2026-12-08, with open questions 1–5 answered as Claude recommended. Replaces
the draft of 2026-10-24 (in git), which covered the off condition only.

Parent: `intent/personalized-health-financing.md`. Source of the promise: `paper/proposal.tex`,
Section II-G, "Further Developments: Six New Models, and Recursive Self-Improvement On and Off".

**Kaan's decisions of 2026-12-08:**
- **Scope:** the full study as the proposal writes it: seven models, each with self-improvement
  off and on, on the whole eval-v2 protocol. Claude's estimate when asked: it may not finish by
  2026-12-20, mainly because of the local model.
- **Schedule:** one model per provider account at a time (Anthropic, OpenAI, OpenRouter), side by
  side. The local model starts first and runs throughout. This changes the proposal's "one at a
  time", and the paper says so.
- **S self-improves too,** under the same loop and rules as P, as eval-v2 tuned P and S equally.

**Kept from 2026-10-26:** the Improver is built into Medivade and runs on the same model as the
system it improves; the loop is recursive (the Improver also rewrites its own instructions).

## Problem

- **The proposal promises a study that does not exist.** II-G plans seven models with
  self-improvement off and on, and says "No new run is approved or has run." Nothing of it is
  built: no Improver, no training or held-out tasks, no pre-registration.
- **One model behind every number.** Every LLM result comes from Claude Haiku 5.5. The paper names
  this as a threat to validity ("the ranking of P and S may differ with another model").
- **The other engines were never called.** `engines.toml` configures six more; every spend-ledger
  row is `haiku-5-5`, and Ollama is not installed.
- **The prompts are code.** They are string constants in `agents/system.py`,
  `agents/orchestrator.py` and `baselines/react.py`, so nothing can edit them without editing
  the frozen system.
- **The deadline.** The instructor's announcement: "The final project is due on December 20,
  2026. Please submit a link to your GitHub repository, Max 5 minutes video presentation link,
  and an article formatted in IEEE style."
- **Rubric lines:** experimental evaluation (the comparison against baselines on seven models);
  agent system (a feedback loop one level up: the system improves its own instructions); the
  paper's results and discussion.

## Proposed outcome

**The models.** `haiku-5-5` (Anthropic); `gpt-6-luna` (OpenAI); through OpenRouter, each pinned to
one provider: `deepseek-v4-1-flash-1017`, `mimo-v2-6-flash`, `qwen3-8-flash`, `glm-5-3-flash`;
`qwen3-5-4b-local` (Ollama on this Mac). Identifiers as in `engines.toml`.

**Off condition.** The eval-v2 protocol of `prereg.md`, with nothing changed but the engine:
- the 22 dev tasks on the six LLM rows, untuned;
- run 0 of P, S, P−plan, P−feedback, P−solver and NoTools on the 200 test tasks;
- runs 1 and 2 of P and S;
- the health-blind check (P, S and NoTools on the 20 flipped cases; NoTools' second run of the
  originals);
- R and R-gold call no model and are rerun into each model's folder at no cost.

Haiku's off condition is eval-v2 itself and is not rerun.

**On condition.** For each model, first the self-improvement loop, then the protocol again with
the improved instruction files frozen.
- **The prompts move, unchanged, into Markdown files:** one file per prompt of P (Orchestrator,
  Intake, Ask, Clinical, Planner, the two ablation Planners, Explainer) and one for S. A test
  proves each file equals today's string byte for byte, so the off condition is eval-v2.
- **The loop, per model and per system (P, S),** modelled on Karpathy's autoresearch (the
  proposal's reference [16]):
  1. P (or S) runs the training tasks; the Improver, on the same model, reads the scored
     failures.
  2. It edits one instruction file (for P, the Orchestrator's file sets coordination).
  3. P (or S) runs the held-out tasks. The edit is kept only if the held-out score beats the
     current one by the pre-registered margin; otherwise it is reverted.
  4. Every few rounds the Improver rewrites its own instruction file from the edits kept. This is
     the recursive level.
- **Out of the Improver's reach:** all code, including the guards, the data partitions, the scorer
  and its own loop. Its only write tool writes inside that model's instruction folder.
- **The on protocol:** P, P−plan, P−feedback, P−solver and S with their improved files, on the
  same tasks and runs as off. NoTools, R and R-gold have no loop and are not rerun; their off
  results serve both conditions.

**Training and held-out tasks.** New tasks from the existing generator under new seeds. No dev,
pilot or test task, and no test-only phrasing, appears in them. The dev, pilot, test and
health-blind files stay byte-identical. Sizes, rounds, the keep margin and the recursion
interval are fixed in `prereg-models.md`.

**Comparison.** For each model and condition: success with Wilson intervals; P − S with exact
McNemar; the ablation gaps under Holm; the spread over three runs; cost, latency and tokens;
failure stages. Across conditions: P-on against P-off and S-on against S-off (paired, McNemar);
the edits kept per model; the Improver's own rewrites.

**Success criteria.** Results are reported whatever they are.
- **MS1.** Every run folder is complete (200 traces per test run, 20 per health-blind run, 22 per
  dev run), or its stop is recorded with the count reached. A stop is the cap, a provider stop,
  an adapter failure under the policy below, the cut-off date, or a model that cannot run.
- **MS2.** Each model and condition has `runs/results/models/<engine>/<off|on>/report.{json,md}`,
  written by the existing `medivade report` code.
- **MS3.** A comparison command builds the study's tables from those report files. A test shows
  it fails on a missing or altered report; every number in its tables is a number in a report.
- **MS4.** The system did not change except where this intent allows: `git diff eval-v2
  eval-models` touches only the allowed paths, and the byte-identity test of the prompt files
  passes.
- **MS5.** Every loop leaves a log: each edit as a diff, the held-out score before and after,
  kept or reverted, and each rewrite of the Improver's own file. A test shows the Improver's
  write tool refuses a path outside its folder.
- **MS6.** No model spends past its cap; each ledger total is reported next to its estimate.
- **MS7.** The paper reports the study in a new results subsection, every number a `\res` key;
  `tests/evaluation/test_latex.py` passes.
- **MS8.** A fresh, read-only checker compares the results and the paper with
  `plan/model-study.md` and reports every mismatch.

## Affected users and systems

- **Kaan:** approvals; account top-ups (OpenAI, OpenRouter); the Ollama install; the video.
- **The grader:** the paper, the repository, the video.
- **External services:** the Anthropic API; the OpenAI API; OpenRouter, forwarding to DeepSeek,
  Xiaomi, Alibaba and Z.AI with each model pinned; Ollama on this Mac (`qwen3.5:4b`, 3.3 GB);
  GitHub release assets for the traces, uploaded only with Kaan's yes.
- **Repo, added:** the instruction files; the Improver and its loop; the training and held-out
  task files; `prereg-models.md`; one budget file and ledger per model; a tracked run script that
  runs only tasks without a trace, so it restarts safely; the comparison command; run folders
  under `runs/models/<engine>/`; results under `runs/results/models/`; tests for each; this
  intent, its spec and its plan.
- **Repo, changed:**
  - `agents/system.py`, `agents/orchestrator.py`, `baselines/react.py`: prompts read from the
    instruction files instead of string constants. No other line of agent logic changes.
  - `groundtruth/`: two new splits. The four existing task files stay byte-identical.
  - `cli.py`: the new commands.
  - `.gitignore`: `runs/*/traces/` becomes `runs/**/traces/`, since nested trace folders would
    otherwise enter git.
  - Adapter or transport files, only under the adapter policy.
  - The paper and the README, with the results.
- **Not touched:** the tools, the solver, the simulated patient, the oracle, the checker, the
  scoring, the statistics and report code, the app, `llm/adapters/anthropic.py`.

## Constraints

- **Deadline: 2026-12-20.** Cut-off for runs that go into the paper: 2026-12-17, 18:00. A run
  still going then is stopped and reported with the count reached.
- **Schedule (estimates at Haiku's speed; other models may be slower):**
  - off protocol about 6 h per model (Haiku's took 5 h 40 m with two stops); P's and S's loops
    side by side about 5 h; on protocol about 6 h;
  - Anthropic queue (Haiku, on only) about 11 h; OpenAI queue (GPT-6 Luna) about 17 h;
    OpenRouter queue (four models) about 68 h, the longest;
  - the local model: 3–5 days per protocol by the 2026-10-24 estimate, never measured. It will
    likely not finish both conditions by the cut-off; it runs off first.
- **Concurrency:** one model per account at a time; inside a model at most three LLM rows at
  once, at most one of them S (as eval-v2; six at once hit Anthropic's token limit). Solver
  results do not depend on load (`solver/model.py:296-298`: deterministic time, one worker,
  fixed seed); measured latency may, and the paper says so for the local model.
- **The system stays eval-v2.** No tuning per model in the off condition; no sampling parameters
  sent unless `engines.toml` sets them; thinking at the lowest setting each model allows (off,
  except GLM-5.3-Flash at "low", whose reasoning tokens are counted).
- **Adapter bugs (Kaan, 2026-10-24).** A model stopping because our request is wrong is fixed
  only in `llm/adapters/chat.py`, `llm/adapters/responses.py` or `llm/transport.py`, after a
  failing test that reproduces it; each fix is a dated deviation in `prereg-models.md`, and that
  model restarts at its spike. A model's own behaviour (a malformed tool call, a wrong answer)
  is never fixed; it scores as a failure.
- **Money (estimates; the caps are ceilings, not spend).** Off costs are the 2026-10-24
  estimates. The loops assume 8 rounds of 50 training and 50 held-out tasks for P and S, at
  Haiku's $0.97 (P) and $1.15 (S) per 200 tasks, plus about $0.50 for the Improver's own calls,
  times each engine's price ratio to Haiku (from the off estimates). Proposed caps
  are 1.4 × the estimate, rounded up; GLM gets $3 more for reasoning tokens.

  | Engine | Off | Loops | On | Estimate | Proposed cap | Account |
  |---|---|---|---|---|---|---|
  | `haiku-5-5` | done | $9.00 | $11.54 | $20.54 | $29 | Anthropic |
  | `gpt-6-luna` | $11.54 | $9.00 | $11.54 | $32.08 | $45 | OpenAI |
  | `deepseek-v4-1-flash-1017` | $16.40 | $12.79 | $16.40 | $45.59 | $64 | OpenRouter |
  | `mimo-v2-6-flash` | $13.60 | $10.61 | $13.60 | $37.81 | $53 | OpenRouter |
  | `qwen3-8-flash` | $15.61 | $12.17 | $15.61 | $43.39 | $61 | OpenRouter |
  | `glm-5-3-flash` | $15.79 | $12.31 | $15.79 | $43.89 | $65 | OpenRouter |
  | `qwen3-5-4b-local` | $0 | $0 | $0 | $0 | $0 | none |
  | **Total** | | | | **$223.30** | **$317** | |

  OpenRouter adds 5.5% on card top-ups (about $9 on its expected $171). Spent to date on the
  whole project: $25.61.
- **Data leaving the machine:** synthetic data only. Every OpenRouter request pins its provider,
  allows no fallbacks and sets `data_collection: "deny"`; a provider that refuses stops that
  model.
- **Repo rules that apply:** English only (`tests/test_english_only.py`); no YAML
  (`tests/test_no_yaml.py`); every number in the paper a `\res` key; the agents never import
  `medivade.groundtruth` (`tests/test_import_contracts.py`); the task files are regenerated on
  macOS on Apple silicon, as they were made.
- **Out of scope:** S-Pi; a model selector in the app; new rows; a mixed-model team; a loop for
  NoTools; re-planning the task graph after feedback.

## Open questions

| # | Question | Claude recommends | Who answers | By |
|---|---|---|---|---|
| 1 | The caps above, $317 in all | Approve all caps now, before the freeze, so the queues run unattended | Kaan | **Answered 2026-12-08: yes** |
| 2 | Does the data-egress approval of 2026-10-17 still hold for all five remote providers? | Yes; nothing in the data changed | Kaan | **Answered 2026-12-08: yes** |
| 3 | Install Ollama through Homebrew at a pinned version, and pull `qwen3.5:4b` (3.3 GB) | Yes | Kaan | **Answered 2026-12-08: yes** |
| 4 | The `.gitignore` line | Yes | Kaan | **Answered 2026-12-08: yes** |
| 5 | At most three rows at once inside a model, at most one of them S | Yes, as eval-v2 | Kaan | **Answered 2026-12-08: yes** |
| 6 | P−feedback and P−solver use their own Planner prompts, which P never runs, so P's Improver never edits them. In the on condition they would run with P's improved shared files and their eval-v2 Planners | Run them that way and say so in the paper | Kaan | approving the spec |
| 7 | What the Improver sees of a failure: the trace and the scorer's reason, or also the task's hidden truth | The trace and the scorer's reason only | Kaan | approving the spec |
| 8 | Sizes of the training and held-out sets, the rounds, the keep margin, the recursion interval and the analysis | Set from the noise (two runs of P differ on 13–19 of 200 tasks) | Kaan, on Claude's draft | `prereg-models.md` |
| 9 | A model that solves nothing on dev (it cannot call tools, for example): does its test still run? | Record it and skip its test runs | Kaan | `prereg-models.md` |
| 10 | The local model: what happens to a request over its ceiling (16,384 context − 4,000 = 12,384 input tokens), and whether it keeps running after the cut-off for the viva | Decide after its spike measures its speed | Kaan | after the local spike |
| 11 | Pushing the traces as a release asset | Yes, once per model, as eval-v2 | Kaan | per model |
