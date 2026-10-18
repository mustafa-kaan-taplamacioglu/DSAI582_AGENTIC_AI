# Updates — DSAI 582 Agentic AI (final project: Medivade)
_Where this project stands. CLAUDE.md holds how it works._

## Now
- **The final project is Medivade:** a multi-agent planner for personalised healthcare payment
  plans in Turkey. It runs on synthetic data, with no real lending.
- **Rubric-first v2 since 2026-10-18 (`1e4479b`).** Kaan's direction: implement the course
  rubric visibly and aim for full marks. Every item names its rubric line and the evidence a
  grader sees.
  - `intent/` (A2), `spec/` v2 and `plan/` v2 are the source of truth.
  - W1 = 2026-10-19; W10 ends 2026-12-27.
- **Built and green** (174 tests, mypy strict, ruff):
  - finance, which reproduces Regulation 29363 Ek-1;
  - the CP-SAT solver gate;
  - `LLMClient` with its budget guard and key masking;
  - the cited rules file and `medivade rules validate`;
  - the Turkish smoke scorer;
  - `credit.assess` and `rules.check`;
  - spike scripts that wait for keys.
- **Frozen, not extended:** the Pi proxy, MCP server and Pi install, and `engines.toml` with 7
  engines.
- **Dropped:** Synthea, LendingClub, the paraphrase model, LightGBM, SHAP, Z3, LangGraph, the
  Hao baseline and hash freezes. Disk and Kaggle are no longer needed.

## Next
- [x] **Rest of W1 (code), done 2026-10-18:**
  - `credit.assess`, a points scorecard (`data/credit/scorecard.toml`), in `2256db4`;
  - `rules.check` with the `Plan` record, in `5432410`.
- [x] **W1 spike done 2026-10-18 (`6b972d0`):**
  - Haiku 5.5 tool call and Turkish answer correct; smoke test 5/5;
  - $0.0005 spent;
  - details in `spikes/RESULTS.md`.
- [x] **Dev budget:** Kaan approved $15 for W3–W5, Anthropic only, in `budget.approved.toml`.
- [ ] **W2:** solver preferences and infeasibility core (first); catalog (10 templates) and
  pathway; prices; patient simulator; generator; oracle; brute-force check.

## Open questions
- **For the instructor (Kaan asks):** the demo date, the IEEE page limit, and whether a
  self-built synthetic task set is acceptable.
- **The v2 dispatcher** is plain Python instead of LangGraph (spec v2 §2.10). Kaan may overrule.
- **The test-run budget:** about $18 on Haiku 5.5 (estimate from the W1 spike). Kaan approves
  it at W5.
