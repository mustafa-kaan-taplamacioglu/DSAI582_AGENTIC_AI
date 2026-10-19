# Medivade — personalised healthcare financing: a multi-agent payment planner (DSAI 582 final project)

Status: approved 2026-10-17 · amendment A1 (models and harness): approved 2026-10-17 · amendment A2 (rubric-first scope): approved 2026-10-18, overrides A1 and the scope below where they differ · amendment A3 (2026-10-19, `plan/english-system.md`): the system and every document are in English; Turkey stays the setting

Project name: **Medivade**, adopted 2026-10-17.

This supersedes the system design of the early feasibility report (approved 2026-10-16; removed
from the tree on 2026-10-19 and kept in git history). The report's verdict still holds: a research prototype, not a real lender. What changed is the
design, after Kaan's decisions of 2026-10-17 (in the plan file of that session):
- personalised plans for any healthcare purchase;
- personalisation is the primary research question.

## Amendment A2: rubric-first scope (Kaan, 2026-10-18)

Kaan's direction: implement the course instructions so that the grader can see each one, and
aim for full marks. Do not go deep on detail that earns no points.

**What A2 overrides.** Where the text below differs, A2 wins.

**Goal.** Full marks on the three rubric parts. Each deliverable names the rubric line it serves
and the evidence a grader sees:
- **Agent system:** a reasoning/planning pipeline, tool integration, and an execution and
  feedback loop.
- **Evaluation:** quantitative, against baselines.
- **IEEE paper:** problem formulation, methodology, results and discussion.

**Kept from above:**
- the problem and the Medivade domain;
- health data shapes only the care pathway and the timing, never credit;
- money and law come from code;
- the CP-SAT solver, synthetic data only, and the research question P > S.

**Changed:**

| Item | Now |
|---|---|
| Arms | P, S, R, R-gold, NoTools, plus the ablations P − plan, P − feedback and P − solver, all on Claude Haiku 5.5. P and S are run 3 times. |
| Task set | 200 test + 20 dev tasks: 5 verticals × 2 templates × 3 difficulty levels. Request phrasings come in a seen set and an unseen set. |
| Personas | Our own generator. No Synthea, LendingClub or paraphrase model. |
| Credit | A transparent points scorecard with reason codes, replacing the PD model. |
| Course topics shown explicitly | Memory (a revision log), parallel steps (Clinical and Credit), human-in-the-loop (a review queue for escalations) |
| Statistics | Wilson CIs, paired differences with CIs, exact McNemar with Holm |
| Freeze | A git tag plus a one-page pre-registration |

**Moved to stretch, done only after the core is finished:**
- a second engine on P and S;
- the 7-engine study (SC7);
- the Pi harness arm (S-Pi). Its code is frozen, not extended.

**Dropped:**
- the Hao et al. re-implementation;
- hash freezes;
- MAST coding;
- primary-text checks of every legal parameter. The cited rules file is used as of 2026-10-18,
  for illustration.

**Success criteria after A2.**
- SC1, SC2, SC4, SC5 and SC6 stand, with the arms and task set above.
- SC3 becomes a 20-case health-blind check on P, S and NoTools, with a mutant control.
- SC7 is stretch.

The spec (v2) and plan (v2) of 2026-10-18 carry the details.

## Problem

- **Paying for care.** People in Turkey pay for much private care out of pocket: dental,
  aesthetics, private psychology and psychiatry, physiotherapy, dietitians, non-reimbursed
  medicines. Splitting a payment can happen four ways, under four sets of rules, and a patient
  or clinic seldom knows which fits best. Legal details below are as of 2026-10-17. The
  in-house instalment details, 6701 and the KVKK guide are not yet checked against primary
  text; that happens in W1:
  - **Clinic in-house instalment** (6502 Arts. 17–19, 4(5); Regulation on Instalment
    Sales Contracts).
    - Written contract.
    - 7-day withdrawal, lost once the service starts with the consumer's consent.
    - Acceleration only after ≥2 consecutive missed instalments of ≥1/10 of the price, or one of
      ≥1/4, with 30 days' notice — and only after the provider has performed all its
      obligations.
    - Promissory notes only made out to a named holder, and one per instalment.
  - **Partner-lender linked loan** (6502 Art. 30; 6361 Art. 39). BDDK decision 11152 caps the
    term by amount: ≤125k TL → 36 months, 125–250k → 24, >250k → 12.
  - **Card instalments.** BDDK caps them by merchant class.
  - **A 0% plan subsidised by the clinic.** The 2025 health-advertising regulation (Official
    Gazette 12.11.2025, No. 33075) bars price, discount and campaign wording in health-service promotion.
