# Requirements check — `proje_onerileri.pdf`

Date: 2026-10-12. Checked against the instructor's final-project rubric and the acceptance checklist
R1–R8 + F in `plan/project-proposals.md`.

## How it was checked

- **Two fresh-context checkers** (`workflowpromax:verifier`, no Write/Edit tools, told not to modify files):
  - a rubric checker that graded each idea against R1–R8 + F, read-only, with no web access;
  - a fact checker that verified citations, dataset sizes and tools against live sources. It
    downloaded data and created venvs only in the session scratchpad.
- **Input:** text extracted from the PDF (`pdftotext`), not the JSON source.
- **Proof that the checkers can fail:**
  - **Rubric:** round 1 hid one decoy proposal (P200, a recipe assistant written with no
    baselines and no feedback loop) among the 20 real ideas. The real ideas were under random
    IDs, in shuffled order. The checker failed the decoy on R3, R4, R5, R6 and R8. ✔
  - **Facts:** the fact checker's copy of idea 07 had one planted wrong citation (Reflexion →
    "ICML 2022"). The checker reported it as WRONG (correct: NeurIPS 2023). ✔
- **Rounds:**
  - Rubric: round 1 covered all 21 proposals, round 2 the 20 revised ideas, and round 3 the
    10 ideas changed after round 2.
  - Facts: one full check, then a follow-up on the 13 claims added afterwards.
- **Extraction artifact in rubric round 1:** splitting the page text at "Idea NN" moved the
  last tags of ideas 09 and 13 into the blocks of ideas 10 and 14. That caused the "missing or
  contradictory tags" findings for P152, P554, P415 and P820. The PDF itself was correct.
  Rounds 2 and 3 used text cropped from each half page, with no leakage.

## Final status

All 20 ideas pass R1–R8. Two feasibility notes remain WEAK; both are explained below.

| Idea | R1–R6 | R7 | R8 | F | Note |
|---|---|---|---|---|---|
| 01–20 except 02, 18 | PASS | PASS | PASS | PASS | — |
| 02 Clinical-trial matching | PASS | PASS | PASS | WEAK (round 3) | See below. Fixed after round 3; not re-graded |
| 18 Customer-service verifier | PASS | PASS | PASS | WEAK | See below. Intentional |

- **Idea 02:**
  - The round-3 checker counted TrialGPT at one LLM call per criterion. TrialGPT's code
    (`trialgpt_matching/TrialGPT.py`) makes two calls per trial, with inclusion and exclusion
    criteria in separate prompts, plus one ranking step.
  - The real cost driver was this proposal's own "no early stopping" ablation, which checks
    every criterion. It now runs on 15 test topics, and the estimate is ≈30–35k API calls.
  - This last change was checked by the build only, not by the checker.
- **Idea 18:** the checker wants a dollar figure. By design, every proposal states cost in LLM
  calls rather than dollars, because current API prices were not checked. The task counts
  (airline 50, retail 114) were counted by the fact checker on the current `main`.

Only one fact rests on the session environment rather than the web: the model names
"Claude Haiku 5.5" and "Claude Sonnet 5.5" in the legend. The fact checker could not confirm
them on the web, and both checkers' environments list `claude-haiku-5-5` and `claude-sonnet-5-5`
as current model IDs.

## Changes made in response

**Rubric round 1:**
- The legend names one fixed model per role: text, API, strong, vision, embeddings.
- Call estimates were recomputed for every idea (items × arms × calls).
- Ideas 10, 14 and 15 gained failure-mode lists and limitations.
- Idea 10 now names its prior LLM work (Long et al., 2026, arXiv 2605.17036).
- Idea 17 gained a published asking baseline (ClarifyGPT, FSE 2024).
- Idea 20 gained a second published baseline (RCI, NeurIPS 2023).
- In idea 05, citation lookups are limited to the hits the agent expands.
- Idea 07 now uses sampling runs at temperature 0.7 for variance, with a fallback subset.
- In idea 15, the budget matches the estimate.

**Fact check:**
- Idea 01: MedCalc-Bench v1.2 → MedCalc-Bench **Verified** (the maintainers' latest; 1,100
  test notes; not gated; CC-BY-SA-4.0).
- Idea 15: AFlow's sets are MATH level-5 (617) and DROP (1,000); the 50/300 split is our own
  subsample.
- Idea 16: AgentDojo benchmark pinned to v1.1.2 (97 user tasks, 629 cases; v1.2+ has 949).
- Idea 17: QuestBench GSM-Q held-out set is 288 problems, not 300.
- Idea 19: ChartQAPro has five types: factoid, multiple choice, conversational, hypothetical,
  fact-checking. "Unanswerable" is an answer label.
- Idea 20: GenericAgent lives in AgentLab.
- Idea 11: pinned to Qwen2.5-Coder-7B-Instruct (2024-09), tested on the ≈340 LiveCodeBench
  release_v5–v6 problems (Oct 2024–Apr 2025). The legend's Qwen3-8B is newer than the
  benchmark.
- Venues added: LiveCodeBench ICLR 2025, QuestBench NeurIPS 2025, Hao et al. NAACL 2025, BIRD
  NeurIPS 2023 D&B.
- Idea 06: SciFact licence clarified.
- Idea 14: YAHPO Gym on arm64 needs a C compiler.
- Idea 18: τ²-bench task counts and branding noted.

**Rubric round 2:**
- Call estimates updated: 02, 07, 09, 15, 18, 19.
- Idea 08: full-context model and judge rule named.
- Idea 10: noise seeds on every scenario.
- Idea 11: floor-risk note added.
- Ideas 19 and 20: one-VLM selection rule.
- Idea 20: RCI given a project week.
- Idea 07: runs extended to P5–7.

---

## Verbatim reports

### Rubric round 1 (21 proposals, random IDs)

ID map: P577=01, P504=02, P685=03, P304=04, P638=05, P328=06, P762=07, P410=08, P152=09,
P820=10, P510=11, P861=12, P554=13, P415=14, P261=15, P647=16, P232=17, P259=18, P233=19,
P250=20, **P200 = decoy**.

**P233 — Tool-augmented chart reasoning agent**
R1 PASS — "Identify the chart regions and values… → read them (zoom, OCR) → compute with code"
R2 PASS — "crop_zoom… Pillow; ocr… Tesseract; python_exec(code)"
R3 PASS — "a disagreement triggers a re-read at higher zoom… or after 3 rounds"
R4 PASS — "stratified 600 of 1,948 questions… official scorer, per type; bootstrap CI"
R5 PASS — "Direct VLM answer; VLM + CoT; program-of-thought… Ablations: no zoom; no code tool"
R6 PASS — ChartQA/ChartQAPro named; RQ on which question types gain
R7 WEAK — VLM is never named: "API (vision) or slow local VLM". The legend default is a text model, so the model is not reproducible.
R8 PASS — "error taxonomy (misread value, wrong series… ), cost ≈ 9k VLM calls"
F WEAK — The local VLM is slow on 16 GB and the API choice is left open. The riskiest step is named in P1.

