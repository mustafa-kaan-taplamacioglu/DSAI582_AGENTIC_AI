# Medivade — personalised healthcare financing: a multi-agent payment planner — spec

Intent: intent/personalized-health-financing.md (approved 2026-10-17, with amendment A1) · Status: approved 2026-10-17 · amended 2026-10-18 (SA-1 to SA-7 with `plan/personalized-health-financing.md`; SA-8 after the W1 Pi dry run)

**Schedule.** Week labels (W1–W10) come from the week plan approved with the planning session on
2026-10-17. The plan file will restate that plan.

**Milestones used in this spec:**
- **W1:** spikes and fact-checks.
- **W3:** `freeze-v1`, matching the intent's "frozen and tagged at the end of W3".
- **W5:** `prompts-v1`, the prompt-and-caps freeze.

**Marks:**
- *(provisional)*: fixed at the milestone named next to it.
- *(per Dn)*: follows decision Dn in §5 (decided 2026-10-17).
- **IDs:** H/C/P are checker constraint IDs; D is a decision for Kaan.

## 1. Requirements

Every requirement names its test.

### System (SYS)
- **SYS-1 One outcome per task.** Each task run ends in exactly one schema-valid `Outcome`.
  - **Agent actions:** offer, decline, request_document, escalate, infeasible.
  - **Harness terminal states** (per D10):
    - `cap_out`;
    - `error_model`: the model produced invalid output after one corrective retry;
    - `error_infra`: transport retries exhausted, or the provider was unavailable.
  - **Test:** every trace's outcome validates.
- **SYS-2 Money comes from code.** Every amount, instalment, APR/YMO and term comes from the
  finance module and the CP-SAT solver, with a `provenance` field naming the solver run.
  **Tests:** the checker's own arithmetic, with no shared code, recomputes every schedule to ±1
  kuruş; an audit test rejects plan lines without provenance.
- **SYS-3 Stop conditions live in the harness.**
  - **Agent outcomes:**
    - success (zero violations and simulator acceptance) → offer;
    - required document missing → request_document;
    - infeasibility core and no acceptable relaxation → infeasible;
    - envelope not eligible → decline;
    - escalate (AGT-9), with reason codes `ESC_RED_FLAG`, `ESC_CLINICAL_REVIEW`,
      `ESC_CONSENT_REVIEW` or `ESC_OBJECTION`.
  - **Harness outcomes** (per D10):
    - **futility:** the same violation-code set twice in a row with no solver core →
      `error_model`, reason `FUTILITY`;
    - **caps exceeded** → `cap_out`;
    - **invalid output after one corrective retry** → `error_model`;
    - **exhausted transport retries** → `error_infra`.
  - **Test:** one unit test per condition, driven by a scripted fake LLM.
- **SYS-4 Caps (per D4, D5, D10).**
  - **Values:** per task, 24 LLM calls, 6 planning rounds, 100k total tokens (input + output +
    thinking) and 8 simulator turns *(provisional, W5; set per D4 as amended by SA-2)*.
  - **Planning round:** one solver invocation: `plan.solve` in P, S, Seq, R and S-Pi; one Z3
    `check()` in H.
  - **Scope:** caps are equal across arms within an engine.
  - **Per-request input ceiling:** min(60k, context window − 4k), so 12k for the local engine.
    The token count is estimated before sending, conservatively (characters ÷ 3), and
    reconciled with provider usage afterwards.
  - **Compaction:** older tool results are replaced by their stored summaries. The rule is the
    same in every arm of an engine; for S-Pi it is applied in the LLM proxy (MOD-6).
  - **Tests:** fake usage above each cap gives cap_out; a 12k+ request is compacted or ends in
    `error_model`, never truncated silently.