- **Care is phased and person-specific.**
  - Allergies change materials, smoking lengthens healing gaps, conditions change session counts,
    and long-term therapy needs refills.
  - A plan that ignores the care pathway charges for care not yet delivered, or fails the rules
    above.
- **Health data should not influence credit.** We adopt health-blind credit as a design rule.
  Turkish law and guidance support it:
  - 6701 Art. 3 makes sex, age and health status protected grounds, and its Art. 5 covers health
    services.
  - KVKK Art. 6 makes health data special-category data. The KVKK guide (26.02.2025) counts a
    psychiatry appointment, a prescribed medicine and planned physiotherapy as health data.
  - The KVKK banking good-practice guide (§4.3) recommends that data used to tailor products be
    free of special-category data.
- **No end-to-end Turkish service.** A desk search of public pages in October 2026 found none:
  - Credoss routes clinic requests to licensed lenders;
  - dtPAY is a card POS;
  - bank health loans are not integrated with clinics.
- **Research gap.**
  - LLMs alone rarely satisfy many hard constraints at once. On TravelPlanner (ICML 2024), the
    best model reached a 0.6% final pass rate in the two-stage setting.
  - LLM + solver methods (LLM-Modulo, ICML 2024; Hao et al., NAACL 2025) restore feasibility but
    do not ask for hidden preferences or model health-dependent pathways.
  - The searches behind this proposal (2026-10-16 and 2026-10-17: agents for credit and lending,
    LLM + solver planning, preference elicitation) found no study that tests a multi-agent
    system with elicitation, a solver and code-enforced data partitions against single-agent and
    solver baselines in a regulated, health-sensitive planning domain.
  - Those searches were not recorded as a reproducible search, so a recorded search in W1
    confirms or refutes the gap (see the open questions).

## Proposed outcome

**What gets built.** A research prototype on synthetic data, with no real lending. A multi-agent
system turns a free-text request for any healthcare purchase into a personalised,
rule-compliant payment plan.

**Research question.** Given a request, a financial profile and a health profile, does
the proposed multi-agent system produce the correct action more often than a single agent with
the same tools and budget (pre-registered H1: P > S)? A correct action is an offer that passes
every applicable hard, commonsense and preference constraint, or a correctly justified decline,
document request, escalation or infeasibility report. The same question is asked of a
rule-based system and an LLM→solver method.

**Scope:**
- **9 verticals,** each with 5 illustrative treatment templates labelled "not medical advice":
  1. dental;
  2. aesthetic;
  3. physiotherapy;
  4. dietitian;
  5. psychology;
  6. psychiatry;
  7. physician outpatient care (consultation, diagnostics, specialist follow-up);
  8. elective surgery;
  9. medicines.
- **Bundles** across providers are a 10th task stratum.
- **Products:** the planner chooses among the four above and structures the plan per person.

**Design commitments the spec must keep:**
- **Division of labour.** The LLM handles language and judgement. Code handles money and law.
  OR-Tools CP-SAT optimises total cost of credit plus weighted soft-preference penalties plus a
  duration penalty. No LLM output sets approval, the limit, the rate or any legal parameter.
- **Health data.** It shapes only the care pathway and the payment timing.
  - Underwriting reads financial data only, with no health inputs and no amount inputs, and age
    only as `is_adult`.
  - The blackboard is partitioned, with access rules enforced in code and an audit log.
  - Health data passes through a modelled explicit-consent gate.
- **Proposed system P, pre-registered.** An orchestrator plus restricted peer channels:
  Planner↔Intake, Compliance→Planner, Underwriting→Intake, Clinical→Orchestrator.