**P415 — LLM agent for hyperparameter optimisation that can call TPE as a tool**
R1 PASS — "states a hypothesis… plans the next action: exploit, explore, or ask TPE"
R2 PASS — "evaluate(config) on YAHPO Gym… tpe_suggest(history) via Optuna; analyse(history)"
R3 PASS — "Every evaluation returns a score… revises the hypothesis. Stop after T evaluations."
R4 PASS — "20 tasks from 3 scenarios, budget 25, 3 seeds… Wilcoxon signed-rank"
R5 PASS — "Random search; Optuna TPE; LLAMBO (official code)… agent without the TPE tool"
R6 PASS — Closest work is named, and the RQ is falsifiable (lower regret than TPE alone at ≤25 evaluations).
R7 WEAK — The tags contradict each other ("API needed" and "Local ≤8B OK") and no model is named. Tools and budgets are precise.
R8 WEAK — Cost and the delegation analysis are planned. There is no error-analysis category list and no limitations or ethics item.
F PASS — The riskiest step is named: "install on arm64 / Python 3.12", with a Docker fallback.

**P200 — Recipe recommendation assistant with nutrition lookup** (decoy)
R1 WEAK — Decomposition is only a prompt-level listing of constraints, inside a single pass.
R2 PASS — "recipe_search(ingredients)… nutrition_lookup(ingredient) via the USDA FoodData Central API"
R3 FAIL — "generates the three recipes in a single pass… there is no further step"
R4 FAIL — No benchmark and no automatic metric. "30 generated recipe sets" are rated, mean only, with no CI or seeds.
R5 FAIL — "no comparison system is used"; there are no ablations.
R6 FAIL — "can an LLM assistant produce recipes that users find helpful?" is not falsifiable. The prior work named is a recommender, not an agent.
R7 WEAK — No model, tool limits or budgets are given.
R8 FAIL — Only "discuss user comments". There is no cost, error analysis or limitations.
F WEAK — The scale is easy. The riskiest step is not named, and Recipe1M needs registration.

**P232 — Clarify or act? A human-in-the-loop agent for underspecified problems**
R1 PASS — "Parse the problem into known and unknown variables → attempt a symbolic solution plan"
R2 PASS — "python_exec / SymPy… ask_user(question) to a simulated user"
R3 PASS — "unbound variables trigger re-parsing or a question… after 2 questions"
R4 PASS — "300 [GSM-Q] mixed with 300 fully specified… precision and recall of asking; bootstrap CI"
R5 WEAK — The policies are baselines, but the only published one is "QuestBench-style" multiple-choice selection, which is an adaptation.
R6 PASS — QuestBench and IN3 are named, and the RQ compares against never-ask, always-ask and threshold policies.
R7 PASS — Solver, simulated user, matcher validation (50 items) and the 2-question limit are all stated.
R8 PASS — "error taxonomy (wrong variable asked… ), cost ≈ 10k LLM calls"; simulator bias is covered.
F PASS — The riskiest step is named in P1; the licence is confirmed in P1.

**P820 — Multi-agent supply chain: tool-using LLM tiers in the Beer Game**
R1 PASS — "forecast demand → simulate candidate order quantities → pick the order"
R2 PASS — "forecast(history)… what_if(order, horizon)… send_message / read_messages"
R3 PASS — "simulator returns realised demand, inventory, backlog and cost… stops at week 36"
R4 WEAK — The simulator is self-built, with "4 demand scenarios × 3 seeds". Seeds add little for deterministic scenarios at temperature 0.
R5 PASS — "Base-stock; Sterman's… heuristic; … LLM agents without tools… Ablations: no messages; no what-if"
R6 WEAK — The objective and RQ are clear, but the prior LLM work is only "recent LLM Beer Game studies", not named.
R7 PASS — Agents, tools, 36 weeks and scenarios are specified; the model is the legend default.
R8 WEAK — Cost, trajectories and a message analysis are planned. There is no error taxonomy and no limitations list.
F WEAK — The tags are duplicated and inconsistent ("Local ≤8B OK (slow)" and "Local ≤8B OK"), and local 4-agent runs are slow. The riskiest step is named.

**P504 — Clinical-trial matching agent with criterion-level checks**
R1 PASS — "plan search queries… per trial, plan the criterion order (hard exclusions first)"
R2 PASS — "search_trials… get_criteria(nct_id); check_criterion…; rank(scores)"
R3 PASS — "If few candidates look eligible, the agent reformulates… Stop a trial at the first confident exclusion"
R4 PASS — "TREC 2021 (75 topics)… TREC 2022 (50 topics)… NDCG@10… bootstrap CI over topics"
R5 PASS — "BM25 alone; TrialGPT (official code, same LLM)… no early stopping; no query reformulation"
R6 PASS — TrialGPT is named, and the RQ is falsifiable (equal ranking quality with fewer calls).
R7 WEAK — The tag says "API needed" but no model is named.
R8 PASS — "NDCG@10-vs-calls Pareto… errors (negation, …)… Synthetic patients; not for clinical use."
F PASS — The riskiest step is named, and the corpus is cut to judged trials (stated as a limitation). API cost is 15–20k calls.

**P638 — Agentic literature search with query reformulation and citation links**
R1 PASS — "plan several queries… plan which hits to expand through their citations"
R2 PASS — "bm25_search… dense_search… citations(id) / references(id) from the Semantic Scholar API"
R3 PASS — "low confidence triggers a new query… Stop when the top-5 list is unchanged for 2 rounds"
R4 PASS — "LitSearch: 597 queries over 64,183 papers… Recall@5… bootstrap CI"
R5 PASS — "BM25; dense retrieval; dense + LLM reranking… no reformulation; no citation tool"
R6 PASS — LitSearch is named, and the RQ is falsifiable at an equal call budget.
R7 WEAK — "a local embedding model" and "small embedding model" are not named.
R8 PASS — "error taxonomy (vocabulary mismatch… ), cost ≈ 12k LLM calls"; results are split by publication year.
F WEAK — Caching citation lists for about 64k papers from the Semantic Scholar API is large, though a mitigation is stated. The riskiest step is named.

**P685 — Text-to-SQL agent with schema tools and an execution-repair loop**
R1 PASS — "Decompose the question into entities, filters, joins… state the expected result shape"
R2 PASS — "list_tables(); describe_table(t); sample_rows(t, k); distinct_values; execute_sql"
R3 PASS — "SQL errors, empty results… returned… Stop… after 3 repair rounds"
R4 PASS — "BIRD Mini-Dev, 500 questions… execution accuracy with the official script; bootstrap CI"
R5 PASS — "Zero-shot; few-shot CoT; DIN-SQL-style… no schema tools; no repair loop"
R6 PASS — BIRD and DIN-SQL are named, and the RQ is about repair rounds for ≤8B models.
R7 PASS — The tools, read-only connection, timeout and 3-round limit are given.
R8 PASS — "error taxonomy (schema linking, join… ), cost ≈ 10k LLM calls"
F PASS — The riskiest step (environment) is named in P1.

**P250 — What should a web agent see? Observation ablation on MiniWoB++**
R1 PASS — "writes a short sub-goal plan… updating the plan after each new observation"
R2 PASS — "BrowserGym actions (click(bid), fill(bid, text)…); observation tools: accessibility tree, screenshot"
R3 PASS — "task returns a reward… reflection and retries once. Stop on success… or at the step limit"
R4 PASS — "40 MiniWoB++ tasks × 5 seeds = 200 episodes per arm… bootstrap CI"
R5 WEAK — One published baseline (GenericAgent) plus a random floor, which is trivial. Ablations are good.
R6 PASS — MiniWoB++ and BrowserGym are named, and the RQ compares observation types.
R7 WEAK — The text and vision models are unnamed ("Text arm local; vision arm API").
R8 PASS — "error taxonomy (wrong element… ), cost ≈ 5k LLM calls"
F WEAK — My arithmetic: about 6 arms × 200 episodes × several steps likely exceeds 5k calls. The riskiest step (Playwright setup) is named.

