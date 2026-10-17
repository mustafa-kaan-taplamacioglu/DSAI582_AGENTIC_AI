# Plan: 20 final-project proposals → `proje_onerileri.pdf`

## Context

Kaan asked for:
- a full understanding of the DSAI 582 final-project rubric;
- 20 project ideas, each explained;
- `proje_onerileri.pdf`: exactly 10 pages, with each idea taking exactly half a page;
- an independent check that every idea meets every rubric requirement.

The ideas must be designed and planned to earn full marks.

The rubric is three headings with eight bullets and nothing else, so no design can guarantee a
grade. "Designed for full marks" is defined below as a checklist, which is my reading of the
rubric. Every idea must meet every item, and the checker grades against it.

## Rubric → acceptance checklist per idea

| ID | Rubric bullet | What "strong" means here (my interpretation) |
|---|---|---|
| R1 | Reasoning/planning pipeline | An explicit planning step (decomposition, plan-then-act, search), not a single prompt |
| R2 | Tool integration | ≥2 real tools (API, code execution, retrieval, simulator, validator) with defined I/O |
| R3 | Execution and feedback loop | Agent acts, observes a real external signal (error, test, validator, env reward), revises; explicit stop condition |
| R4 | Quantitative / task-based evaluation | Public benchmark or reproducible task set, named automatic metric, sample size, uncertainty (CI or seeds) |
| R5 | Comparison with baselines | ≥2 baselines, ≥1 from published work (the closest prior work where possible), plus ≥1 ablation of the key component |
| R6 | Problem formulation | Task defined (input, output, objective), closest prior work named, a falsifiable research question |
| R7 | Methodology | Components named precisely enough to reproduce (model, tools, budgets) |
| R8 | Results and discussion | Beyond the headline number: cost (LLM calls/tokens), error-analysis categories, limitations/ethics |
| F | Feasibility | Solo, ~9–10 project weeks, Apple M2 16 GB, data downloadable without credentialing delays |

## Half-page template (every line maps to a checklist item)

Header: `#`, title (★ = top pick), tags `[course module] [domain] [model: local ≤8B OK / API needed] [setup light/med/heavy] [risk low/med/high]`

1. Problem, closest prior work, research question — R6
2. Planning pipeline — R1
3. Tools — R2
4. Feedback loop & stop condition — R3
5. Data & metrics (dataset version, size, metric, CI) — R4
6. Baselines & ablation — R5
7. Paper: formulation, tables/figures to report, error analysis, cost — R7, R8
8. Plan: milestones in project weeks P1–P9, riskiest step first — F
9. Risks & mitigation — F

Cost is given as approximate LLM-call counts (dataset size × runs × steps), not dollars. I did
not check current API prices.

## The 20 ideas (verified 2026-10-12 by a Plan agent; key claims re-checked by me)

Ordered by course module. Changes from the first draft:
- Dropped and replaced, because the comparisons are already published: Blocksworld self-critique
  (Stechly et al., ICLR 2025) and debate vs self-consistency (Huang et al.).