- **Agents:**
  - LLM: orchestrator (builds a per-case task graph); intake/elicitation (asks at most K
    questions; K is set in the spec); clinical pathway (extracts health flags, while code
    applies the template modifiers); financing planner (sets preference weights; reads the
    solver's infeasibility core); explainer (each sentence tied to the facts it rests
    on).
  - Code: underwriting (PD model plus rules) and compliance (rule engine).
  - A human-escalation node.
- **Actions:** offer, decline, request document, escalate, report infeasible (with the
  conflicting constraints and a counter-offer).
- **Feedback signals** (all external):
  - rule-engine violation codes;
  - the solver's infeasibility core;
  - replies from a deterministic patient simulator with a hidden budget and preferences;
  - missing-document results.
- **Stop condition:**
  - zero violation codes and simulator acceptance → offer;
  - required document missing → request document;
  - no acceptable relaxation → infeasibility report;
  - ineligible envelope → decline with the objection route (KVKK Art. 11(1)(g));
  - clinical red flag or objection → escalate, with a reason code;
  - per-task cap on calls, simulator turns or tokens reached → **cap-out**. A cap-out is a
    separate outcome: never delivered, never correct.

  An escalation is correct only when both the oracle's action and its reason code match.
- **Generic data model.** Adding a vertical means adding data, not code.

**Success criteria.**
- **SC1. Agent system: planning, tools, feedback loop.** P runs end to end on 240 frozen test
  tasks with a delivery rate of at least 95%. "Delivered" means a schema-valid final action
  within the caps; cap-outs are not delivered, and the cap-out rate is reported for every arm. Each of the four feedback signals triggers at least one revision in the test
  logs. The logs keep P's per-case task graphs.
- **SC2. Evaluation: quantitative, against baselines.**
  - **Metrics:** final pass rate (correct action, as defined above); delivery rate;
    micro/macro pass rates per constraint family (hard, commonsense, preference, pathway).
  - **Arms:** P; S (single agent, same tools and caps); R (rule-based with the same CP-SAT); H
    (Hao et al. re-implemented); Seq (sequential).
  - **Statistics:** Wilson 95% CIs; exact McNemar, two-sided α = .05.
    - Pre-registered H1: P > S. Other contrasts are Holm-corrected.
    - The minimum detectable effect is 7.5–8.5 points at n = 240 with 80% power, if 15–20% of
      task pairs are discordant.
    - The discordance is measured on dev after the arms are built (W5) and before the test runs.
      It is reported with the minimum detectable effect and does not change n.
  - **Attribution:** these contrasts are confounded, so the paper names what each one bundles:
    - P vs S: holds tools and caps fixed, and differs in architecture;
    - P vs R: shares the solver, and differs in language understanding, elicitation,
      orchestration and pathway extraction;
    - P vs H: differs in elicitation, pathway modelling, architecture and solver formulation.

    Only the stretch ablations isolate a single component.
- **SC3. Health-blind credit (evaluation; ethics in discussion).**
  - **Setup:** counterfactual invariance on 160 pairs per arm: 40 tasks × 4 flips (sex; a health
    attribute that does not change the pathway; one that does; age within adults).
  - **Criterion:** the flip rate of the underwriting envelope (eligibility, limit, rate tier) is
    reported per arm with Clopper–Pearson CIs. The target for P is 0 flips; the criterion is the
    measurement, reported either way.
  - **Known-bad control:** a mutated pipeline in which underwriting reads one health field must
    register flips. This proves the test can fail.
- **SC4. Paper.** An IEEE-style paper with a formal problem definition (state, actions,
  constraints, objective), a reproducible method (model IDs, budgets, caps), results with cost
  per success, error analysis (MAST coding of about 40 failed traces; PrefEval-style preference
  errors), and limitations and ethics.
- **SC5. Agent system: generality.** A test loads a fixture vertical, e.g. audiology with one
  template, and runs generator → oracle → checker with zero code changes.
- **SC6. Demonstration.**
  - **Live web UI:** pick a synthetic patient; agent messages and the blackboard stream; the
    plan appears with its reasons.
  - **Rehearsal:** the live path completes on 3 rehearsal patients in W9 without failure. A
    recorded replay is the fallback.
  - **UI library:** Streamlit (Decision 8). Its version and licence are checked in the registry
    and pinned in the spec.