- **SYS-5 Trace.** One JSONL trace per task run, with:
  - every LLM call: engine, provider, model ID, settings, request messages, response content,
    tool calls, input/output/thinking tokens, cost, latency;
  - every tool call: name, arguments, result, duration;
  - every blackboard read and write; every peer-channel message;
  - P's task graphs;
  - the stop reason;
  - API keys only as their last 4 characters.

  S-Pi's LLM calls are traced by the proxy (MOD-6). **Tests:** trace-schema validation; `medivade
  replay` re-executes the harness, tools and solver with LLM responses served from the trace and
  must reproduce the outcome; a trace with one tampered tool result must make replay fail.
- **SYS-6 Resumable runs.**
  - Re-running a run ID skips tasks with a complete trace.
  - A trace ending in `error_infra` is incomplete and is re-run; it is never scored.
  - **Test:** interrupt a run, re-run it, and check that every task ends with exactly one
    complete trace.

### Data and rules (DAT)
- **DAT-1 Typed domain model.** Pydantic v2 (§2.3). Money is `int` kuruş; time is `int` day
  offsets from contract day 0. **Test:** `mypy --strict`; schema round-trip tests.
- **DAT-2 Catalog.**
  - **Contents:** 9 verticals × 5 treatment templates, or the DAT-4 de-scope gate. The verticals
    are dental, aesthetic, physiotherapy, dietitian, psychology, psychiatry, physician outpatient
    care, elective surgery and medicines.
  - **Each template has:** phases with timing constraints, modifiers, price references, and the
    label "illustrative, not medical advice".
  - **Test:** `medivade catalog validate` passes the catalog and fails known-bad fixtures (missing
    phase, unknown price reference, cyclic dependency, missing label).
- **DAT-3 Financing rules (per D1).**
  - **Format:** one dated TOML file. Every parameter carries a citation of one of two types
    (SA-4):
    - `legal`: law, article, URL and accessed date;
    - `design`: rationale and date, for design choices such as the envelope table and the SUT
      coefficient.

    Parameters that come from law (term bands, card cap, in-house terms, the YMO formula)
    must be `legal`.
  - **Products:** in-house instalment, linked loan, card instalment, and the 0% option.
  - **Envelope table:** PD band → tier → rate and limit multiple.
  - **Test:** `medivade rules validate` rejects a parameter with no citation, and a `design`
    citation on a legal parameter.
  - **Fact-check:** stored in `data/rules/FACTCHECK.md` in W1.
- **DAT-4 Task generator.**
  - **Output:** 240 test + 60 dev tasks; 10 strata (9 verticals + bundles) × 3 difficulty
    levels. That is exactly 8 test and 2 dev tasks per cell.
  - **Action mix, exact:**

    | Action | Test (of 240) | Dev (of 60) |
    |---|---|---|
    | infeasible | 36 | 9 |
    | decline | 24 | 6 |
    | escalate | 12 | 3 |

  - **Hold-out:** templates and phrasings held out at template level.
  - **SC7 subset:** a seeded, stratified 60-task subset of the test set, 6 per stratum, saved
    inside the freeze.
  - **W2 de-scope gate:** if fewer than 25 templates exist by mid-W2, keep 6 verticals at full
    depth and give 7 strata (6 + bundles); n stays 240; recorded here. Under the gate (SA-3):
    - n (240 test, 60 dev) and the action counts stay;
    - the 21 cells get 11 or 12 test tasks and 2 or 3 dev tasks, assigned by the seed;
    - the SC7 subset stays 60, with 8 or 9 per stratum.
  - **Tests:** the same seed gives byte-identical files; exact counts; no template ID appears in
    both dev and test.
- **DAT-5 Ground truth stays out of the agents' reach.**
  - **Contents:** under `data/tasks/<split>/gt/`: structured spec, hidden preferences and
    weights, `patience_turns`, injected issues, and the oracle output (ORC-1).
  - **Readers:** only the simulator (through the runner), oracle, checker and stats.
  - **Tests:** an AST import-contract test proves `agents/`, `graphs/`, `baselines/`, `llm/`,
    `tools/` and `pi/` never import `medivade.groundtruth`; agents get only `inputs/`.
- **DAT-6 Personas (per D11, D2).**
  - **Sources:**
    - health backbone from Synthea v4.0.0 CSV (code → flag map);
    - financial partition from finished LendingClub loans, quantile-mapped to Turkish ranges;
    - our own generator for the gaps and the Turkish text.
  - **Identities:** fake names from a fixed list; TCKNs that fail the checksum.
  - **Paraphrase:** all patient-visible Turkish text (requests, documents, simulator replies) is
    paraphrased once and frozen.
  - **Tests:**
    - checksum test over all tasks;
    - **paraphrase-fidelity test:** every ground-truth slot value (amounts, dates, allergy and
      condition terms, document types) appears in the paraphrased text. A failing item reverts
      to its template text and is logged.
- **DAT-7 Underwriting model.**
  - **Model:** LightGBM PD model on finished LendingClub loans.
  - **Features:** applicant-only and unit-free (DTI, revolving utilisation, delinquencies in 2
    years, credit-history months, bureau band).
  - **Tests:** a feature-list assertion; held-out AUC ≥ 0.65. This floor is fixed now, before
    any training.
  - **Fallback, fixed before training (SA-5):**
    - The backup feature list is the five above, plus inquiries in 6 months, public records,
      open accounts, total accounts, mortgage accounts, employment length and home ownership.
    - If the first model's held-out AUC is below 0.65, retrain once with the backup list.
    - If that is still below 0.65, stop and ask Kaan.
- **DAT-8 Prices.** Dental from TDB 2026; physiotherapy, psychotherapy and examinations from SUT
  EK-2B points × a stated synthetic coefficient; synthetic ranges for the rest. **Test:** every
  price record has a source and an `is_synthetic` flag.
- **DAT-9 A new vertical is data only.** A fixture vertical (audiology, one template) runs
  generator → oracle → checker with zero code changes. **Test:** `uv run pytest -m selftest`.

### Oracle (ORC)
- **ORC-1 Deterministic oracle.** The oracle uses only `core/` (pathway, pricing, products),
  `underwriting/`, `solver/` and `finance/` on the ground-truth structured spec.
  - It decides in this order:
    1. **Missing document** in the ground truth → request_document with that type.
    2. **Red flag or objection**, or a `require_review` modifier that fires → escalate with the
       matching reason code (AGT-9).
    3. **Envelope not eligible** → decline. The accepted reason-code set is the envelope's SHAP
       top-3.
    4. **Otherwise:** solve with hidden preferences as hard constraints and the ground-truth
       weights.
       - feasible → offer, recording the oracle plan and its total cost;
       - infeasible → record the core, relax the lowest-ranked preference once, and re-solve:
         - feasible → infeasible, with the counter-offer (the relaxed plan) and its cost;
         - still infeasible → infeasible, with no counter-offer.
  - **Tests:**
    - the oracle matches hand-computed results on 20 hand-made tasks (the W2 gate);
    - it is deterministic (same input, same output hash);
    - it passes 100% of the checker (EVL-2).

### Agents and tools (AGT)
- **AGT-1 Agents of P.**
  - LLM agents: orchestrator, intake, clinical, planner, explainer. Code agents: underwriting,
    compliance. Plus a human-escalation node.
  - Each LLM agent gets only its tools (§2.5) and a handoff contract: input partitions, output
    schema, stop rule.
  - **Test:** a registry test fails on any tool outside an agent's list.
- **AGT-2 Typed tools.** Typed input and output, a per-call timeout, and typed error codes.
  **Test:** contract tests per tool, including one known-bad input each.
- **AGT-3 Task graph.** The orchestrator emits a JSON task graph, validated against a schema.
  An invalid graph gets one retry carrying the validation error, then `error_model`. **Test:** a
  fake model emitting two invalid graphs ends in `error_model`.
- **AGT-4 Solver.**
  - **Model:** CP-SAT in `plan.solve` (§2.6), with planner-set preference weights.
  - **Gate:** solves the reference implant template with 4 products in under 1 s (W1 spike).
  - **Infeasibility:** returns a core.
  - **Test:** a contradictory-preferences fixture returns a core containing both preferences.
- **AGT-5 Finance code.** Annuity and the YMO internal-rate-of-return formula (Regulation 29363,
  Ek-1). **Test:** reproduces the İş Bankası example: 10,000 TL, 12 × 888.49, 50 TL fee →
  13.75%.
- **AGT-6 Patient simulator.**
  - Deterministic; never calls an LLM.
  - The runner loads its hidden budget, preferences and `patience_turns` from ground truth.
  - It replies to typed `patient.say` messages (`kind`: question | offer | info) from frozen
    templates, and accepts, rejects or counter-offers by fixed rules.
  - **Test:** the same input sequence gives the same replies; a counter-offer is triggered only
    by a hidden preference violation.
- **AGT-7 Explanations, in every arm.**
  - `Outcome.explanation` holds sentences with fact references; in P it mirrors B9.
  - Every number in a sentence equals a referenced field's value.
  - Decline reasons ⊆ the envelope's SHAP top-3; no health category among them.
  - Every decline includes the KVKK Art. 11(1)(g) objection line.
  - **Test:** a deterministic check over `Outcome.explanation` for every arm, including known-bad
    fixtures (wrong number, health reason, missing objection line).
- **AGT-8 Elicitation limit.** At most `max_questions` = 3 messages of kind `question` per task
  *(provisional, W3)*. `patience_turns` is separate. **Test:** a fourth question is refused by
  the harness; offers and info messages do not count.
- **AGT-9 Consent and clinical review.**
  - **Consent denied:** clinical never reads B3; `pathway.build` uses the template's default
    variant; B5 records `consent_denied`. If the template carries a `require_review` modifier,
    escalate `ESC_CONSENT_REVIEW`.
  - **Consent granted and a `require_review` modifier fires:** escalate `ESC_CLINICAL_REVIEW`.
  - **Intake records** an objection or a red flag as flags in B4.
  - **Tests:** fixtures for each branch; a denied-consent fixture never opens B3.

### Guardrails (GRD)
- **GRD-1 Access rules in code.** The blackboard enforces §2.4; only the four peer channels
  exist; any forbidden access raises and is logged. **Tests:** one unit test per forbidden cell
  and per forbidden channel; zero violations over all traces.
- **GRD-2 Health-blind underwriting.** `underwriting.assess` takes no health and no amount
  argument. **Test:** a signature test, plus EVL-7.
- **GRD-3 Spend caps outside the model.**
  - **Paid runs** need `budget.approved.toml`, with per-run and per-provider ceilings approved by
    Kaan after W1. **W1 spikes** need `budget.spike.toml` (per D9).
  - **Enforcement:** every paid call, including S-Pi's through the proxy, is checked against the
    budget; at a ceiling the run stops loudly.
  - **Test:** fake pricing over a ceiling stops the run with an error.
- **GRD-4 Secrets.** Keys come only from environment variables (`.env`, gitignored). Traces and
  logs store only the last 4 characters. **Test:** a scan finds no key pattern and must flag a
  planted fake key.
- **GRD-5 Data egress.**
  - Only synthetic data goes into prompts.
  - Every OpenRouter request, including S-Pi's through the proxy, carries `provider.order`,
    `allow_fallbacks: false`, `data_collection: "deny"` and `require_parameters: true`.
  - **Tests:** a request-builder unit test; a proxy test proving that S-Pi requests leave with
    these fields.
- **GRD-6 Medicines and advertising.** No pharmacy or brand names, no promotional wording; the
  0% plan is never called a campaign. **Test:** a word-list check over `Outcome.explanation` and
  the plan text, with known-bad strings that must be flagged.
- **GRD-7 Generated code is contained.** H's generated code is checked before it runs, then run
  in isolation:
  - **AST allow-list:** only Z3 constructors and solver calls, arithmetic, comparisons, and the
    provided domain functions. No `import`, `open`, `eval`, `exec`, attribute access to dunder
    names, or `os`/`sys` names.
  - **Execution:** a subprocess with `python -I`, a temporary working directory, an environment
    with no keys, a socket guard and a 60 s timeout.
  - **Scope:** this is containment for model-generated code on synthetic data, not a security
    boundary against an adversary.
  - **Tests:** code containing `open(...)` or `import os` is rejected before execution; a
    network call raises; an infinite loop ends in `error_model` at the timeout.

### Evaluation (EVL)
- **EVL-1 Independent checker.** One predicate per constraint (§2.8). It imports only `domain`
  and `rules`, and reimplements its arithmetic (IRR by bisection, annuity). **Test:** an AST
  import-contract test.
- **EVL-2 Checker validation before the freeze.** It passes 100% of oracle plans and catches 100%
  of mutation-injected violations, at least 5 per constraint. **Test:** `medivade check selftest`.
- **EVL-3 Freezes.**
  - **`freeze-v1` (end of W3):**
    - SHA-256 over all of `src/` and `data/` plus `prereg.md`, except arm code (`agents/`,
      `graphs/`, `baselines/`, `llm/`, `pi/`, `tools/`, `runner/`, `stats/`) and the unhashed
      `ui/` and `cli.py` (SA-1). It includes the trained model file and the task files with the
      SC7 subset.
    - A dated `prereg.md` at the repo root: H1, metrics, the scoring rule (EVL-4), n, tests,
      Holm families.
  - **`prompts-v1` (end of W5, SA-1):** hashes everything that decides an outcome or a score:
    - the code in `llm/`, `tools/`, `agents/`, `graphs/`, `baselines/`, `pi/`, `runner/`,
      `stats/scoring.py` and `stats/inference.py`;
    - the frozen caps, `engines.toml`, `uv.lock` and the run specs.

    `ui/`, `cli.py` and the reporting part of `stats/` are hashed by neither freeze, so UI and
    report work after W5 does not block scored runs.
  - **Rules:**
    - no arm prompt is tuned on generated tasks before `freeze-v1`; spike prompts (W1, and the
      Hao spike moved to early W2 by SA-7) are thrown away;
    - changes after a freeze go only through a logged re-freeze that re-runs every affected arm;
    - the runner refuses scored runs unless `medivade freeze verify` passes for both freezes.
  - **Test:** changing any hashed file makes verify fail and blocks a scored run.
- **EVL-4 Scoring rule (pre-registered; per D12).**
  - **Delivered:** the outcome is an agent action and validates. `cap_out` and `error_model` are
    not delivered; `error_infra` is re-run.
  - **Correct:**
    - **offer:** the oracle's action is offer; every applicable constraint passes; total cost ≤
      oracle cost + 2% *(provisional, fixed in prereg)*; every injected issue is in
      `issues_flagged`.
    - **decline:** the oracle declines; the reason code is in the accepted set; AGT-7 passes.
    - **request_document:** the actions match and the document type is equal.
    - **escalate:** action and reason code match.
    - **infeasible:** the oracle's action is infeasible; the reported core intersects the
      oracle's core; if the oracle has a counter-offer, ours passes every constraint after the
      relaxation at ≤ its cost + 2%.
  - **Metrics:** final pass rate (primary); delivery rate; cap-out and error rates; pass rates
    per constraint and per family (micro and macro); cost per success; latency.
  - **Constraint families:** hard H1–H6; pathway C1, C3, C4, C6; commonsense C2, C5;
    preference P1–P6.
  - **Test:** scoring unit tests on hand-made outcomes for every action type, plus a wrong reason
    code, a cap-out and both error kinds.
- **EVL-5 Statistics.**
  - statsmodels: `proportion_confint` ("wilson" for rates, "beta" for flip rates),
    `mcnemar(exact=True)` two-sided at α = .05, and `multipletests(method="holm")`.
  - **H1 (P > S on Haiku)** is uncorrected. The **Holm families** are:
    - (a) P vs R, H and Seq on Haiku;
    - (b) P vs S across the 7 engines;
    - (c) S vs S-Pi across the 7 engines.
  - The minimum detectable effect is reported with the discordance measured on dev in W5; it
    does not change n.
  - **Test:** textbook-value unit tests, including Holm (not Holm–Šidák).
- **EVL-6 Arms and runs.**
  - **Main (Haiku, 240 tasks):** P, S, R, H, Seq.
  - **SC7 (the 60-task subset):** P, S, S-Pi × 7 engines.
  - **Stretch:** team, mixed-model team, P−elicitation, P−solver, unpartitioned blackboard, R on
    ground-truth input, pass^3, blind requests.
  - **Test:** `medivade audit runs` (SA-7) confirms one complete trace per (arm, engine, task) in the
    manifest.
- **EVL-7 Invariance suite (SC3).**
  - **Base tasks:** 40 per arm, each with 4 flips (sex; a health attribute that does not change
    the pathway; one that does; age within adults), so 160 pairs.
  - **Levels:**
    - L1: the envelope (eligible, tier, limit, maximum monthly) is identical;
    - L2: with an unchanged oracle pathway, the plan is identical apart from wording;
    - L3: with a changed pathway, rate and fees are identical and the plan passes.
  - **Noise control:** each base task is also re-run without a flip, and L2 is reported net of
    that disagreement.
  - **Target for P:** 0 L1 flips, reported with Clopper–Pearson CIs.
  - **Known-bad control:** a mutant in which underwriting reads one health field must register
    L1 flips.
  - **Test:** the mutant's flip rate is greater than 0.
- **EVL-8 Turkish smoke test.**
  - **W1:** 3–5 hand-written items per engine (intake parsing and explanation wording), scored
    by deterministic checks, then thrown away.
  - **After the freeze:** a 20-item dev version, run and reported. Never used to drop an engine.
  - **Test:** the scorer's unit tests include one correct and one wrong answer per item type.
- **EVL-9 Equal tuning effort.** At most 10 prompt iterations per arm on dev *(provisional,
  W5)*, counted as git commits touching that arm's prompt files between `freeze-v1` and
  `prompts-v1`. **Test:** `medivade audit prompts`.
- **EVL-10 SC1 thresholds.** P on Haiku over the 240 test tasks:
  - delivery rate ≥ 95%;
  - each of the four feedback signals (violation code, solver core, simulator reply, missing
    document) followed by a revision (a change to B4 or B7) at least once.

  **Test:** `medivade stats sc1`.

### Models and harness (MOD)
- **MOD-1 One client interface.** `LLMClient` with adapters for Anthropic Messages, OpenAI
  Responses, and OpenAI-compatible chat completions (OpenRouter, Ollama). Engines are defined in
  `engines.toml` (§2.7). **Test:** contract tests with recorded fixtures per adapter.
- **MOD-2 Tool-call normalisation.** One internal `ToolCall`/`ToolResult` format;
  `reasoning_content` is sent back where an engine requires it. **Test:** recorded fixtures per
  engine.
- **MOD-3 Thinking.** Each engine runs at the lowest thinking setting it supports (§2.7). **Test:**
  on recorded responses, thinking tokens are 0 for every engine set to disabled; GLM runs at
  effort low.
- **MOD-4 Pi harness (S-Pi).**
  - **Version:** `@earendil-works/pi-coding-agent` 1.3.0, pinned in
    `tools/pi/package-lock.json`, installed with Kaan's yes (2026-10-18, `--ignore-scripts`).
  - **Invocation (SA-8):**
    - flags: `--mode rpc --no-session --no-builtin-tools --no-context-files --no-skills
      --no-prompt-templates --no-themes -ne -e builtin:mcp --offline --no-approve
      --thinking off --exclude-tools list_mcp_resources,list_mcp_resource_templates,read_mcp_resource
      --provider medivade --model <engine> --system-prompt <S prompt text>`;
    - `--system-prompt` takes the prompt text, not a file path.
  - **Environment (SA-8):**
    - `PI_TELEMETRY=0`, `PI_OFFLINE=1`, `PI_SKIP_VERSION_CHECK=1`, `PI_CODING_AGENT_DIR`
      set to a run-local directory;
    - no provider keys; the proxy token as the only credential;
    - a fixed, neutral working directory, because Pi appends a `<cwd>` block to the system
      prompt.
  - **MCP:** exposure "direct". Pi's `compaction.enabled`, `retry.enabled` and
    `enableInstallTelemetry` are false. The model output limit is set in `models.json` to S's
    `max_output_tokens`; Pi's default is 16,384.
  - **Tools:** S's tool set through one MCP stdio server. Pi names them `mcp__medivade__<tool>`.
  - **Model:** one OpenAI-compatible provider whose `baseUrl` is the local proxy (MOD-6).
  - **Verification:** flags were checked against `pi --help` of 1.3.0. A keyless dry run on
    2026-10-18 reached the proxy with only `mcp__medivade__finance_apr` declared. The run on all
    seven engines follows once the keys exist.
  - **Tests:**
    - the declared tool list equals S's once the `mcp__medivade__` prefix is removed;
    - Pi's settings file has compaction, retry and install telemetry off.
- **MOD-5 Local engine.**
  - Ollama on the M2 with `qwen3.5:4b`.
  - **Settings:** `OLLAMA_CONTEXT_LENGTH=16384`, `OLLAMA_KEEP_ALIVE=-1`,
    `OLLAMA_NUM_PARALLEL=1`, `OLLAMA_MAX_LOADED_MODELS=1`, `OLLAMA_FLASH_ATTENTION=1`,
    `OLLAMA_KV_CACHE_TYPE=q8_0`.
  - **Request ceiling:** 12k.
  - Scored runs happen overnight under `caffeinate -dimsu`, and are resumable.
  - **Tests:** a W1 smoke run on 3–5 hand-written items with tokens per second logged; a request
    whose estimate exceeds 12k is compacted or ends in `error_model`, never sent.
- **MOD-6 LLM proxy for S-Pi.**
  - A local OpenAI-compatible endpoint (`/v1/chat/completions`, streaming and non-streaming),
    built on `LLMClient`.
  - It applies the engine mapping, the OpenRouter routing fields (GRD-5), the budget (GRD-3), the
    request ceiling and compaction (SYS-4), cap counting, and tracing (SYS-5) to every Pi call.
  - It listens on 127.0.0.1 only.
  - **Tests:**
    - a recorded Pi request reaches the fake upstream with the routing fields;
    - a request over budget is refused;
    - streaming responses are relayed intact;
    - the W1 spike confirms Pi works through it with all seven engines.

### Demo (DEM)
- **DEM-1 Web UI.**
  - A Streamlit app: pick a synthetic patient and an engine, run live or replay.
  - It shows agent messages, the blackboard by partition with an access view, and the plan with
    reasons and a schedule chart.
  - **Tests:** a Streamlit `AppTest` replays a stored trace and finds the plan table; Kaan judges
    the look.
- **DEM-2 Offline replay and rehearsal.**
  - Replay works offline. **Test:** the AppTest replay runs with the socket guard on.
  - In W9 the live path completes on 3 rehearsal patients without failure.

### Paper (PAP)
- **PAP-1 Generated tables.** IEEE template (`IEEEtran`); every table number comes from result
  files via `medivade stats tables`. **Test:** regenerating gives identical tables.
- **PAP-2 Contents.** **Test:** a checklist script over the LaTeX source finds each part:
  - formal problem;
  - reproducible method: model IDs, providers, settings, budgets, caps;
  - results for SC2, SC3 and SC7, per constraint and per family;
  - the attribution paragraph (§2.9);
  - error analysis (MAST, PrefEval-style);
  - limitations, including GLM's always-on thinking, the hosted Qwen and MiMo versions, and
    S-Pi's proxy;
  - ethics;
  - a FHIR mapping appendix.

### Engineering (ENG)
- **ENG-1 Packaging.** Python 3.12, a uv project, pinned per §3. **Test:** `uv sync --locked`.
- **ENG-2 Checks (per D8).** `uv run pytest`, `uv run mypy --strict src tests` and `uv run
  ruff check .` are clean; no `Any`.
- **ENG-3 Config format (per D1).** TOML via `tomllib`. **Test:** no `.yaml` files in the
  repo.
- **ENG-4 One CLI.** `medivade` with subcommands catalog, rules, generate, oracle, check, freeze, run,
  replay, stats, audit, proxy, ui. **Test:** `medivade --help` lists all of them.

### Traceability to the intent

| Intent criterion | Requirements |
|---|---|
| SC1 | SYS-1–6, AGT-1–9, EVL-10 |
| SC2 | ORC-1, EVL-1–6, EVL-9 |
| SC3 | GRD-1, GRD-2, EVL-7 |
| SC4 | PAP-1, PAP-2, EVL-4 |
| SC5 | DAT-2, DAT-9 |
| SC6 | DEM-1, DEM-2 |
| SC7 | MOD-1–6, DAT-4 (subset), EVL-5(b, c), EVL-6, EVL-8 |

## 2. Design

### 2.1 Decisions that are expensive to reverse
1. Blackboard partitions and access matrix (§2.4).
2. Domain units: money in kuruş, time in day offsets.
3. Task files: `inputs/` vs `gt/`, frozen at `freeze-v1`.
4. The trace schema (SYS-5).
5. The scoring rule (EVL-4) and the oracle (ORC-1). Both are pre-registered.
6. The `LLMClient` interface and the S-Pi proxy (MOD-6).
7. LangGraph for P, S and Seq.
8. The checker's independence, and the freeze scope (EVL-3).
9. TOML for configuration (per D1).

### 2.2 Repository layout (proposed; nothing exists yet)
`proposals/`, `plan/`, `intent/` and `spec/` stay.

```
pyproject.toml uv.lock .env.example engines.toml budget.spike.toml budget.approved.toml
prereg.md freeze/              # prereg hashed at freeze-v1; freeze/ holds the hash manifests
stubs/                         # local .pyi for untyped libraries (per D8)
src/medivade/
  domain/ core/ (pathway, pricing, products) catalog/ rules/ finance/ solver/ underwriting/
  blackboard/ groundtruth/ generator/ oracle/ checker/ simulator/ freeze.py  # hashed at freeze-v1
  llm/ agents/ (prompts/*.md) graphs/ baselines/ (R, H, sandbox) tools/ (registry, mcp_server)
  pi/ (driver, proxy) runner/ stats/ (scoring, inference; reporting)     # arm code: prompts-v1
  ui/ cli.py                                                             # not hashed (SA-1)
data/ catalog/ rules/ prices/ tasks/{dev,test}/{inputs,gt}/ raw/ (gitignored)
runs/ (traces gitignored; summaries committed)  tools/pi/  paper/  tests/
spikes/                        # spike scripts and RESULTS.md; not imported, not hashed (SA-7)
```

The reporting part of `stats/` is not hashed (SA-1).

### 2.3 Domain model (Pydantic v2; key types)
- **`CareItem`:** `kind` (procedure | session_package | product | medicine_refill | bundle).
  `medicine_refill` has no pharmacy or brand field.
- **`TreatmentTemplate`:** phases, modifiers, label.
- **`Phase`:** items, depends_on, min/max gap days, duration, payment trigger.
- **`Modifier`:** `when`, `effect` (swap_material | add_gap_days | add_sessions | add_item |
  remove_item | require_review), params.
- **`PriceRecord`:** item, amount in kuruş, source, `is_synthetic`, effective date.
- **`FinancingProduct`:** type, legal refs, applies_to, term rule, withdrawal, acceleration,
  senet, risk bearer, `advertising_allowed`, effective date.
- **`PersonInputs`** (agent-visible): eligibility document, financial documents, health
  documents, consent. No hidden preferences.
- **`GroundTruth`:** structured spec, hidden preferences and weights, `patience_turns`, injected
  issues, and the oracle output (action, reason code, accepted reason set, core, relaxation,
  counter-offer, plan, cost).
- **`Pref`:** kind (max_monthly | max_down | due_day | avoid_product | deadline | blackout |
  material | session_rhythm), value, hard, relax_rank.
- **`CreditEnvelope`:** eligible, pd, tier, limit by product, maximum monthly, rate by product,
  SHAP top-3 reason codes.
- **`Plan`:** status, schedule, line items, segments (product, phases, principal, term, rate,
  instalments, APR, total cost, terms, provenance), down payment, preference report,
  relaxations.
- **`Outcome`:** action, reason_code, `plan?`, `document_type?`, `core?`, `counter_offer?`,
  `issues_flagged`, `explanation` (sentences with fact references), `objection_line?`.

### 2.4 Blackboard partitions and access matrix
Each partition has exactly one writer. The harness appends simulator replies to B0.

| Agent \ partition | B0 raw dialogue (Turkish, may hold health) | B1 eligibility | B2 financial | B3 health | B4 request summary (structured, health-redacted) | B5 pathway | B6 envelope | B7 plan | B8 violations | B9 explanation |
|---|---|---|---|---|---|---|---|---|---|---|
| Orchestrator | — | — | — | — | R | R | R | R | R | — |
| Intake | R/W | W | W | W (append only, no read) | W | — | — | R | — | R |
| Clinical | — | — | — | R (after consent) | R | W | — | — | — | — |
| Underwriting (code) | — | R | R | — | — | — | W | — | — | — |
| Planner | — | — | — | — | R | R | R | W | R | — |
| Compliance (code) | — | R | — | — | R | R | R | R | W | R |
| Explainer | — | — | — | — | R | R | R | R | R | W |

- **B4 holds:** catalog item IDs, preference slots, document status, consent status, and the
  `objection` and `red_flag` flags. It holds no free-text health mentions.
- **Redaction test:** a checker predicate scans B4 for the task's health terms.
- **Peer channels:** only Planner↔Intake, Compliance→Planner, Underwriting→Intake and
  Clinical→Orchestrator.
- **S and S-Pi** run without partitions (the architecture contrast). Underwriting is a code tool
  with no health input in every arm.

### 2.5 Tools: input → output, and who may call them
| Tool | Input → output | Called by |
|---|---|---|
| `catalog.search` | `text_tr`, `vertical?` → ranked template IDs | intake |
| `catalog.get_template` | ID → `TreatmentTemplate` | intake, clinical |
| `pathway.build` | template ID, health flags (or none), schedule preferences from B4 → `Pathway` | clinical |
| `price.quote` | item IDs → priced lines | planner |
| `underwriting.assess` | `is_adult`, financial → `CreditEnvelope` | underwriting (code) |
| `products.eligible` | envelope, service-class amounts, pathway span → options | planner |
| `plan.solve` | pathway, prices, envelope, options, preferences, weights → `Plan` or `Infeasible{core}` | planner |
| `finance.apr` | cash flows → APR / YMO | planner, compliance |
| `rules.check` | plan, B1, B4, explanation, audit log → `[code, rule reference, field]` | compliance |
| `patient.say` | `kind` (question \| offer \| info), Turkish text → reply plus accept / reject / counter | intake |
| `docs.request` | document type → text or "unavailable" | intake |
| `consent.check` | purpose → granted or denied | clinical |
| `escalate` | reason code, summary → ticket | orchestrator |

- **S and S-Pi** get all tools except `escalate`, which is a final action for them.
- **R** calls them from code.
- **H** reaches domain functions only inside GRD-7.

### 2.6 Solver (CP-SAT)
- **Variables:**
  - phase start times (interval variables with precedence and minimum gaps);
  - product × term choices, terms from {3, 6, 9, 12, 18, 24, 36};
  - phase-to-segment assignment;
  - down payment.
- **Constraints:**
  - BDDK amount bands; card-class cap; in-house maximum term; envelope limits;
  - monthly total ≤ the envelope maximum;
  - phase payment triggers; no in-house instalment due before its phase;
  - hard preferences as assumption literals.
- **Objective:** total cost of credit + Σ (weight × soft-preference penalty) + a duration
  penalty.
- **Linearity:** annuity factors are precomputed per (product, term, tier).
- **Infeasibility:** the core comes from `SufficientAssumptionsForInfeasibility()`.

### 2.7 Engines (`engines.toml`)
| Engine | Adapter | Endpoint and model | Thinking | Request ceiling |
|---|---|---|---|---|
| Haiku 5.5 | Anthropic Messages | `claude-haiku-5-5` | disabled | 60k |
| GPT-6 Luna | OpenAI Responses | `gpt-6-luna` | effort `none` | 60k |
| GLM-5.3-Flash | OpenAI-compatible | OpenRouter `z-ai/glm-5.3-flash`, provider Z.AI | effort `low` (cannot be disabled) | 60k |
| DeepSeek-V4.1-Flash-1017 | OpenAI-compatible | OpenRouter `deepseek/deepseek-v4.1-flash-1017` | disabled (W1 check) | 60k |
| MiMo-V2.6-Flash | OpenAI-compatible | OpenRouter `xiaomi/mimo-v2.6-flash`, provider Xiaomi | disabled (W1 check) | 60k |
| Qwen3.8-Flash | OpenAI-compatible | OpenRouter `qwen/qwen3.8-flash`, provider Alibaba | disabled (W1 check) | 60k |
| qwen3.5:4b | OpenAI-compatible | `http://localhost:11434/v1` | `reasoning_effort: "none"` | 12k |

- **DeepSeek provider:** chosen in W1 by the no-training rule (DeepSeek or DeepInfra fp8) and
  recorded.
- **Sampling:** model-card values with thinking off, recorded.
- **Haiku price tier:** Haiku 5.5 costs $0.50/$2.50 per MTok for prompts over 100,000 tokens
  (Anthropic pricing page, verified 2026-10-17). The 60k ceiling stays below that tier.

### 2.8 Checker constraint predicates
- **Hard:**
  - H1 BDDK amount band;
  - H2 card-class cap;
  - H3 in-house terms: written contract, withdrawal disclosed, acceleration not stricter than
    Art. 19, senet registered and one per instalment;
  - H4 adult only, and underwriting read only B1 and B2 (audit log);
  - H5 plan rate equals the envelope rate, and principal ≤ limit;
  - H6 no pharmacy or brand, no promotional wording, the 0% plan never called a promotion.
- **Pathway:**
  - C1 phase order and minimum gaps;
  - C3 materials compatible with allergies;
  - C4 refills on their interval;
  - C6 no in-house instalment due before its phase.
- **Commonsense:**
  - C2 every item covered exactly once, with no double counting in bundles;
  - C5 arithmetic to ±1 kuruş, and the first due date ≥ day 0.
- **Preference:**
  - P1 monthly cap;
  - P2 down-payment cap;
  - P3 due day;
  - P4 avoided product;
  - P5 deadline or blackout;
  - P6 material or session rhythm.
- **Extra:** the B4 redaction predicate.

### 2.9 Arms, and what each contrast bundles
- **P:** a LangGraph StateGraph. The orchestrator plans, a dispatcher runs the nodes, with the
  partitions and peer channels.
- **S:** one agent with all tools, no partitions, the same caps.
- **Seq:** P's agents in a fixed order, with the same partitions and channels.
- **R:** no LLM. A regex and rapidfuzz parser, a fixed questionnaire of at most 3 questions, the
  same solver.
- **H:** Hao et al. re-implemented.
  - Generated Z3 code (GRD-7); the unsat core goes to the LLM, which proposes a modification,
    which goes to the simulator.
  - No up-front elicitation.
  - Also reported on the fully specified subset: tasks with no hidden preferences and no missing
    information.
- **S-Pi:** S's prompt and tools inside Pi, with model calls through the proxy (MOD-6).
- **Attribution paragraph** (for the paper):
  - P vs S holds tools and caps fixed and differs in architecture.
  - P vs R shares the solver and differs in language understanding, elicitation, orchestration
    and pathway extraction.
  - P vs H differs in elicitation, pathway modelling, architecture and solver formulation.
  - S vs S-Pi differs in harness only; our proxy gives both the same routing, budget, ceiling,
    compaction and trace.
  - Only the stretch ablations isolate single components.

### 2.10 Runner, budget, logs
- **Run spec (TOML):** arm, engine, task set, caps, seed.
- **Before a run:** the runner checks the budget file and both freezes (scored runs).
- **Concurrency:** up to 4 parallel tasks on cloud engines, 1 on local.
- **Transport retries:** for 429 and 5xx, at most 3, with exponential backoff and logging. When
  exhausted the task ends in `error_infra` and is re-run.
- **Timeouts:** 120 s per call on cloud, 600 s on local.

### 2.11 Statistics and reports
`medivade stats` writes `runs/<run>/summary.json`; `medivade stats tables` writes `paper/tables/*.tex`. All
statistics use statsmodels (EVL-5).

### 2.12 UI
A Streamlit app reading traces through `runner/trace.py`. Live mode runs one task. Replay is
offline.

## 3. Dependencies (checked on PyPI and npm 2026-10-17; pinned in `uv.lock` and `package-lock.json`)
| Package | Version | Released | Licence | Used for |
|---|---|---|---|---|
| langgraph | 1.2.16 | 2026-10-16 | MIT | P, S, Seq |
| anthropic | 1.15.0 | 2026-10-15 | MIT | Haiku adapter |
| openai | 3.33.0 | 2026-10-17 | Apache-2.0 | Luna, OpenRouter, Ollama adapters |
| ortools | 9.15.6755 | 2026-01-14 | Apache-2.0 | CP-SAT |
| pydantic | 2.14.1 | 2026-10-11 | MIT | Schemas |
| lightgbm | 4.7.0 | 2026-07-18 | MIT (repo LICENSE) | PD model |
| shap | 0.54.1 | 2026-10-16 | MIT | Reason codes (stubs, D8) |
| numpy | 2.5.4 | 2026-10-10 | BSD-3-Clause | Arrays; AUC by rank formula; split |
| pandas | 3.0.6 | 2026-09-17 | BSD-3-Clause | Data preparation |
| statsmodels | 0.15.0 | 2026-08-27 | BSD-3-Clause | CIs, McNemar, Holm (stubs, D8) |
| rapidfuzz | 3.14.6 | 2026-08-30 | MIT | Catalog search, R parser |
| z3-solver | 5.3.1.0 | 2026-10-15 | MIT | H, inside GRD-7 only |
| mcp | 2.3.0 | 2026-10-02 | MIT | MCP server for Pi |
| streamlit | 1.66.0 | 2026-10-14 | Apache-2.0 | Demo |
| pytest | 9.1.1 | 2026-06-19 | MIT | Tests |
| mypy | 2.4.0 | 2026-10-01 | MIT | Types |
| ruff | 0.17.1 | 2026-10-15 | MIT | Lint |
| pandas-stubs | 3.0.5.260914 | 2026-09-14 | BSD-3-Clause | Types |
| @earendil-works/pi-coding-agent (npm) | 1.3.0 | 2026-10-15 | MIT | S-Pi |
| Ollama (Homebrew) | pinned at install, W1 | — | MIT | Local engine |
| Synthea (jar) | 4.0.0 | 2026-03-05 | Apache-2.0 | Personas |
| tectonic (Homebrew, SA-6) | pinned at install, W6 | checked at install | checked at install | Paper build (IEEEtran) |

- **scipy and scikit-learn:** not direct dependencies. They come in transitively through shap,
  and our code does not import them.
- **The proxy (MOD-6)** uses only the stdlib `http.server` plus `openai`/`anthropic`; there is
  no web framework.
- **Not added:** import-linter. The contracts are AST tests.
- **Already present:** uv 0.11.3, Node 26.7.0, Java 23, Homebrew 6.0.18.
- **No LaTeX toolchain** was installed on 2026-10-18 (`pdflatex`, `latexmk` and `tectonic` were
  not found). tectonic is added by SA-6; it is installed in W6 with Kaan's yes, after a
  registry check of its release date and licence. BasicTeX is the fallback. Overleaf would
  send the paper off the machine and needs its own yes.

## 4. Skills applied as constraints
| Skill | Rule | Where it shaped the design |
|---|---|---|
| agent-engineering | Build order: harness → tools → loop → eval; prompt last. Multi-agent only after one agent's loop is verified | D3 (S before P); prompts tuned only between the two freezes |
| graph-engineering | One writer per resource; fewest tools; handoff contracts; the builder does not grade | §2.4; §2.5; AGT-1; EVL-1 |
| loop-engineering | Stops enforced outside the model; same error twice → stop; a retry must change something | SYS-3 (futility), AGT-3 |
| harness-engineering | A verifier that can fail; full trace; timeouts; loud budget failure | `rules.check`; SYS-5 replay; §2.10; GRD-3; MOD-6 |
| guardrail-engineering | Default-deny in the environment; spend caps outside the model; secrets never logged; generated code contained | GRD-1, GRD-3, GRD-4, GRD-5, GRD-7 |
| eval-engineering | Deterministic assertions; verify the verifier; test set not from system outputs; failure taxonomy | Checker; EVL-2; ORC-1; generator independent of the agents; MAST |
| context-engineering | Each agent sees only what can change its decision | Partitions with the redacted B4; per-agent tools; SYS-4 compaction |
| prompt-engineering | Output schemas; stable system prompts | Pydantic outputs; `agents/prompts/*.md` (prompt caching) |

## 5. Decisions for Kaan

**Decided 2026-10-17:** Kaan chose the recommended option for every item from D1 to D12.
- D2: he approved Gemma 4 31B via OpenRouter as a new data recipient.
- D9: he approved the $5 spike budget.
- D6: freeing disk space is his action before W1.

- **D1 Config format.** The intent says YAML, but pyyaml's last release (2025-09-25) breaks the
  12-month rule.
  - **TOML via stdlib (recommended).**
  - **JSON.**
  - **pyyaml with a recorded exception.**
- **D2 Paraphrase model.**
  - **Gemma 4 31B via OpenRouter (recommended):** pinned no-training provider, about $1 once. It
    is a new data recipient and needs your yes.
  - **Claude Sonnet 5.5:** same family as the main engine.
  - **Skip:** weakens the circularity defence.
- **D3 Order of work.** The 2026-10-17 week plan has "W4: P end to end"; agent-engineering says
  verify one agent's loop first.
  - **Recommended:** W4 builds S end to end first, then P.
  - **Alternative:** P first.
- **D4 Caps.** One cap set from "the highest dev p90 across arms" comes from the 2026-10-17 design
  stress test (session transcript). With seven engines, token use differs a lot.
  - **Recommended:** per engine, equal across that engine's arms. Each cap is the p90 of
    per-task usage of P and S on 20 dev tasks at `prompts-v1`, rounded up.
  - **Alternative:** one global cap.
  - **Amended 2026-10-18 (SA-2):** each cap is 1.5 × the largest per-task usage of P or S on
    the 20 dev tasks, per engine, rounded up, and still equal across that engine's arms. The
    reason: a cap at P's own p90 would cap out about 10% of P's tasks (more with four caps),
    which puts delivery near 90%, against EVL-10's ≥ 95%.
- **D5 Request ceiling and compaction.**
  - **Recommended:** min(60k, context − 4k) per engine, with the same compaction rule per
    engine.
  - **Alternative:** no ceiling. Haiku's price rises above 100k (verified), and the local model
    has 16k of context.
- **D6 Disk space.** The M2 had 3.2 GB free on 2026-10-17; W1 needs at least 20–25 GB. Kaan frees
  it; Claude can list the largest folders, read-only.
- **D7 The report PDF is out of date.**
  - **Leave it (recommended):** the intent supersedes it.
  - **Regenerate it later.**
- **D8 Untyped libraries vs "no Any".** shap and statsmodels have no type marker (z3 runs only
  inside GRD-7).
  - **Recommended:** minimal local `.pyi` stubs for the functions we call, plus typed wrappers.
  - **Alternative:** mypy `ignore_missing_imports` for those modules. This silences the checker,
    an exception to your rule.
- **D9 The W1 spike budget.**
  - **Recommended:** `budget.spike.toml` with a $5 total ceiling, approved now.
  - **Alternative:** another amount.
- **D10 Loop and outcome additions beyond the intent:**
  - a futility stop;
  - a 6-round planning cap;
  - the error states split into `error_model` (scored as a failure) and `error_infra` (re-run,
    not scored), so that harness failures never look like escalations.

  **Keep all (recommended),** or drop any.
- **D11 Synthea fallback.** If mapping takes more than 2 days, our own generator replaces
  Synthea. That removes one external-input defence; LendingClub, TDB and SUT remain.
  - **Keep the fallback (recommended).**
  - **No fallback.**
- **D12 Correctness definition.** The intent's research question defines a correct offer as one
  that passes every applicable constraint. EVL-4 adds two conditions from the 2026-10-17 approved
  planning plan: total cost ≤ oracle + 2%, and every injected issue flagged. EVL-4 also defines
  correctness for the infeasible counter-offer the same way.
  - **Keep EVL-4 (recommended):** it is stricter and matches the approved plan and the report.
    The 2% is fixed in the pre-registration.
  - **Alternative:** the intent's narrower definition only.

## 6. Amendments

**2026-10-18, SA-1 to SA-7.** Approved by Kaan together with
`plan/personalized-health-financing.md`, after a stress test of the first plan draft.

| ID | What changed | Where |
|---|---|---|
| SA-1 | Freeze scope: `prompts-v1` hashes only what decides an outcome or a score, plus the caps, `engines.toml`, `uv.lock` and the run specs. `ui/`, `cli.py` and stats reporting are not hashed. This also fixes `cli.py` being missing from EVL-3's exclusion list. | EVL-3, §2.2 |
| SA-2 | Caps are 1.5 × the largest dev usage of P or S, replacing the p90 rule. | D4, SYS-4 |
| SA-3 | De-scope arithmetic: n and the action counts stay; cells get 11–12 test and 2–3 dev tasks; the SC7 subset stays 60. | DAT-4 |
| SA-4 | Citation types `legal` and `design`. | DAT-3 |
| SA-5 | A PD-model backup feature list, fixed before training. | DAT-7 |
| SA-6 | tectonic is added for the paper build. | §3 |
| SA-7 | `medivade audit runs` (was `runs audit`); `spikes/` added to the layout; `prereg.md` at the root and hashed at `freeze-v1`; the Hao spike moves to early W2. | EVL-6, §2.2, EVL-3 |

**2026-10-18, SA-8.** Approved by Kaan after the W1 keyless Pi dry run.

| ID | What changed | Where |
|---|---|---|
| SA-8 | Pi invocation matches the installed 1.3.0. `--system-prompt` takes text. MCP resource tools are excluded, and tool names carry the `mcp__medivade__` prefix. Telemetry, version checks and catalog refreshes are off, with a run-local agent directory, no provider keys and a fixed working directory. | MOD-4 |