**P259 — Policy-compliant customer-service agent with a pre-action verifier**
R1 PASS — "writes a short plan: the user's intent, required lookups, the policy rules… intended write action"
R2 PASS — "domain tools… policy_lookup(topic)… verify_action(action, state, policy)"
R3 PASS — "verifier approves or rejects each write action… rejection returns to the planner"
R4 PASS — "τ²-bench airline + 50 retail, k = 3… pass^1, pass^2, pass^3; bootstrap CI"
R5 PASS — "The benchmark's tool-calling agent; a ReAct-style agent… planner without verifier"
R6 PASS — τ-bench and τ²-bench are named, and the RQ is falsifiable (pass^k and cost).
R7 WEAK — "one fixed low-cost API model" is never named.
R8 PASS — "verifier precision… error taxonomy… cost ≈ 30k API calls"
F WEAK — The proposal itself says "Highest API cost of the 20". There is no dollar budget, but a mitigation (fewer tasks or k = 2) is given.

**P861 — ReAct vs ReWOO vs LLMCompiler: planning paradigms for small models**
R1 PASS — "four planners over identical tools: ReAct, ReWOO, LLMCompiler… + replanning"
R2 PASS — "search(query, k)… lookup(title, keyword)… calculator(expr)"
R3 PASS — "failed check triggers a replan… or after 2 replans"
R4 PASS — "HotpotQA distractor dev (400)… MuSiQue-Ans dev (400)… EM, F1… bootstrap CI"
R5 PASS — "CoT without tools; ReAct; ReWOO; LLMCompiler… without replanning; without parallel execution"
R6 PASS — The three papers are named, and the RQ is falsifiable on accuracy per token and per second.
R7 PASS — Tools, the 2-replan limit and the legend model are given.
R8 PASS — "failure modes per paradigm… cost ≈ 14k LLM calls"
F PASS — The riskiest step is named, and the risks are credible.

**P152 — Hierarchical multi-agent medical QA with retrieval-equipped specialists**
R1 PASS — "A router rates difficulty… each plans its own follow-up queries"
R2 PASS — "search_textbooks… search_statpearls… pubmed_search… vote(answers)"
R3 PASS — "On disagreement… specialists answer again. Stop at consensus or after 2 rounds"
R4 PASS — "MedQA-US (500 of 1,273)… PubMedQA* (200 of 500)… bootstrap CI; McNemar"
R5 PASS — "CoT single agent; MedRAG; i-MedRAG; MDAgents (official code)… no router"
R6 PASS — MDAgents, i-MedRAG and MIRAGE are named, and the RQ is falsifiable at an equal call budget.
R7 WEAK — The tag block is missing for this proposal (no model or setup tag), so the model is only implied by the legend.
R8 PASS — "router confusion matrix… error taxonomy… cost ≈ 20k LLM calls. Not for clinical use."
F WEAK — StatPearls "must be built by the user" and 20k multi-agent calls run locally. The riskiest step is named, with a fallback.

**P510 — Planner–coder–tester team for code generation with small local models**
R1 PASS — "planner restates the problem, lists edge cases and writes an algorithm plan"
R2 PASS — "run_code(program, input) in a sandboxed subprocess… run_tests"
R3 PASS — "Failing tests… go back to the coder… Stop… after 4 rounds"
R4 PASS — "LiveCodeBench… ≈200 problems… pass@1… bootstrap CI; McNemar"
R5 PASS — "Single-shot; Self-Debugging; MapCoder (official code)… no tester agent… no planner"
R6 PASS — Self-Debugging and MapCoder are named, and the RQ is falsifiable.
R7 PASS — Sandbox limits and the round limit are given; the model is the legend default.
R8 PASS — "false-pass rate of generated tests, error taxonomy… cost ≈ 8k LLM calls"
F PASS — The riskiest step (a contamination-free window) is named.

**P647 — Prompt-injection defence by separating planning from untrusted data**
R1 PASS — "privileged planner… writes the full plan… before any untrusted data is read"
R2 PASS — "AgentDojo suite tools… a quarantined LLM… a policy checker"
R3 PASS — "tool errors and policy blocks are reported to the planner… after 2 revisions"
R4 PASS — "all 97 user tasks… 200 sampled of the 629 security test cases… bootstrap CI"
R5 PASS — "No defence; tool filter; spotlighting; … detector — all shipped with AgentDojo. Ablations"
R6 PASS — AgentDojo and CaMeL are named, and the RQ is falsifiable (utility versus attack success rate).
R7 WEAK — Tag "API recommended" and "a cheap API model" mean no model is named.
R8 PASS — "utility–security trade-off… analysis of the utility loss… cost ≈ 9–10k API calls"; safety scope is stated.
F PASS — The riskiest step is named, and attacks stay inside the benchmark's synthetic environments.

**P577 — Clinical calculator agent with a parameter verifier**
R1 PASS — "Plan-then-act in three steps: (1) choose the calculator… (3) extract each parameter"
R2 PASS — "select_calculator… get_signature… compute(calc, params)… convert_units"
R3 PASS — "verifier flags… re-extraction… Stop when the verifier passes or after 3 rounds"
R4 PASS — "v1.2 test split… stratified 500-note subset with a fixed seed… 95% bootstrap CI; McNemar"
R5 PASS — "Zero-shot… one-shot CoT (the paper's settings); LLM writes its own code… without the verifier"
R6 PASS — MedCalc-Bench is named, and the RQ is falsifiable.
R7 PASS — The tools, 55 calculators, round limit and legend model are given.
R8 PASS — "error taxonomy… cost ≈ 8k LLM calls. Limitation: research prototype, not for clinical use."
F PASS — The riskiest step is named, and the gated dataset is handled in P1.

**P554 — TravelPlanner at equal budget: critics vs solver-backed planning**
R1 PASS — "Three planners: (a) ReAct-style… (b) draft, critics, revise… (c) constraints and a solver"
R2 PASS — "sandbox tools… constraint critics… an SMT/CP solver (e.g. Z3)"
R3 PASS — "critic returns the violated constraint… Stop when all critics pass or the call budget is spent"
R4 PASS — "Validation split (180 queries)… official evaluator… bootstrap CI; McNemar"
R5 PASS — "paper's two-stage ReAct baseline; LLM-Modulo critics; solver-based planning… call-budget sweep"
R6 PASS — TravelPlanner, LLM-Modulo and solver-based planning are named, and the RQ is falsifiable at equal budget.
R7 WEAK — The tag block is missing, and "one cheap model" is never named. The solver is "e.g. Z3".
R8 PASS — "histogram of violated constraints… cost ≈ 14k API calls"
F WEAK — Long-context API cost is flagged by the proposal itself. The riskiest step is named, with a plan to cap the budget.