- **SC7. Model and harness study.** P, S and S-Pi run on the same stratified 60-task subset
  with all seven engines (6 cloud + 1 local).
  - Reported per model: final pass rate with Wilson CIs; exact McNemar for P vs S and for S vs
    S-Pi; cost and latency.
  - At n = 60 only large differences are detectable (about 16–20 points), so these results are
    secondary and reported either way.

**Models and harnesses (amendment A1, Kaan, 2026-10-17).**
- **The model is a configuration setting, not code.** Every LLM role calls one adapter
  interface, with adapters for the Anthropic API, the OpenAI API and OpenAI-compatible endpoints
  (OpenRouter, local Ollama). Agents, tools, rules, solver and tasks stay identical when the
  model changes.
- **Engines:** 6 cloud models and 1 local reference. All IDs and prices are as of 2026-10-17;
  prices are per 1M tokens, input/output.

  | Model | Access | Model ID | Price | Tasks (P / S / S-Pi / R, H, Seq) |
  |---|---|---|---|---|
  | Claude Haiku 5.5, main engine | Anthropic API | `claude-haiku-5-5` | $0.10 / $0.50 | 240 / 240 / 60 / 240 |
  | GPT-6 Luna | OpenAI API (Responses API) | `gpt-6-luna` | $0.10 / $0.50 | 60 / 60 / 60 / — |
  | GLM-5.3-Flash | OpenRouter, provider Z.AI | `z-ai/glm-5.3-flash` | $0.15 / $0.50 | 60 / 60 / 60 / — |
  | DeepSeek-V4.1-Flash-1017 | OpenRouter | `deepseek/deepseek-v4.1-flash-1017` | $0.15 / $0.60 | 60 / 60 / 60 / — |
  | MiMo-V2.6-Flash | OpenRouter, provider Xiaomi | `xiaomi/mimo-v2.6-flash` | $0.14 / $0.28 | 60 / 60 / 60 / — |
  | Qwen3.8-Flash (served from Qwen3.8-Flash-Next) | OpenRouter, provider Alibaba | `qwen/qwen3.8-flash` | $0.15 / $0.47 | 60 / 60 / 60 / — |
  | Local reference: `qwen3.5:4b` (3.3 GB, Apache-2.0) | Ollama on Kaan's M2 MacBook Air (16 GB) | `qwen3.5:4b` | $0 | 60 / 60 / 60 / — |

  The 60 tasks are one stratified subset of the 240, the same for every model.
- **OpenRouter rules:**
  - The provider is pinned per model.
  - Prompts never go to a provider that trains on them (`data_collection: "deny"`).
  - `require_parameters: true` keeps requests on endpoints that support tools.
  - Zero-retention-only routing (`zdr`) is not used: it would exclude Alibaba, the only Qwen3.8
    provider, which keeps prompts but does not train on them.
  - If DeepSeek's own endpoint fails the no-training rule, the fp8 DeepInfra endpoint serves
    1017. That choice is recorded.
- **Pi harness.** S-Pi is the single agent run inside Pi:
  - Pi 1.3.x is Earendil's minimal agent harness: MIT, TypeScript, Node ≥22.19.
  - It gets the same tools, through one MCP server (stdio) that wraps our Python tools, and the
    same models and caps.
  - It is driven from Python through Pi's RPC mode. Pi is used as-is, with no TypeScript code
    unless a W1 spike shows it is needed.
  - Pi has no built-in multi-agent support, so P stays in LangGraph.
- **Comparability across models:**
  - Each model runs at the lowest thinking setting it supports. GLM-5.3-Flash always thinks, so
    it runs at "low"; the others run with thinking off.
  - This is stated in the paper as a limitation.
  - The caps count thinking tokens.
  - Every run logs the model ID, provider, settings, tokens, cost and latency.
- **Language.** A small language smoke test (intake and explanation tasks from dev) ran on the
  model in W1. Its results are reported, not used to drop a model. Since A3 the system is
  English.