- Dropped: HoVer (heavy Wikipedia index, overlaps #12) and DABench (overlaps #3).
- Reframed: medical RAG into multi-agent (#9), because i-MedRAG (PSB 2025) already covers
  iterative RAG on MIRAGE.

**Tools and retrieval (wk 4–5)**
1. ★ **Clinical calculator agent** — MedCalc-Bench **v1.2** (v1.0 is "highly unreliable" per its card). Select calculator → extract parameters → run shipped Python calculator → unit/range/missing-value verifier → retry. Baselines: zero-shot, one-shot CoT, code-writing LLM; ablate verifier. `[healthcare][local OK][light][low]`
2. **Clinical-trial matching agent** — TREC Clinical Trials 2021/2022 + ClinicalTrials.gov API v2; criterion-level eligibility checks + ranking; NDCG@10, P@10. Baselines: BM25, TrialGPT (Nat. Commun. 2024). `[healthcare/decision support][API needed][med][med]`
3. **Text-to-SQL with schema tools and execution repair** — BIRD Mini-Dev (500), dev version stated (re-cleaned 2025-11-06); execution accuracy. Baselines: single-pass, few-shot CoT, published DIN-SQL-style; ablate repair loop and schema tools. Angle: small-model repair budget. `[decision support][local OK][light][low–med]`
4. **Financial numerical-reasoning agent** — FinQA (EMNLP 2021, MIT, test labels public); retrieve table rows/text → write program → execute → self-check. Baselines: FinQANet (61.24), Program-of-Thought. `[finance][local OK][light][low]`
5. **Agentic literature search** — LitSearch (EMNLP 2024; 597 queries, 64,183 papers); query reformulation + BM25/dense search + citation-graph tool; recall@5/@20. Baselines: BM25, dense, LLM-rerank from the paper. `[science][local OK][light][low–med]`
6. **Scientific claim-verification agent** — SciFact (EMNLP 2020) dev set (test labels hidden), 5,183-abstract corpus; decompose claim → retrieve → judge → re-query if evidence insufficient; label F1 + rationale F1. Baselines: VeriSci, MultiVerS, single-pass RAG. `[biomedical][local OK][light][low]`

**Reasoning and memory (wk 6–7)**
7. **Experience memory on ALFWorld** — 134 unseen games; no memory vs Reflexion vs ExpeL-style insight + trajectory retrieval; success rate. Apple Silicon needs an osx-64 (Rosetta) env. `[embodied text][local OK][med][med]`
8. **Long-term conversational memory agent** — LongMemEval (ICLR 2025, cleaned 2025 version); memory write/search/update tools + temporal query planning; accuracy by question type. Baselines: full-context, the paper's session-RAG. `[personal assistant][API for full-context arm][light][med]`

**Multi-agent (wk 8–9)**
9. **Hierarchical multi-agent medical QA with retrieval** — MedQA / MedMCQA / PubMedQA from MIRAGE; complexity router → specialist agents with textbook/StatPearls retrieval → moderator. Baselines: MDAgents (NeurIPS 2024), i-MedRAG, single-agent RAG; ablate routing and retrieval. `[healthcare][local OK][med][med]`
10. **Multi-agent supply chain (Beer Game)** — self-built simulator (Sterman 1989); tier agents with forecaster + what-if simulator tools and a message channel; total cost, bullwhip ratio. Baselines: base-stock policy, Sterman heuristic, centralised single LLM; ablate communication. `[operations][local OK][light][med]`
11. **Planner–coder–tester team with small local models** — LiveCodeBench, problems after the model's training cutoff; pass@1. Baselines: single-shot, Self-Debugging (ICLR 2024), MapCoder (ACL 2024). `[software][local OK][light][med]`

**Planning and orchestration (wk 10–11)**
12. ★ **Planning paradigms on multi-hop QA** — HotpotQA + MuSiQue with their own paragraphs as the local corpus; ReAct vs ReWOO vs LLMCompiler (+ replanning); EM/F1 vs tokens vs latency on ≤8B models. `[QA][local OK][light][low]`
13. **TravelPlanner under an equal budget** — validation split (180), official evaluator; ReAct vs LLM-Modulo critics (Gundawar et al. 2024) vs a solver-backed planner, all with one cheap model; final pass rate per LLM call. `[travel/decision support][API needed][med][med–high]`
14. **HPO agent that can call TPE as a tool** — YAHPO Gym surrogates; agent reads history, calls TPE or proposes its own config; normalised regret vs #trials. Baselines: random, Optuna TPE, LLAMBO. A negative result is a valid finding. `[AutoML][local OK][light][med]`
15. **Automated workflow search for small models** — AFlow-style (ICLR 2025) search over operator workflows with a Python executor; MATH / DROP subsets. Baselines: CoT, self-consistency, AFlow's published workflows. `[orchestration][local OK, slow][med][med–high]`

**Advanced (wk 12–13)**
16. ★ **Prompt-injection defences for tool agents** — AgentDojo (NeurIPS 2024 D&B, pip); planner/executor split (CaMeL-style) with cheap models; utility, utility-under-attack, attack success rate. Baselines: no defence, tool filter, spotlighting, PI detector. `[security][API recommended][light][low–med]`
17. **Clarify-or-act human-in-the-loop agent** — QuestBench GSM-Q (NeurIPS 2025) made interactive: calculator tool + `ask_user` to a simulated user holding the missing fact; accuracy vs #questions. Baselines: never ask, always ask, uncertainty threshold. `[HITL][local OK][light][low–med]`
18. **Policy-compliant customer-service agent** — τ²-bench (state the version, given the July 2026 regrade); add a policy-verifier step before each write action; pass^k. Baselines: the benchmark's tool-calling agent; ablate the verifier. `[automation][API needed][light][med]`
19. **Tool-augmented chart agent** — ChartQAPro (Findings ACL 2025; 1,948 Qs); crop/zoom, OCR, Python tools; accuracy by question type. Baselines: direct VLM, VLM + CoT. `[multimodal][API or slow local VLM][light–med][med]`
20. **Web GUI agent with observation ablation** — MiniWoB++ via BrowserGym (TMLR 2025); accessibility tree vs screenshot vs both, + reflection on failure; success rate. Baselines: the BrowserGym agents. `[automation/multimodal][text arm local][med][med]`

Reserves (if an idea fails the check): SpreadsheetBench, DABench, HoVer, CUAD, InterCode-Bash.

## Files

- `proposals/ideas.json` — the content, one record per idea, fields = template lines. Single source.
- `proposals/build_pdf.py` — standard library only, fully type-hinted:
  - JSON → HTML (A4, running header, two half-page boxes per page, sizes fixed in mm)
    → headless Chrome `--print-to-pdf` → `proje_onerileri.pdf`.
  - Exits non-zero and names the idea when a field is missing or empty, or when a box
    overflows its half page. Overflow is detected by a JS height check read back through
    Chrome `--dump-dom`.
  - Also exits non-zero when the page count is not 10.
- `proje_onerileri.pdf` — repo root, the deliverable.
- `proposals/requirements_check.md` — the checker's report, saved verbatim.
- `plan/project-proposals.md` — copy of this plan.

No new dependencies: Chrome, `pypdf` and poppler (`pdfinfo`, `pdftotext`, `pdftoppm`) are
already installed.

## Decisions and assumptions

- PDF language: **English** (Kaan chose it 2026-10-12).
- No cover page: 10 pages × 2 halves = 20 ideas. A one-line running header in the top margin
  (`DSAI 582 · Final-project proposals · n/10`) takes no space from the ideas.
- Assumed: a solo project with ~9–10 project weeks left; the semester start date is unknown.
  The hardware is Apple M2 16 GB, measured. LLM access is unknown, so every idea carries a
  model tag instead of assuming one.

## Order of work

1. Write `proposals/ideas.json` for all 20 ideas, in English.
2. Write `proposals/build_pdf.py`, then build. Fix overflow by tightening the text, never by
   setting the font below 9 pt.
3. Run the independent check (below). Revise failing ideas, rebuild, and re-check the changed
   ones.
4. Save the checker report, copy the plan into the repo, and give Kaan a Turkish summary with
   the top 3 picks.

## Verification

Build checks. Each check must be seen failing once on known-bad input:
- `python3 proposals/build_pdf.py` exits 0.
  - Known-bad: scratch copies of `ideas.json`, one with idea 1 three times as long and one
    with an empty field. Each must exit non-zero and name the idea.
- `pdfinfo proje_onerileri.pdf` reports `Pages: 10`.
- `pdftotext -f k -l k` for k = 1..10: page k contains the titles of ideas 2k−1 and 2k, and
  no other titles.
- Visual: render every page (`pdftoppm -r 80 -png`) and inspect each one for overlap, cut text
  and uneven halves.

Independent requirements check ("kontrol ettir"):
- A fresh-context `workflowpromax:verifier` agent runs the check. It has no Write/Edit tools
  and is told not to modify files.
  - It gets only the PDF text, plus the verbatim rubric and the checklist above.
  - For each idea × R1–R8 + F, it returns PASS/FAIL with a quoted line as evidence.
- It re-verifies on the web every named dataset, tool and paper: author, venue and year. Open
  items it must settle:
  - MedCalc v1.2 licence: CC-BY-4.0 or CC-BY-SA-4.0?
  - SciFact split sizes and licence.
  - LiveCodeBench venue and latest release.
  - CaMeL venue.
  - Whether AgentDojo supports local model endpoints.
  - Whether YAHPO Gym installs on arm64 with Python 3.12.
- Proving the checker can fail:
  - Its input includes one decoy idea that I write without baselines or a feedback loop.
  - The checker is not told which idea is the decoy.
  - Its verdicts count only if it fails the decoy on R3 and R5.
- Any FAIL: revise or swap in a reserve, rebuild, and re-check the changed ideas until all
  pass. If more than 3 ideas fail, stop and report to Kaan before continuing.

## Risks

- **Riskiest step — fitting the content into half a page.** Too little text weakens the
  rubric evidence; too much overflows. Mitigation: fixed field order, the overflow check fails
  loudly, and the length is tuned per idea.
- **Stale or wrong facts in the PDF.** Mitigation: they are checked twice, now and again by
  the checker at write time. Anything unverifiable is replaced or marked, never stated as fact.
- **My own checklist could be wrong.** If my reading of "strong" is wrong, all 20 ideas share
  the error. Mitigation: the checklist is at the top of this plan for Kaan to correct.
- **Chrome's screen layout could differ from its print layout.** The overflow check runs on
  the screen layout. Mitigation: sizes are fixed in mm, and the visual inspection is a second
  check.
- **Not a git repo, so nothing gets committed.** `git init` is still waiting on Kaan's answer.