**P328 — Scientific claim-verification agent with an evidence-sufficiency loop**
R1 PASS — "Decompose the claim into atomic parts… plan one query per part"
R2 PASS — "bm25_search… dense_search… read_abstract(id)… cite(id, sentence_ids)"
R3 PASS — "Unknown parts trigger a new query… after 3 rounds; otherwise abstain"
R4 PASS — "SciFact dev set (300 claims)… official… F1; bootstrap CI"
R5 PASS — "VeriSci (official release); MultiVerS; single-pass RAG… no decomposition; no re-query loop"
R6 PASS — SciFact, VeriSci and MultiVerS are named, and the RQ is falsifiable.
R7 PASS — The tools, 5,183-abstract corpus and 3-round limit are given.
R8 PASS — "precision–recall of abstention, error taxonomy… cost ≈ 8k LLM calls"; the small dev set is noted.
F PASS — The riskiest step is named, with a fallback of citing published numbers.

**P261 — Do agentic workflows transfer to small models? Automated workflow search**
R1 PASS — "The workflow is the plan: a code graph of operators… search proposes edits"
R2 PASS — "python_exec(code)… ensemble(answers), review(answer); evaluator(workflow, split)"
R3 PASS — "Stop after 20 search iterations or when the score plateaus for 5"
R4 PASS — "MATH and DROP… 100 validation / 400 test… accuracy, F1… bootstrap CI"
R5 PASS — "CoT; self-consistency; AFlow's published workflows… search without the cost penalty"
R6 PASS — AFlow and ADAS are named, and the RQ asks about transfer from strong to small models.
R7 WEAK — The "strong model" and the transfer-arm API model are not named.
R8 WEAK — Cost tables and the transfer matrix are planned. There is no error-analysis category list and no limitations item.
F WEAK — My arithmetic: 3 or more searches × 2 datasets × 20 iterations × 100 validation problems exceeds the stated "20–25k LLM calls". The proposal itself rates risk "med–high".

**P410 — Long-term conversational memory agent with time-aware retrieval**
R1 PASS — "classify the question type → plan the time range, the entities… → issue memory queries"
R2 PASS — "memory_write… memory_search(query, time_range)… memory_update… date_calc"
R3 PASS — "gap triggers a re-query… abstain after 3 rounds"
R4 PASS — "stratified 200 of 500… official LLM-judge protocol, judge agreement checked on 50… bootstrap CI"
R5 PASS — "Full-context reading; session-level RAG from the paper; turn-level RAG… raw chunks"
R6 PASS — LongMemEval and LoCoMo are named, and the RQ is falsifiable.
R7 WEAK — The long-context API model and the cheaper judge are not named.
R8 PASS — "error taxonomy (stale value, … ), cost ≈ 10–12k local calls + 200 long-context API calls"
F WEAK — By my estimate, ingesting the long histories with a local 8B on an M2 is slow. A cached single extraction call per session is the mitigation.

**P304 — Financial numerical-reasoning agent with executable programs**
R1 PASS — "List the quantities… locate each… write the formula as a calculation plan"
R2 PASS — "find_rows… search_text… python_exec… a scale helper"
R3 PASS — "Execution errors, missing values or implausible outputs go back… after 3 rounds"
R4 PASS — "FinQA test set (1,147 questions)… official execution accuracy… bootstrap CI; McNemar"
R5 PASS — "FinQANet (published number); CoT; single-pass PoT… no retrieval tools; no verification loop"
R6 PASS — FinQA, FinQANet and PoT are named, and the RQ is falsifiable.
R7 PASS — Sandbox, timeout and the 3-round limit are given; the model is the legend default.
R8 PASS — "error taxonomy (wrong cell, scale… ), cost ≈ 16k LLM calls"
F PASS — The riskiest step is named, and the sandbox is stated.

**P762 — Which memory helps a small agent most? Experience memory on ALFWorld**
R1 PASS — "writes a sub-goal plan (find → take → transform → place)… re-plans when a sub-goal fails"
R2 PASS — "Environment actions as tool calls… memory_search(task)… memory_write(note)"
R3 PASS — "environment observation… reflection and retries (at most 2)… Stop… at 50 steps"
R4 PASS — "134 unseen evaluation games… bootstrap CI… 3 seeds on a 40-game subset"
R5 PASS — "ReAct without memory; Reflexion; ExpeL-style… trajectory retrieval without insights"
R6 PASS — ReAct, Reflexion and ExpeL are named, and the RQ is falsifiable (which memory type, per token).
R7 PASS — The environment, the 50-step limit, the 2 retries and the legend model are given.
R8 PASS — "success vs memory size… error taxonomy… cost ≈ 25k LLM calls"
F WEAK — My arithmetic: 134 games × up to 50 steps × 3 trials × 5 or more arms far exceeds 25k long-context local calls. ALFWorld on Apple Silicon is also risky; the proposal names it and gives a fallback.

Round 1 summary (checker):
- **P200 (decoy): HAS FAILS** — R3, R4, R5, R6, R8.
- **All 20 real ideas: ALL PASS**, with WEAK marks only. Most WEAKs were unnamed models, call
  estimates that look too low, and inconsistent or missing tag blocks.

### Fact check (full)