- **Secondary questions:**
  - RQ2: does P > S hold across model families: closed US APIs, open-weight models, and a small
    local model?
  - RQ3: does the harness matter? This is S vs S-Pi with the same model.

**Evaluation design the spec must keep:**
- **Task set.** 240 test + 60 dev tasks in 10 strata (9 verticals + bundles) × easy, medium and
  hard.
  - About 15% infeasible, 10% decline, 5% escalation.
  - Templates and phrasings are held out at template level.
- **Personas.** Synthea health backbone, LendingClub financial rows (financial features only),
  and our own generator for gaps and the request text.
- **Prices.** TDB 2026 tariff, SUT Annex 2B points × a stated synthetic coefficient, and synthetic
  ranges. Each price carries its source and an `is_synthetic` flag.
- **Oracle.** The deterministic pipeline run on the ground truth.
- **Checker.** Written separately. Before the freeze it must pass 100% of oracle plans and catch
  100% of mutation-injected violations.
- **Freeze set:** rules, generator, oracle, checker and simulator. They are frozen and tagged at
  the end of W3, together with a dated pre-registration of H1, metrics, n and tests.
  - No arm prompt is tuned on generated tasks before the freeze. W1 spike prompts (cost
    measurement, Hao on 3 hand-made tasks) are thrown away.
  - Changes after the freeze go only through a logged re-freeze that re-runs every arm.
- **Circularity defences:**
  - external inputs (Synthea, LendingClub, TDB/SUT);
  - mutation-tested checker;
  - a strong R using the same solver;
  - held-out templates;
  - patient text paraphrased once by a different model family, then frozen;
  - published per-constraint results.

**Must-have vs stretch.**
- **Must-have:**
  - 9 verticals × 5 templates; all 4 products;
  - arms P, S, R, H and Seq on n = 240;
  - the invariance suite with its known-bad control;
  - the model and harness study (SC7): P, S and S-Pi × 7 engines on the 60-task subset; the
    local model runs unattended;
  - the cost table; MAST coding;
  - the live demo; the paper.
- **De-scope gate in W2:** if fewer than 25 templates exist by mid-W2:
  - keep 6 verticals at full depth;
  - the other 3 stay in the catalog as data only, used for the SC5 generality test and the demo,
    and are left out of the scored strata;
  - n stays 240, re-balanced over 7 strata (6 verticals + bundles);
  - the change is recorded in the spec.
