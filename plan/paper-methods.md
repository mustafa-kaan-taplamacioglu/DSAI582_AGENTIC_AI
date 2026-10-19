# The paper's problem, method and setup sections (§III–V)

Spec: spec/personalized-health-financing.md (PA-1, §2.1–2.8) · Medium change · Status: approved 2026-10-19

> **Note (2026-10-20):** Medivade has run in English since 2026-10-19 (`plan/english-system.md`).
> The evaluation is `eval-v2` (`prereg.md`); `eval-v1` was withdrawn and moved to the private
> repository `Medivade-v1-archive`.

## Goal

Write §III (problem formulation), §IV (method) and §V (experimental setup) of the IEEE paper,
plus Fig. 1 (the architecture). They describe the system as the code at tag `eval-v1` runs
it, not as the spec planned it. Where the two differ, the paper follows the code and says so.

## Known differences between the spec and the code (to state, not hide)

- **Graph re-planning.** Spec §2.3 says the Orchestrator may emit a revised graph after
  feedback. In the code it emits one graph per case, at the start (`system.py:637`).
  Revisions are new Planner rounds driven by the dispatcher's loop.
- **Duration penalty.** Spec §2.1's objective has a duration penalty. Its weight defaults to
  0; the Planner may set it, and the oracle uses 0 (`solver/model.py`, `oracle.py`).
- **Plain-Python dispatcher, not LangGraph** (spec §2.10).

## Files that change

- `paper/sections/problem.tex` (new), §III:
  - inputs; decision variables;
  - hard constraints; objective (cost of credit, then each relaxed preference's overshoot
    minimised first, last given up kept closest);
  - the question budget; the four actions.
- `paper/sections/method.tex` (new), §IV:
  - the agents and what each sees (the data boundary: health data reaches Clinical only);
  - the task graph and the dispatcher;
  - the eight typed tools;
  - the feedback loop and its stop rules;
  - the faithfulness check on explanations;
  - the trace.
- `paper/sections/setup.tex` (new), §V:
  - the task generator, verticals, difficulty and kinds, the seen and unseen phrasings;
  - the oracle and the independent checker;
  - the eight rows; the model and its limits;
  - the scoring rule; the statistics of the pre-registration; the tuning disclosure;
  - the budget.
- `paper/figures/architecture.tex` (new): Fig. 1, a hand-written TikZ diagram. It shows the
  agents, the tools, the data boundary and the feedback edges. It is not generated, since it
  holds no result.
- `paper/main.tex`: inputs the three sections before Results.
- `paper/refs.bib` (new): only the references these sections cite, for example ReAct,
  OR-Tools CP-SAT, Wilson, Newcombe, McNemar and Holm. Each entry is checked against its
  source before it is used, as `paper/litsearch.md` requires.
- `src/medivade/evaluation/latex.py` and `paper/generated/numbers.tex`: only if a section
  cites a result number, such as the spend. Design constants (200 tasks, 4 rounds,
  3 questions) are typed, as they are not results.

## Order of work

1. **A claims list.** Every factual sentence planned for §III–V, each with the file and line
   that shows it. Check: each claim is read in the code.
2. **The three sections and Fig. 1;** compile. Check: no LaTeX warning; PDF pages read.
3. **References:** each one opened at its source, then added to `refs.bib`. Check: tectonic
   runs BibTeX with no undefined citation.
4. **Checks:**
   - the gate;
   - the prose scan of `test_latex.py`, which already covers every file in
     `paper/sections/`;
   - a fresh-context verifier against the claims list and the code.

## Risks

1. **Describing the plan instead of the system (riskiest).** A methods section that says what
   the spec intended misleads the reader. Caught by the claims list with a file and line per
   claim, and by the verifier.
2. **Page budget.** The instructor's limit is unknown. The three sections aim at about two
   and a half pages including Fig. 1.
3. **Citations.** A reference cited from memory may be wrong. Caught by opening each source
   first.

## Proof

| Requirement | Proof |
|---|---|
| PA-1 §III–V present | the sections compile into `main.pdf` |
| Claims match the code | claims list with file:line; verifier report |
| References real and correct | each source opened; BibTeX log clean |
