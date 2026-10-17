# Updates — DSAI 582 Agentic AI (final project: Medivade)
_Where this project stands. CLAUDE.md holds how it works._

## Now
- **The final project is Medivade**: a multi-agent planner that makes personalised healthcare
  payment plans in Turkey. It is a research prototype on synthetic data, with no real lending.
- **Approved and committed 2026-10-17:**
  - `intent/personalized-health-financing.md` (with amendment A1);
  - `spec/personalized-health-financing.md`.
- **No code yet.**
- **Course timing:** the course is in week 3–4. The week-14 demo is about 10 weeks away. Kaan
  works solo, at 24 h a week or more.
- **Blocker for W1:** the M2 MacBook Air had only 3.2 GB of free disk on 2026-10-17. W1 needs at
  least 20–25 GB (spec D6).

## Next
- [ ] **Plan stage.** Enter plan mode and write `plan/personalized-health-financing.md` from the
  spec, using the sdlc-artifacts template: Files that change · Order of work (W1–W10) · Risks ·
  Proof per requirement.
  - Order of work: S before P (D3). `freeze-v1` at the end of W3; `prompts-v1` and the caps at
    the end of W5.
  - Kaan asked for this ("plan moduna geç") just before compacting.
- [ ] **Kaan frees at least 20–25 GB of disk** before the W1 installs. Claude may list the
  largest folders, read-only.
- [ ] **W1, after the plan is approved:**
  - Fact-check every rules parameter against primary text into `data/rules/FACTCHECK.md`. Open
    points: whether BDDK 11152 binds finance companies, the card cap for health services (9 or
    12), medicines on card instalments, KKDF/BSMV in the YMO.
  - A recorded literature search for the research gap.
  - **Spikes:**
    - CP-SAT gate: under 1 s;
    - Hao on 3 hand-made tasks;
    - cost per call for each engine;
    - Pi through the LLM proxy on all 7 engines;
    - whether thinking turns off for MiMo, Qwen3.8-Flash and DeepSeek;
    - the Turkish smoke test on 3–5 hand-written items.
  - **Installs, each with Kaan's yes:** the uv project, Ollama with `qwen3.5:4b`, Pi 1.3.0.
  - `budget.spike.toml` with a $5 ceiling.

## Open questions
- **For the instructor (Kaan asks in W1):** is a self-built task set acceptable; is a
  re-implemented Hao baseline acceptable; is the design shift from the feasibility report
  acceptable; what is the IEEE page limit?
- **Budget per account** (Anthropic, OpenAI, OpenRouter; RunPod only if the M2 is too slow):
  Kaan approves after the W1 measurement. The total estimate is about $35–50.
- **Clinical modifiers:** are they plausible? Kaan, by W2.
- **About 30 blind requests from classmates:** Kaan, by W3.
- **Factual mentions of Cherry Technologies:** they are kept as US-market references in the old
  report and its check. Kaan may still ask to remove them.

## Maybe for CLAUDE.md
- **Build commands for the existing decks:**
  - `python3 proposals/build_pdf.py` → `proje_onerileri.pdf`;
  - `python3 proposals/build_quant_pdf.py` → `quant_project_ideas.pdf`;
  - `python3 proposals/build_medivade_report.py` → `medivade_fizibilite_raporu.pdf`.
- **After W1 setup, the spec's commands:** `uv run pytest`, `uv run mypy --strict src tests`,
  `uv run ruff check .`, and the CLI `medivade`.

---

## Log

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