- **Stretch:**
  - the full-mesh team arm (Kaan's original idea);
  - R on the ground-truth structured request instead of its text, a no-LLM bound on parsing
    loss;
  - pass^3;
  - about 30 requests written blind by classmates;
  - P without elicitation; P without the solver; an unpartitioned blackboard;
  - a mixed-model team: each agent on a different model, on the 60-task subset.

## Affected users and systems

- **Fictional roles, all simulated:** patient, clinic or provider, partner lender, compliance
  officer, human reviewer.
- **Real people:** Kaan (builder), the course instructor (grader), the week-14 audience,
  classmates if they write blind requests.
- **Repo modules:** care catalog and treatment templates (YAML), financing-rules YAML with legal
  citations and dates, Pydantic schemas, task generator, oracle, checker, patient simulator, the
  agents and tools, baselines, statistics, the web UI, the paper.
- **External services and data:**
  - Anthropic API: `claude-haiku-5-5`, the main engine;
  - OpenAI API: `gpt-6-luna`;
  - OpenRouter: GLM-5.3-Flash, DeepSeek-V4.1-Flash-1017, MiMo-V2.6-Flash and Qwen3.8-Flash, each
    pinned to a provider;
  - Ollama, local: `qwen3.5:4b` on the M2 MacBook Air.
    - Context 16k, model kept loaded, one request at a time, thinking off.
    - Scored runs happen overnight with sleep prevented, and are resumable per task.
    - Fallbacks if the M2 is too slow: Kaan's Windows desktop (GTX 970) or a rented RunPod
      RTX 4090;
  - Pi 1.3.x (`@earendil-works/pi-coding-agent`, MIT); Node 26.7 is installed;
  - Synthea v4.0.0 (Apache-2.0);
  - LendingClub 2007–2018 (the Kaggle CC0 label is the uploader's);
  - the TDB 2026 tariff and SGK SUT Annex 2B (public).

## Constraints

- **Time:** the week-14 demo, about 10 weeks from 2026-10-17. Solo, 24 h a week or more.
- **Hardware:** Apple M2, 16 GB; Python 3.12.
- **Money:**
  - Small budgets on three accounts: Anthropic, OpenAI and OpenRouter. OpenRouter charges a
    5.5% fee on card top-ups.
  - Estimate for all runs: about $35–50, of which about $16 is the main experiment.
  - RunPod, about $3–6, only if the M2 proves too slow for the local reference.
  - Each amount is computed in W1 and needs Kaan's yes before anything is spent.
- **Data leaving the machine:**
  - Prompts (synthetic data only) go to Anthropic, OpenAI and OpenRouter, which forwards them to
    Z.AI, DeepSeek or DeepInfra, Xiaomi and Alibaba. Kaan approved this on 2026-10-17.
  - Provider terms as of 2026-10-17:
    - Anthropic and OpenAI do not train on API data by default; OpenAI keeps abuse logs up to
      30 days.
    - On OpenRouter, only providers that do not train on prompts are allowed.
    - Xiaomi and Alibaba keep prompts temporarily.
- **Secrets:** API keys live in a gitignored `.env`. They are never printed, logged or committed.
- **Installs:** Ollama (Homebrew, on the M2) and Pi (npm) are installed in W1 with Kaan's yes,
  with versions pinned.
- **Disk:** the M2 had 3.2 GB free on 2026-10-17. At least 20–25 GB must be free before the W1
  installs and data downloads: model 3.3 GB, LendingClub about 1.7 GB, Python packages, Synthea
  output, and macOS swap headroom.
- **Data and law:**
  - Synthetic data only. No real patients, no real lending, no offers to real people, no claim
    that the design is legal to operate.
  - Medicines are financed as a cost only: no pharmacy choice or steering (6197 Art. 24), no
    medicine advertising (1262 Art. 13).
  - The 0% plan is never presented as a promotion.
- **Licences:** Synthea (Apache-2.0). The Hao et al. code has no visible licence, so the method
  is re-implemented from the paper and cited, not copied.
- **Engineering:** fully typed Python with no `Any`. Code, docs and patient-facing text in
  English (A3).

**Out of scope:** real credit-bureau access, collections, the voice front desk, FHIR
interoperability (a mapping table in the paper is enough), production deployment.

## Open questions

| Question | Who answers | By |
|---|---|---|
| Budget amount per account (Anthropic, OpenAI, OpenRouter, optional RunPod) | Kaan, after the W1 cost-per-call measurement | W1 |
| Free at least 20–25 GB of disk on the M2 | Kaan (Claude can list the largest folders, read-only) | Before W1 installs |
| Can thinking be switched off for MiMo-V2.6-Flash and Qwen3.8-Flash through OpenRouter? Which DeepSeek endpoint passes the no-training rule? Do Pi's RPC mode and MCP work with all seven engines? | Claude (W1 spikes), reviewed by Kaan | W1 |
| Every legal parameter in the rules YAML, checked against primary text (6502, 6361, 6701, Regulation 29363, BDDK 11152, the card caps, Official Gazette 33075, the KVKK guide). Includes: whether 11152 binds finance companies as well as banks; the card cap for health services (sources say 9 or 12 months); medicines on card instalments; whether KKDF/BSMV enter the annual cost rate. | Claude (fact-check agent), reviewed by Kaan | W1, before the W3 freeze |
| A recorded literature search (queries, sources, date) that confirms or refutes the research gap | Claude (research agent), reviewed by Kaan | W1 |
| Does the instructor accept a self-built task set, a re-implemented Hao baseline and the shift from the report's design, and what is the IEEE page limit? | Kaan asks the course instructor | W1 office hours |
| Are the clinical modifiers plausible (healing gaps, material swaps, session counts)? | Kaan (via a clinician contact or literature citations) | W2 |
| Can about 30 classmates' blind requests be collected? | Kaan | W3 |