- **Repo backup:** there is no remote. Options are an external disk, or a private remote
  (needs Kaan's yes).

## Maybe for CLAUDE.md
- **Every planned item names its rubric line** (agent system / evaluation / IEEE paper) and its
  evidence. Anything else is stretch. This is a proposed one-liner for the project CLAUDE.md;
  it needs Kaan's yes.
- **Project checks:** `uv run pytest`, `uv run mypy --strict src tests`, `uv run ruff check .`.
  CLI: `medivade`.
- **Build commands for the existing decks:**
  - `python3 proposals/build_pdf.py` → `proje_onerileri.pdf`;
  - `python3 proposals/build_quant_pdf.py` → `quant_project_ideas.pdf`;
  - `python3 proposals/build_medivade_report.py` → `medivade_fizibilite_raporu.pdf`.

---

## Log

### 2026-10-18 (late night) — rules.check made fail-closed after a security review
**Did** `d2a7307` adds four checks so that a plan proposed by an LLM (the P − solver row) cannot
slip through. The checks catch:
- a missing phase date;
- the wrong phase order or gaps;
- understated instalments;
- unordered instalments.

**Why** The background security review flagged business-logic and fail-open issues in
`rules.check`. Only the titles reached this session.

**Didn't work** One mutant has the same length as the code it replaces, and it was restored
within the same second. The stale `.pyc` then kept the mutant running, so a real test went red.
This can cause a false red, never a false green. The scratch mutation script now deletes
`__pycache__` after each restore.

### 2026-10-18 (night) — Re-scoped to a rubric-first v2
**Did** Kaan redirected the project: "proje instructionlarını explainable bir şekilde implement
edip projeden tam puan almaya odaklanmalıyız". The three artifacts were rewritten as intent A2,
spec v2 and plan v2 (`1e4479b`), and four unused dependencies were removed (`f1c2f3f`).

**Why** W1 had drifted into work that earns no rubric points:
- primary-text legal checks;
- Pi telemetry and proxy hardening;
- 7 engines;
- hash freezes.

The real risk was the schedule.

**What a Plan-agent critique added:**
- task graphs that differ per case;
- named memory, parallel steps and human-in-the-loop (course topics);
- fair baselines: NoTools gets the data it needs, plus R-gold and P − solver rows;
- n = 200, with P and S run 3 times;
- an error taxonomy and an unseen-phrasing split;
- W4 de-risked by building P from the fixed pipeline first.

**Didn't work**
- The first commit attempt of the re-scope went in without spec v2: the Write was rejected
  because the file had changed since it was read.
- The commit was amended once spec v2 was written.


### 2026-10-18 (evening) — W1 code steps built ahead of keys and installs
**Did** Steps 1, 2, 3 and 7 are done, plus the code halves of steps 4, 5 and 8. Commits run
from `06b1ae8` to `c3ada57`. Each guard was checked by injected mutations; every mutation
fails at least one test.

**Why** None of these need keys, money or installs beyond `uv sync`, so W1's riskiest unknowns
(the engines, Pi) can run the moment `.env` and the Pi install exist.

**Findings**
- Haiku 5.5 rejects temperature, top_p and top_k with a 400. `EngineConfig` forbids them for
  Anthropic engines.
- OpenRouter's `provider.order` takes slugs (`z-ai`, `deepseek`, `xiaomi`, `alibaba`) or a
  variant (`crusoe/bf16`). The API does not expose training policy, so `data_collection: deny`
  is checked live in the spike.
- mcp 2.x renamed FastMCP to `MCPServer`. Wire tool names use `_`, not `.`.
- uv reinstalls z3-solver on every `uv run`: the wheel's tag (macosx_13_3) does not match the
  installed tag check (15_0). It costs 2 ms and z3 works, so it is not fixed.
- A background security review found the proxy unauthenticated (CSRF / DNS rebinding could
  spend API credit). It was fixed in `c3ada57`: a bearer token, a local Host header and JSON
  are now required.

**Fact-check findings**
- **BDDK 11152** binds finance companies too, read from the primary text.
- **The health card cap is 9 months**, from BDDK 8198. The "12 months" figure came from a
  secondary source and does not hold.
- **RG 33401** removed the retail 12-month cap and gave the Ministry of Trade the power to set
  instalment terms.
- **KKDF 15% / BSMV 10%** come from secondary sources only.
- **bddk.org.tr** omits its intermediate certificate. Completing the chain from the AIA URL,
  verified against the system roots, reaches it without turning TLS verification off.
- **The Ek-1 official rate** (16.48698695%) rounds the discounted terms. The unrounded root is
  16.4872077%.
- **The Kim et al. "17.2×" figure** came from search snippets and is not in the paper's
  abstract.

**Pi findings**
- Install telemetry is on by default (`enableInstallTelemetry`), so every Pi run sets
  `PI_TELEMETRY=0` and `PI_OFFLINE=1`.
- My first `pi --version` / `pi --help` ran without those variables. They created
  `~/.pi/agent/` with two empty files, which I removed. Whether they fetched pi.dev's model
  catalog is unverified; no code or prompts were sent.
- Pi appends a `<cwd>` block to the system prompt, so W5 uses a fixed neutral cwd. It asks for
  16,384 output tokens by default, which W5 sets in models.json to match S.

**Didn't work** I committed `3598d94` without reading the check output; mypy and ruff had one
error each. The commit was amended to `6103c83` after the fix. From then on, commits go through
a gate script that stops on any failing check.

### 2026-10-18 — Build plan approved; spec amended (SA-1 to SA-7)
**Did** Wrote `plan/personalized-health-financing.md` in plan mode. Kaan approved it, and the
spec amendments it needed were applied first (`42b5939`, then `398c82e`).

**Why** A fresh-context Plan agent stress-tested my first draft. I checked each finding against
the spec text, and these held:
- the D4 p90 cap contradicts EVL-10's ≥ 95% delivery (SA-2);
- EVL-3 would freeze `cli.py` at W3, and `ui/` and `stats/` at W5, which would block the W7–W8
  work (SA-1);
- the DAT-4 de-scope arithmetic did not add up (SA-3);
- the envelope table cannot cite a law (SA-4);
- the DAT-7 AUC floor had no fallback (SA-5);
- no LaTeX toolchain is installed (SA-6);
- the spec never defines the difficulty levels or "injected issue". These go into
  `data/tasks/DESIGN.md` in W2, and Kaan approves it.

The agent's other schedule points were also adopted:
- underwriting moves to W2, because of ORC-1's W2 oracle gate;
- the Hao spike and the sandbox move to early W2;
- the Synthea spike stays in W1;
- the replay UI moves to W6;
- the paper starts in W6.

**Riskiest step** W5 → `prompts-v1`: six arms, seven engines and the cap sweep in one week. The
early warning is P and S on 5 dev tasks on all 7 engines by the end of W4.

**Stopped at** The plan is committed. W1 is waiting on Kaan's "Before W1" actions, starting with
Kaan's yes for `uv sync`.

### 2026-10-17 — Medivade intent, A1 and spec approved; project renamed
**Did**
- Local git repo with no remote. Commits:
  - `8885c80` initial;
  - `1a1d689` intent;
  - `2198135` A1, models and harness;
  - `6b13f11` `.env` ignored;
  - `dd8a172` spec;
  - `b1f8d4b` rename to Medivade.
- The Cherry-named report files became `medivade_*`. Factual Cherry mentions stay.

**Why — key decisions** (Kaan, 2026-10-17):
- **Health data shapes only the care pathway and the payment timing.** Underwriting is code and
  financial-only, with age used only as `is_adult`. Reasons: 6701 Art. 3/5 and KVKK Art. 6. It
  is tested by counterfactual invariance (SC3).
- **Scope:** 4 financing products (in-house instalment, linked loan, card, 0% option); 9
  verticals plus bundles. Primary research question: personalisation, with pre-registered H1 =
  P > S on Haiku.
- **Baselines:**
  - R: rules, using the same CP-SAT;
  - H: Hao et al. (NAACL 2025), re-implemented because the repo has no licence;
  - Seq.
- **Metrics:** TravelPlanner-style final pass rate on 240 test and 60 dev tasks.
- **P (proposed system):** an orchestrator, 4 restricted peer channels, and a blackboard with
  partitions B0–B9 and an access matrix. Kaan's full mesh is a stretch arm.
- **Engines:**
  - Claude Haiku 5.5 is the main engine;
  - gpt-6-luna through the OpenAI Responses API;
  - GLM-5.3-Flash, DeepSeek-V4.1-Flash-1017, MiMo-V2.6-Flash and Qwen3.8-Flash through
    OpenRouter, with pinned providers that do not train on prompts;
  - local `qwen3.5:4b` (Ollama on the M2).
  - SC7 runs P, S and S-Pi (S inside the Pi 1.3.0 harness, calling through our LLM proxy) on all
    7 engines over a 60-task subset.
- **Spec decisions D1–D12, each the recommended option:**
  - TOML for config;
  - Gemma 4 31B paraphrases the patient text, via OpenRouter;
  - S before P;
  - caps per engine, set at W5;
  - request ceiling min(60k, context − 4k);
  - the old PDF is left as it is;
  - local `.pyi` stubs for untyped libraries;
  - $5 spike budget;
  - a futility stop, a 6-round cap, and separate `error_model` / `error_infra` outcomes;
  - Synthea fallback allowed;
  - a correct offer must also cost ≤ oracle + 2% and flag every injected issue.

**Didn't work / dropped**
- **Ollama Cloud:** it lacks MiMo, Mistral Small 4 and DeepSeek-1017, so OpenRouter is used
  instead.
- **Models:**
  - Kimi-K3 is too expensive ($3/$15).
  - Mistral Small 4 is too weak (AA 9–11, τ³ 4.9%), so it was replaced by Qwen3.8-Flash.
  - The full GLM-5.3 cannot run locally (217 GB or more).
- **Local options:**
  - `qwen3:8b` has a 40K context in Ollama, which is too short;
  - Kaan's GTX 970 desktop is too weak for a 9B model;
  - `qwen3.5:9b` would take 12–22 h per run on the M2, so `qwen3.5:4b` was chosen.
- **pyyaml** has had no release in over 12 months, so config is TOML. scipy and scikit-learn
  were dropped as direct dependencies because they ship no type information.

**Stopped at:** Kaan said "plan moduna geç", then asked to compact first. Plan mode was not
entered, and `plan/personalized-health-financing.md` does not exist yet.

### 2026-10-16 — Feasibility report (now `medivade_fizibilite_raporu.pdf`)
**Did** A 4-page Turkish feasibility report built from `proposals/medivade_report.html`, with 3
rounds each of rubric and fact checks (a decoy report and a planted wrong fact), recorded in
`proposals/medivade_report_check.md`.
**Why** Kaan asked whether a Cherry-like patient-financing system fits the course project. The
answer was yes, as a non-lending research prototype on synthetic data.

### 2026-10-12 to 2026-10-15 — Proposal decks
**Did**
- `proje_onerileri.pdf` (20 general ideas) and `quant_project_ideas.pdf` (20 quant ideas, the
  lineup Kaan chose as (a)).
- `proposals/build_pdf.py` and `ideas.json` were restored to their originals, because Kaan said
  "eskilerine dokunma". The quant deck builds with `build_quant_pdf.py`.