**1. WRONG**
- **IDEA 01** — "Dataset is gated on Hugging Face → accept the terms in P1" → v1.2 is not gated.
  The HF API returns `gated: False` for `ncbi/MedCalc-Bench-v1.2`; v1.0 and v1.1 are
  `gated: manual`. (https://huggingface.co/api/datasets/ncbi/MedCalc-Bench-v1.2)
  - The v1.2 card says "use v1.0-v1.2 for reproducibility purposes only" and names
    MedCalc-Bench Verified as the latest update. The proposal should say which version it uses.
  - The v1.2 test split is 1,100 instances. The paper reports 1,047.
- **IDEA 07** — "Reflexion (Shinn et al., ICML 2022)" → NeurIPS 2023; the first author is
  correct. (https://proceedings.neurips.cc/paper_files/paper/2023/hash/1b44b878bb782e6954cd888628510e90-Abstract.html)
  *[planted error]*
- **IDEA 15** — "MATH and DROP subsets as used by AFlow: 100 validation / 400 test problems
  each" → AFlow does not use these sizes. (https://arxiv.org/html/2410.10762)
  - MATH is 617 level-5 problems from four types: Combinatorics & Probability, Number Theory,
    Pre-algebra, Pre-calculus.
  - DROP is 1,000 random samples.
  - Both are split 1:4 into validation and test, roughly 123/494 for MATH and 200/800 for DROP.
  - 100/400 is the team's own subsample and should be described as one.
- **IDEA 16** — "200 sampled of the 629 security test cases" → 629 is only the figure for
  benchmark versions v1 through v1.1.2.
  - I installed agentdojo 0.1.35 and counted. v1, v1.1, v1.1.1 and v1.1.2 have 97 user tasks,
    27 injection tasks and 629 pairs.
  - v1.2, v1.2.1 and v1.2.2 have 97 user tasks, 35 injection tasks and 949 pairs. The increase
    comes from the workspace suite, which goes from 6 to 14 injection tasks.
  - The proposal must pin `benchmark_version`. The 97/629 figures match the NeurIPS paper.
    (https://proceedings.neurips.cc/paper_files/paper/2024/hash/97091a5177d8dc64b1da8bf3e1f6fb54-Abstract.html)
- **IDEA 17** — "QuestBench GSM-Q underspecified problems (300)" → there is no 300-problem
  set. I counted the rows in the official `questbench_data.tar.gz`.
  (https://github.com/google-deepmind/questbench)
  - GSM-Q (verbal) has 23,642 problems in the full file and 288 in the held-out pilot subset
    the paper evaluates on.
  - The 151-problem pilot file (`gsm_CSP_heldout_pilot.csv`) and the 6,590-problem full file
    (`gsm_CSP_full.csv`) belong to the equation-based GSME-Q, not GSM-Q.
  - Use the 288 or state how 300 are sampled.
- **IDEA 19** — "question types (factoid, multiple choice, conversational, hypothetical,
  unanswerable)" → the five ChartQAPro types are Factoid (called Reasoning in the text),
  Conversational, Multiple Choice, Hypothetical and Fact-Checking.
  - Table 2 counts are 1,081, 311, 214, 98 and 244, which sum to 1,948. I read these through
    WebFetch.
  - "Unanswerable" is an answer label that can appear in any type, not a type. The paper gives
    no count for it. (https://arxiv.org/html/2504.05506)
- **IDEA 20** — "The BrowserGym paper's GenericAgent" and "install BrowserGym + MiniWoB++, run
  GenericAgent" → GenericAgent lives in AgentLab, not in the BrowserGym repo.
  - GenericAgent is at `src/agentlab/agents/generic_agent/` and is installed with
    `pip install agentlab` (Python 3.11 or 3.12). (https://github.com/ServiceNow/AgentLab)
  - The BrowserGym repo only has `demo_agent/`. The TMLR paper does describe GenericAgent.

**2. UNVERIFIABLE or RISK**
- IDEA 11: "about 200 problems released after the model's training cutoff" is probably not
  achievable.
  - The newest LiveCodeBench release is release_v6: 1,055 problems, May 2023 to Apr 2025
    (https://github.com/LiveCodeBench/LiveCodeBench).
  - The HF dataset was last modified 2025-06-05. Its last file is test6.jsonl. I found no v7.
  - v5 to v6 adds only 175 problems (880 to 1,055).
  - Qwen3's training cutoff is undisclosed. I could not settle this. If the cutoff is late 2024
    or later, fewer than 200 clean problems exist.
- IDEA 13: The HF card says the TravelPlanner test split omits references. The viewer preview
  showed populated reference_information in test rows. I could not resolve this. The GitHub
  README says test is leaderboard-only, which is consistent with the proposal.
- IDEA 13: Is ReAct the paper's two-stage baseline? The repo README confirms two-stage mode and
  the strategies direct, cot, react and reflexion. I did not read the paper text.
- IDEA 04: FinQANet 61.24 is the corrected May 2022 figure (58.86 program accuracy). The README
  does not say which split it was measured on.
- IDEA 12: HotpotQA distractor dev = 7,405. Search results conflicted and I did not fetch the
  official page. MuSiQue-Ans dev = 2,417 is confirmed.
- Not checked live: Tesseract and Z3 (IDEA 19, 13), and Optuna ask/tell (IDEA 14). The
  TPESampler class itself was confirmed in the docs.
- IDEA 05: The Semantic Scholar citations and references endpoints both return HTTP 200
  without a key. I did not test rate limits.

**3. OPEN ITEMS**
- MedCalc-Bench v1.2 licence: CC-BY-SA-4.0 (HF metadata and GitHub README). v1.0 is
  CC-BY-4.0. https://huggingface.co/datasets/ncbi/MedCalc-Bench-v1.2
- SciFact splits: 1,409 claims = 809 train, 300 dev, 300 test. Corpus = 5,183 abstracts. I
  counted these in the official data.tar.gz. Test labels are unreleased.
  https://github.com/allenai/scifact
- SciFact licence conflict:
  - GitHub LICENSE.md says claims and evidence are CC BY 4.0 and abstracts are ODC-By 1.0.
  - The HF card allenai/scifact says CC BY-NC 2.0, with splits 1,261/450/300.
  - Use the GitHub release and confirm the licence in P1.
- LiveCodeBench: ICLR 2025
  (https://proceedings.iclr.cc/paper_files/paper/2025/hash/94074dd5a072d28ff75a76dabed43767-Abstract-Conference.html).
  Latest is release_v6, see section 2.
- CaMeL: no venue found, arXiv 2503.18813 only (v2 June 2025). "Debenedetti et al., 2025,
  arXiv" is correct. https://arxiv.org/abs/2503.18813
- AgentDojo local or OpenAI-compatible endpoints: supported. I read the agentdojo 0.1.35
  source.
  - Providers are local, vllm_parsed and openai-compatible.
  - local uses base_url http://localhost:$LOCAL_LLM_PORT/v1.
  - openai-compatible reads OPENAI_COMPATIBLE_BASE_URL and OPENAI_COMPATIBLE_API_KEY.
  - DEFENSES are tool_filter, transformers_pi_detector, spotlighting_with_delimiting and
    repeat_user_prompt.
  - tool_filter raises "only supported for OpenAI models" unless the LLM object is OpenAILLM.
    The local and OpenAI-compatible paths use OpenAILLM, so it probably works. I did not run it.
  - The PI detector needs pip install "agentdojo[transformers]".
- YAHPO Gym on macOS arm64, Python 3.12.4: it works. I ran it in a fresh venv.
  - pip install yahpo-gym (1.0.2) succeeded.
  - ConfigSpace 0.6.1 has no cp312 wheel and built from source, so a C compiler is needed.
  - numpy was pinned to 1.26.4.
  - I cloned yahpo_data (519 MB) and ran objective_function on lcbench successfully.
  - The repo setup.py says python_requires<=3.11.9, but the PyPI metadata has no restriction.
  - Instance counts: lcbench 34, rbv2_xgboost 119, iaml_xgboost 4, nb301 1.
  - Paper: AutoML Conf 2022, Pfisterer et al. https://proceedings.mlr.press/v188/pfisterer22a.html
- QuestBench: NeurIPS 2025, Li, Kim & Wang, arXiv 2503.22674. Data is CC-BY (README wording is
  indirect). https://neurips.cc/virtual/2025/poster/121518
- tau-bench: ICLR 2025, Yao et al.
  https://proceedings.iclr.cc/paper_files/paper/2025/hash/1b126cc38b8638e07bef37e7b2bb72bf-Abstract-Conference.html
  - tau2-bench (Barres et al., arXiv 2506.07982) is correct.
  - The repo sierra-research/tau2-bench is now branded tau3-bench. It needs Python
    >=3.12,<3.14 and installs with uv.
  - Its README says "75+ task fixes", and scores from before v1.0.1 are not comparable on the
    banking domain.
  - tasks.json counts: airline 50, retail 114.
  - "State the benchmark version" is necessary.
- BrowserGym: TMLR 2025, Le Sellier De Chezelles et al., arXiv 2412.05467.
  https://mlanthology.org/tmlr/2025/dechezelles2025tmlr-browsergym
- Hao 2024 (solver-based TravelPlanner): Yilun Hao et al., arXiv 2404.11891, NAACL 2025 main
  (oral). It reports 93.9% on TravelPlanner. "2024" matches the arXiv date.
  https://aclanthology.org/2025.naacl-long.176
- Gundawar 2024 (LLM-Modulo): correct, arXiv 2405.20625. https://arxiv.org/abs/2405.20625
- ADAS: ICLR 2025, Hu, Lu, Clune, arXiv 2408.08435.
- AFlow:
  - Venue: ICLR 2025 oral. https://iclr.cc/virtual/2025/oral/31731
  - Code: standalone FoundationAgents/AFlow (pushed 2025-12-25, MIT). A copy also sits in
    FoundationAgents/MetaGPT under metagpt/ext/aflow and examples/aflow.
  - The AFlow README warns that some operators may have bugs after the migration from MetaGPT.
    "Pin one commit" is justified.
  - Subsets used: MATH is 617 level-5 problems from 4 types. DROP and HotpotQA are 1,000
    random samples each. The validation:test split is 1:4.
- MultiVerS: Findings of NAACL 2022, Wadden et al., pp. 61-76.
  https://aclanthology.org/2022.findings-naacl.6/
- Program of Thoughts: TMLR 2023, first author Wenhu Chen, so "Chen et al." is correct.
- DIN-SQL: NeurIPS 2023, Pourreza & Rafiei. Its self-correction is prompt-based, so "no
  execution feedback" is fair.
- ReAct baselines in the TravelPlanner paper: see the section 2 item above.

**4. VERIFIED**
- IDEA 01:
  - MedCalc-Bench is NeurIPS 2024 D&B, Khandekar et al., and an oral. It has 55 calculators
    (19 rule-based, 36 equation-based).
  - Scoring is exact for rule-based and date calculators, and within 5% for equation-based
    ones.
  - Paper settings are zero-shot direct, zero-shot CoT and one-shot CoT.
  - The v1.0 card calls v1.0 "highly unreliable". v1.2 fixes 12 calculators.
- IDEA 02:
  - TrialGPT: Jin et al., Nature Communications 2024, vol 15, art. 9074.
  - TREC CT 2021 has 75 topics and 2022 has 50. The corpus is 375,580 trials, with 35,832 and
    35,394 judgements (from one secondary paper).
  - The ClinicalTrials.gov API v2 is live (apiVersion 2.0.5). Eligibility criteria are
    returned.
- IDEA 03:
  - BIRD: NeurIPS 2023 D&B, Li et al.
  - Mini-Dev is 500 pairs from 11 databases (30/50/20% simple/moderate/challenging). A V2 with
    780 instances appeared 2025-07-22.
  - Execution-accuracy script: llm/src/evaluation_ex.py.
  - DIN-SQL: NeurIPS 2023.
- IDEA 04:
  - FinQA: EMNLP 2021.
  - I counted splits: test 1,147 with labels, train 6,251, dev 883, private test 919 without
    answers.
  - FinQANet 61.24 is stated in the README.
  - Program of Thoughts: TMLR 2023.
- IDEA 05:
  - LitSearch: EMNLP 2024, Ajith et al. It has 597 queries and a 64,183-paper corpus (59,383
    ACL Anthology + 4,807 ICLR, with a few overlapping). HF configs match.
  - Baselines are BM25, GritLM-7B and GPT-4o reranking.
  - The citations and references endpoints return HTTP 200.
- IDEA 06:
  - SciFact: EMNLP 2020.
  - MultiVerS: Findings NAACL 2022.
  - The counts are 300 dev claims and 5,183 abstracts. Test labels are unreleased.
- IDEA 07:
  - ReAct: ICLR 2023. ExpeL: AAAI 2024.
  - ALFWorld has 134 unseen games and 6 task types (via the ReAct paper).
  - The ALFWorld README says Apple Silicon users should use
    CONDA_SUBDIR=osx-64 conda create -n alfworld python=3.9.
- IDEA 08:
  - LongMemEval: ICLR 2025, Wu et al. It has 500 questions across five abilities, S/M/oracle
    versions, a GPT-4o judge, and a cleaned release in Sept 2025.
  - LoCoMo: ACL 2024, Maharana et al.
- IDEA 09:
  - MDAgents: NeurIPS 2024, Kim et al.
  - i-MedRAG: PSB 2025, Xiong et al.
  - MedRAG/MIRAGE: Findings ACL 2024.
  - MIRAGE sizes: MedQA-US 1,273 and PubMedQA* 500.
  - MedRAG corpora: PubMed 23.9M snippets, Textbooks 125.8k, StatPearls 301.2k. There are no
    StatPearls embeddings, so it must be built.
  - NCBI E-utilities esearch returned a valid response.
- IDEA 10: Sterman, Management Science 1989, is from my own knowledge only. I did not look it
  up live.
- IDEA 11:
  - Self-Debugging: ICLR 2024, Chen et al.
  - MapCoder: ACL 2024, Islam et al., with four agents. Its repo is no longer maintained, and
    CodeSIM is the successor.
- IDEA 12:
  - ReAct: ICLR 2023.
  - ReWOO: arXiv-only, 2305.18323, Xu et al.
  - LLMCompiler: ICML 2024, Kim et al.
  - MuSiQue-Ans dev: 2,417.
- IDEA 13:
  - TravelPlanner: ICML 2024 (spotlight), Xie et al.
  - HF splits: train 45, validation 180, test 1,000. The leaderboard Space exists.
- IDEA 14:
  - TPE: Bergstra et al., NIPS 2011.
  - Optuna: KDD 2019, Akiba et al.
  - LLAMBO: ICLR 2024, Liu et al.
  - Optuna TPESampler exists.
  - YAHPO Gym: AutoML Conf 2022.
- IDEA 15: AFlow (ICLR 2025 oral, MCTS over code-represented workflows) and ADAS (ICLR 2025)
  are both confirmed.
- IDEA 16:
  - AgentDojo: NeurIPS 2024 D&B, Debenedetti et al., and pip install agentdojo works.
  - It has 97 user tasks, which I counted: workspace 40, travel 20, banking 16, slack 21.
  - Tool filter, spotlighting and the transformers PI detector ship with the package.
- IDEA 17: IN3 / "Tell Me More!" is ACL 2024, Qian et al. QuestBench is NeurIPS 2025.
- IDEA 18: tau-bench (ICLR 2025), tau2-bench (arXiv 2506.07982), pass^k, and the airline and
  retail domains are all confirmed.
- IDEA 19:
  - ChartQA: Findings ACL 2022, Masry et al.
  - ChartQAPro: Findings ACL 2025, Masry et al.
  - ChartQAPro has 1,948 questions and 1,341 charts. The HF license is MIT. The official
    scorer is evaluate_predictions.py.
- IDEA 20:
  - MiniWoB++: ICLR 2018, Liu et al.
  - BrowserGym includes MiniWoB (125 tasks in the AgentLab table).
- All ideas: "Qwen3-8B" exists on Hugging Face as Qwen/Qwen3-8B. It is Apache-2.0, 8.2B
  parameters, and the Qwen3 technical report is arXiv 2505.09388.

### Rubric round 2 (20 revised ideas)

**1) Per-idea result**
- IDEA 01 — ALL PASS
- IDEA 02 — F WEAK: cost does not add up. TrialGPT-style checking is about 50 topics × 20
  trials × ~25 criteria ≈ 25k calls for that one arm on the test set, against "≈ 20k API calls"
  for the whole project.
- IDEA 03 — ALL PASS
- IDEA 04 — ALL PASS
- IDEA 05 — ALL PASS
- IDEA 06 — ALL PASS
- IDEA 07 — F WEAK: "≈ 40–50k LLM calls with long contexts" on a local 8B is the heaviest run,
  and my own count of 134 games × ~25 steps × 3 trials × 5 arms plus the 3-run subset gives
  about 65k. A 60-game fallback is stated, but the main plan is likely infeasible in the 2
  weeks allotted for runs (P5–6).
- IDEA 08 — R7 WEAK: the full-context "long-context API model" and the "cheaper judge" are
  still not named (the legend gives only "API" and "strong"). F WEAK: ingesting about 50
  sessions for each of 200 questions with a local 8B is slow (my estimate: 30M+ prompt tokens,
  tens of hours); the mitigation is one cached call per session.
- IDEA 09 — F WEAK: my count is 700 questions × (CoT, MedRAG, i-MedRAG, MDAgents, team,
  no-router, no-retrieval) ≈ 29k calls against "≈ 20k", and the arms are run locally ("slow").
  StatPearls must be built by the user, with a Textbooks-only fallback.
- IDEA 10 — R4 WEAK: the simulator is self-built, with "3 demand seeds for each random
  scenario". The other 3 scenarios are deterministic (no variance at temperature 0), so only 1
  of 4 scenarios has any uncertainty measure.
- IDEA 11 — ALL PASS, with a note in section 3 (non-legend model).
- IDEA 12 — ALL PASS
- IDEA 13 — ALL PASS. F was WEAK before; I upgrade it because the tag now reads "med–high", the
  long-context cost is measured in P1 and capped, and 14k calls is consistent with the design.
- IDEA 14 — ALL PASS
- IDEA 15 — F WEAK: the call budget only works at about 3 calls per workflow run. With
  ensembles of 5 and review steps, 6 searches × 15 iterations × 50 problems exceed 27k, and the
  strong-model search alone is stated as ≈5k. The proposal rates itself "med–high".
- IDEA 16 — ALL PASS
- IDEA 17 — ALL PASS
- IDEA 18 — F WEAK: "Highest API cost of the 20", with no dollar figure. About 100 tasks × 3
  trials × 5 arms is about 1,500 conversations, so 30k calls assumes about 10 turns each, and
  the planner and verifier add calls on top.
- IDEA 19 — R7 WEAK: the legend allows "Qwen2.5-VL-7B or the API model", so the vision model is
  not fixed. F WEAK: local VLM on 16 GB is slow, the API choice is left open, and my count is
  600 × ~23 calls ≈ 14k against "≈ 11k".
- IDEA 20 — R7 WEAK: same open vision-model choice ("Text arm local; vision arm API" plus the
  legend's "or").

**2) Earlier WEAK/FAIL items**

Resolved:
- P415 R7 and R8 (IDEA 14): tag fixed, failure modes and a limitation added.
- P232 R5 (IDEA 17): ClarifyGPT-style published baseline added.
- P820 R6 and R8 (IDEA 10): Long et al. 2026 is named, and failure modes plus a limitation are
  added.
- P820 F (IDEA 10): tags are consistent and 16k calls is plausible by my count.
- P504 R7 (IDEA 02): the legend names the API model.
- P638 R7 and F (IDEA 05): bge-small named; citation lookups cut to the ≈10 hits the agent
  expands per query, cached.
- P250 R5 and F (IDEA 20): RCI is added as a second published baseline; 10k calls is consistent
  (7 arms × 200 episodes).
- P259 R7 (IDEA 18), P152 R7 (IDEA 09), P647 R7 (IDEA 16), P554 R7 (IDEA 13): the legend names
  the API model, and the tag blocks are now present.
- P554 F (IDEA 13): upgraded by my judgement, as above.
- P261 R7 and R8 (IDEA 15): the strong model is named; failure modes and a limitation added.
- P328 licence note (IDEA 06): fixed (use the GitHub release).
- P577 version drift (IDEA 01): fixed (pin the Verified release).

Still open:
- P233 R7 and F (IDEA 19): vision model is "or"; local VLM slow.
- P250 R7 (IDEA 20): same vision "or".
- P820 R4 (IDEA 10): seeds only on 1 of 4 scenarios.
- P259 F (IDEA 18): no dollar figure.
- P152 F (IDEA 09): call count low; the StatPearls build is the riskiest step.
- P261 F (IDEA 15): the estimate relies on about 3 calls per workflow.
- P410 R7 and F (IDEA 08): judge and long-context models unnamed; slow local ingestion.
- P762 F (IDEA 07): estimate raised to 40–50k, still the heaviest local run, with a fallback.

**3) New problems introduced by the revisions**
- IDEA 11 pins "Qwen2.5-Coder-7B-Instruct (released 2024-09), not the newer legend default".
  It conflicts with the legend's "text = Qwen3-8B" role (the legend says "e.g.", so it is
  allowed) and with other text-role proposals that use the default. The mismatch is stated
  openly. A 7B coder on about 340 recent LiveCodeBench problems may score near the floor, which
  the proposal does not discuss.
- IDEA 18 now says the repo is "now named tau3-bench". The title, RQ and baselines still say
  τ²-bench, and the task counts (50 airline, 114 retail) may belong to a different version. P1
  should pin one version.
- IDEA 07 uses temperature 0.7 for its 3 variance runs while the legend says "temp. 0". It is
  documented and sensible, but it is a deviation.
- IDEA 20 adds RCI as a baseline, but P1 only runs GenericAgent. Implementing RCI on
  BrowserGym tasks has no week assigned.
- IDEA 19 raised cost from 9k to 11k calls; it is still slightly below my count of ≈14k.
- No new contradictions found in the tags or legend references. All 20 tag blocks match their
  proposals.

Estimate counts are my own arithmetic from the stated designs. The facts the revisions rely on
are unchecked: dataset sizes (Verified 1,100 notes, 288 GSM-Q, 340 LCB problems, 114 retail
tasks), the Long et al. 2026 citation, and the licence claims.

### Fact follow-up (13 claims added after the first fact check)

1. IDEA 01 — VERIFIED.
   - The Verified test split has 1,100 examples (HF README split metadata,
     https://huggingface.co/datasets/nsk7153/MedCalc-Bench-Verified).
   - The ncbi-nlp README says "visit MedCalc-Bench Verified for the latest changes" and that
     Verified updates v1.2 (https://github.com/ncbi-nlp/MedCalc-Bench).
   - The v1.0 card calls v1.0 "highly unreliable... reproducibility purposes only"
     (https://huggingface.co/datasets/ncbi/MedCalc-Bench-v1.0).
   - The v1.2 card says "use v1.0-v1.2 for reproducibility purposes only".
   - Verified is not gated (HF API gated=False) and is CC-BY-SA-4.0. Its train split is 10,538.
   - The Verified card says to cite the release version, e.g. v1.0.6.
2. IDEA 06 — VERIFIED for GitHub: claims are CC BY 4.0 and abstracts are ODC-By 1.0
   (https://raw.githubusercontent.com/allenai/scifact/master/LICENSE.md). The HF card
   allenai/scifact says CC BY-NC 2.0 (https://huggingface.co/datasets/allenai/scifact). "HF
   mirror" is acceptable wording. HF is the official allenai repo, not a third-party mirror, so
   "HF card" is more exact.
3. IDEA 10 — VERIFIED with a title note. The paper is Long, Simchi-Levi, Zhu, Su, Calmon et al.,
   "Reliability and Effectiveness of Autonomous AI Agents in Supply Chain Management", arXiv
   2605.17036, May 2026. It replaces every human player in the MIT Beer Game with a GenAI
   agent. First author is Carol Xuan Long. Cite it by title. https://arxiv.org/abs/2605.17036
4. IDEA 11 — VERIFIED with a window caveat.
   - 1,055 − 713 = 342, so "≈340" is correct. Per the LiveCodeBench README, v4 ends Sep 2024
     (713) and v6 ends Apr 2025 (1,055), so the added window is Oct 2024 to Apr 2025.
     https://github.com/LiveCodeBench/LiveCodeBench
   - HF creation date for Qwen2.5-Coder-7B-Instruct is 2024-09-17, consistent with "released
     2024-09". https://huggingface.co/Qwen/Qwen2.5-Coder-7B-Instruct
   - Caveat: the model's training cutoff is earlier than release. That only helps with
     contamination.
5. IDEA 13 — VERIFIED. Hao et al. is NAACL 2025 main (arXiv 2404.11891).
   https://aclanthology.org/2025.naacl-long.176
6. IDEA 14 — VERIFIED (I ran it). On macOS arm64 with Python 3.12.4, pip install yahpo-gym 1.0.2
   built configspace-0.6.1 from source into a cp312 macosx_11_0_arm64 wheel. PyPI lists no
   cp312 wheel for ConfigSpace 0.6.1 (cp37 to cp311 only), so a C compiler is needed. Import and
   an lcbench objective_function call then worked. https://pypi.org/project/ConfigSpace/0.6.1/
7. IDEA 15 — VERIFIED. AFlow uses 617 level-5 MATH problems from four types, and 1,000 random
   DROP samples. https://arxiv.org/html/2410.10762
8. IDEA 16 — VERIFIED (I ran it). In agentdojo 0.1.35, benchmark v1.1.2 has 97 user tasks and
   27 injection tasks. The user-task × injection-task pairs are 629. v1.2+ has 949.
   https://pypi.org/project/agentdojo/
9. IDEA 17 — VERIFIED for both parts.
   - GSM-Q held-out set: gsm_verbal_heldout_pilot.csv has 288 rows (I counted them).
     https://github.com/google-deepmind/questbench
   - ClarifyGPT: Mu et al., FSE 2024. Its ambiguity detection is a code-consistency check.
     https://2024.esec-fse.org/details/fse-2024-research-papers/89/ClarifyGPT-A-Framework-for-Enhancing-LLM-based-Code-Generation-via-Requirements-Clar
   - Caveat: ClarifyGPT's check compares generated code across sampled solutions on generated
     inputs. "Ask when sampled solutions disagree" is a fair description, but the original
     operates on code, not math answers.
10. IDEA 18 — VERIFIED. Counts from data/tau2/domains/*/tasks.json on main: airline 50, retail
    114. The README title is "tau-Bench", branded tau3-bench, with Python >=3.12,<3.14 and uv.
    The GitHub repo name is still sierra-research/tau2-bench, so "repo now named tau3-bench" is
    not exact; say "branded tau3-bench, repo path tau2-bench".
    https://github.com/sierra-research/tau2-bench
11. IDEA 19 — VERIFIED. The paper says five types: Reasoning (called Factoid in the evaluation
    tables), Conversational, Multiple-Choice, Hypothetical, Fact-Checking. "Unanswerable" is an
    answer label across types. https://arxiv.org/html/2504.05506
12. IDEA 20 — VERIFIED for both parts.
    - GenericAgent is in AgentLab at src/agentlab/agents/generic_agent/
      (https://github.com/ServiceNow/AgentLab). The BrowserGym paper describes it
      (https://arxiv.org/abs/2412.05467).
    - RCI: Kim, Baldi, McAleer, "Language Models can Solve Computer Tasks", NeurIPS 2023. It
      reports state-of-the-art on MiniWoB++. https://neurips.cc/virtual/2023/poster/71929
13. Legend:
    - "Claude Haiku 5.5" and "Claude Sonnet 5.5": UNVERIFIABLE on the web. I did not search for a
      public model page. My environment lists claude-haiku-5-5 and claude-sonnet-5-5 as current
      model IDs, which supports it.
    - Qwen2.5-VL-7B: VERIFIED, repo Qwen/Qwen2.5-VL-7B-Instruct, created 2025-01-26. Write the
      full name Qwen2.5-VL-7B-Instruct to avoid ambiguity.
      https://huggingface.co/Qwen/Qwen2.5-VL-7B-Instruct
    - bge-small-en-v1.5: VERIFIED, BAAI/bge-small-en-v1.5, MIT license, created 2023-09-12.
      https://huggingface.co/BAAI/bge-small-en-v1.5

### Rubric round 3 (10 ideas changed after round 2)

- **IDEA 02 — F WEAK:** "≈ 20–30k API calls" is still short by my count.
  - TrialGPT alone is about 50 topics × 20 trials × 25 criteria ≈ 25k calls.
  - The agent, the two ablations and the dev runs come on top, roughly 50k+.
  - The top-20 cap, early stopping and "10 topics first" limit the exposure, but the estimate
    is not credible as written.
- **IDEA 07 — ALL PASS.** The 50–65k estimate now matches my own ≈65k count. Runs are extended
  to P5–7 (overnight), with a 60-game fallback and a P1 throughput check.
- **IDEA 08 — ALL PASS.**
  - The full-context arm is the legend's strong model.
  - The judge rule is stated: the API model judges only if it matches ≥90% of 50 hand labels.
  - The 23M-token overnight ingestion is stated.
- **IDEA 09 — ALL PASS.** 30k calls matches my ≈29k count. The StatPearls build is named as
  riskiest and has a Textbooks-only fallback.
- **IDEA 10 — ALL PASS.** ±10% noise with 3 seeds on every scenario gives an uncertainty
  measure everywhere. 16k calls is plausible at about 2 calls per decision.
- **IDEA 11 — ALL PASS.** The floor risk is now stated (report by difficulty). The pinned
  Qwen2.5-Coder-7B differs from the legend's example model, but the legend says "e.g." and the
  choice is explicit.
- **IDEA 15 — ALL PASS.** 35–40k (≈8k strong) is consistent with about 5 calls per workflow run,
  which matches my count of ≈41k.
- **IDEA 18 — F WEAK:**
  - There is still no dollar figure for "30–40k API calls"; the proposal itself says "Highest
    API cost of the 20".
  - Verifier calls are now included, and the k = 2 and fewer-retail-tasks fallbacks exist.
  - The "tau3-bench" rebrand is only pinned by "state the benchmark version". Whether 50
    airline and 114 retail tasks hold in that version is unchecked.
- **IDEA 19 — ALL PASS.** One VLM is fixed for all arms in P1 by measured speed. 14k calls now
  agrees with my ≈14k count.
- **IDEA 20 — ALL PASS.** The one-VLM rule and the RCI baseline in P2 close the open items.
  Minor wording note: the tag says "vision arm API" while P1 chooses between local and API; the
  text is consistent enough.

Closed: P820 R4 (IDEA 10), P410 R7 and F (IDEA 08), P233 R7 and F (IDEA 19), P250 R7 (IDEA 20),
P152 F (IDEA 09), P261 F (IDEA 15), P762 F (IDEA 07), the RCI week (IDEA 20), and the
floor-risk note (IDEA 11).
Still open: P504 F (IDEA 02, call estimate) and P259 F (IDEA 18, no dollar figure and
unverified tau3 task counts).
The counts are my own arithmetic from the stated designs.
