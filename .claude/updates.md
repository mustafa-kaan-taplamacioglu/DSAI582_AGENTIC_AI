# Updates — DSAI 582 Agentic AI (final project: Medivade)
_Where this project stands. CLAUDE.md holds how it works._

## Now
- **The final project is Medivade**: a multi-agent planner that makes personalised healthcare
  payment plans in Turkey. It is a research prototype on synthetic data, with no real lending.
- **The work-loop artifacts are all approved and committed:**
  - `intent/personalized-health-financing.md` (with A1), 2026-10-17;
  - `spec/personalized-health-financing.md`, 2026-10-17, amended 2026-10-18 by SA-1 to SA-7
    (`42b5939`);
  - `plan/personalized-health-financing.md`, 2026-10-18 (`398c82e`). It is the week-by-week
    source of truth: W1 starts 2026-10-19, W10 ends 2026-12-27, and W7 is the buffer.
- **W1 code (2026-10-18), all checks green (132 tests, mypy strict, ruff):**
  - done: uv skeleton (step 1); finance and domain types (step 2); `LLMClient` (step 3);
    CP-SAT solver gate, ~10 ms on the implant case (step 7); `engines.toml`,
    `budget.spike.toml`, `spikes/engines.py` (step 4, prep); `finance_apr` MCP server and the
    Pi proxy with token/Host/JSON checks (step 5, code); Turkish smoke scorer (step 8, scorer).
  - Pi 1.3.0 is installed in `tools/pi/` (approved 2026-10-18, `--ignore-scripts`);
    `spikes/pi_spike.py` passed a keyless dry run (Pi -> proxy -> MCP tool declared).
  - fact-check (step 6) in `data/rules/FACTCHECK.md` and literature search (step 9) in
    `paper/litsearch.md`, both committed; the finance code reproduces Regulation 29363 Ek-1
    to the kuruş, with KKDF and BSMV.
  - waiting: the engine, Pi and Turkish smoke runs need `.env` keys; `financing.toml` waits
    for Kaan's two rule decisions (see Open questions);
    Synthea (step 10) needs its install and disk; budget stage 1 (step 11) follows the spike.
- **Course timing:** the course is in week 3–4, and the week-14 demo is about 10 weeks away. Kaan
  works solo, at 24 h a week or more.
- **Disk:** 11 GB free on 2026-10-18 after `uv sync` (`.venv` is 810 MB); W1 needs 20–25 GB.
  Ollama, LendingClub and Synthea wait for the space.

## Next
- [ ] **Kaan's actions before W1** (from the plan's "Before W1" list):
  - free disk to 20–25 GB;
  - say yes to each remaining install: Ollama with `qwen3.5:4b`, the Synthea jar
    (`uv sync` and Pi 1.3.0 were approved and done on 2026-10-18);
  - put the three API keys in `.env`, with credit for the $5 spike; then run
    `uv run --env-file .env python spikes/engines.py <engine> ...`;
  - download LendingClub into `data/raw/` (Kaggle login);
  - ask the instructor the W1 questions, including the demo date;
  - pick a repo backup.
- [ ] **W1 steps 1–11 of the plan.** Steps 6 (rules fact-check) and 9 (literature search) run as
  background research agents from day 1.

## Open questions
- **Rules decisions for Kaan (FACTCHECK.md, notes B and D):**
  - the in-house maximum term, now that RG 33401 (15.10.2026) repealed the 12-month retail cap
    and no Ministry decision exists yet;
  - whether medicines on card instalments count as "sağlık ürünü" (9 months under BDDK 8198).
- **Proposed SA-8 (MOD-4), needs Kaan's yes:** the Pi invocation found in the W1 dry run differs
  from the spec. It adds `--exclude-tools list_mcp_resources,list_mcp_resource_templates,
  read_mcp_resource`, `--offline`, `--no-approve`, `--thinking off`, `--no-prompt-templates` and
  `--no-themes`, plus the env `PI_TELEMETRY=0`, `PI_OFFLINE=1`, `PI_SKIP_VERSION_CHECK=1` and a
  run-local `PI_CODING_AGENT_DIR`. `--system-prompt` takes text. The MOD-4 test compares tool lists
  after stripping the `mcp__medivade__` prefix.
- **For the instructor (Kaan asks in W1):** is a self-built task set acceptable; is a
  re-implemented Hao baseline acceptable; is the design shift from the feasibility report
  acceptable; what is the IEEE page limit; what is the demo date?
- **Budget per account** (Anthropic, OpenAI, OpenRouter; RunPod only if the M2 is too slow),
  approved in two stages: dev runs and the paraphrase after W1; the scored runs at `prompts-v1`.
  The total estimate is about $35–50.
- **Repo backup:** there is no remote and no backup. An external disk keeps the code local; a
  private remote sends it off the machine and needs Kaan's yes.
- **A second Claude session in its own worktree** for prompt-free code in W2–W4: Kaan decides at
  the end of W1.
- **Clinical modifiers:** are they plausible? Kaan, by W2.
- **About 30 blind requests from classmates:** Kaan, by W3.
- **Factual mentions of Cherry Technologies:** they are kept as US-market references in the old
  report and its check. Kaan may still ask to remove them.

## Maybe for CLAUDE.md
- **Project checks (ENG-2):** `uv run pytest`, `uv run mypy --strict src tests`,
  `uv run ruff check .`. Proxy for Pi: `MEDIVADE_PROXY_TOKEN=<32+ chars> uv run medivade proxy
  --budget budget.spike.toml --trace <file>`.
- **Build commands for the existing decks:**
  - `python3 proposals/build_pdf.py` → `proje_onerileri.pdf`;
  - `python3 proposals/build_quant_pdf.py` → `quant_project_ideas.pdf`;
  - `python3 proposals/build_medivade_report.py` → `medivade_fizibilite_raporu.pdf`.
- **After W1 setup, the spec's commands:** `uv run pytest`, `uv run mypy --strict src tests`,
  `uv run ruff check .`, and the CLI `medivade`.

---

## Log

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
