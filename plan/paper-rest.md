# The rest of the paper: abstract, introduction, related work, discussion, reproducibility, conclusion

Spec: spec/personalized-health-financing.md (PA-1) · Medium change · Status: approved 2026-10-19

> **Note (2026-10-20):** Medivade has run in English since 2026-10-19 (`plan/english-system.md`).
> Where this plan says Turkish (requests, questions, explanations, the scorer), read English.
> The evaluation is `eval-v2` (`prereg.md`); `eval-v1` was withdrawn and moved to the private
> repository `Medivade-v1-archive`.

## Goal

Complete the IEEE paper that PA-1 asks for. §III–V and the Results exist, and §III–V wait for
their verifier. This piece adds:
- the abstract;
- §I introduction;
- §II related work;
- §VI discussion;
- §VII reproducibility;
- §VIII conclusion;
- a checklist test that the paper has every section PA-1 names.

## Files that change

- `paper/sections/intro.tex` (new):
  - the problem: Turkish patients paying for out-of-pocket care in instalments, under rules;
  - why agents: requests in Turkish, hidden preferences, rules that bind;
  - the question: does a multi-agent planner with a solver and a feedback loop beat a single
    tool-using agent and simpler baselines;
  - the contributions, stated as what was measured.
- `paper/sections/related.tex` (new). LLMs with solvers (Hao et al. 2025; LLM-Modulo), planning
  benchmarks (TravelPlanner), single against multi-agent (Kim et al.; Tran and Kiela), failure
  taxonomies (MAST), preference elicitation (PrefEval), information-flow control for agents.
  - **Every source is re-opened before it is cited**, as `paper/litsearch.md` requires. Many
    were seen only as snippets.
  - The gap is worded as litsearch.md prescribes ("to our knowledge… we do not find…"), never
    "first".
- `paper/sections/discussion.tex` (new):
  - **What the results say.** P and S are level overall but fail differently: P at the
    pathway, S at the action label, which P sets in code. The loop and the solver carry P's
    margin over its ablations; the graph does not, so the evidence on planning is weak.
  - **A case study:** `test-000`, the trace in `docs/rubric.md`, with its Turkish lines
    translated.
  - **Threats to validity:**
    - synthetic tasks and a rule-based patient;
    - one model;
    - tuning on dev and the pilot, and the pilot rule Kaan amended;
    - unseen phrasings that `catalog_search` may still match;
    - the descriptive, post-hoc loop statistics;
    - the "Viol." metric's definition.
  - **Ethics:** KVKK and health data kept from Credit; not financial advice; a human reviews
    red flags.
- `paper/sections/repro.tex` (new):
  - the model ID; the run dates (from the traces);
  - the tag `eval-v1` and the commit of each deviation;
  - where the prompts live;
  - the cost per row, from `report.json`;
  - the commands that rebuild every table offline.
- `paper/sections/conclusion.tex` (new); the abstract in `paper/main.tex`.
- `paper/refs.bib`: the related-work entries, each checked.
- `src/medivade/evaluation/latex.py`: only if the new prose cites a result number that
  `numbers.tex` lacks. Example: the run dates, if they are taken from the files.
- `tests/evaluation/test_latex.py`: the PA-1 checklist. `main.tex` must input the eight
  sections in order, plus an abstract. It must fail on a `main.tex` with one section removed.

## Order of work

1. **Related work.** Re-open each source, record what was checked in `paper/litsearch.md`,
   then write the section. Check: every cited key has a "Claude" check row.
2. **The discussion and the case study.** The interpretations are mine, so they are marked as
   such and Kaan reads them. Check: every number is a `\res` key.
3. **The introduction, reproducibility, conclusion and abstract.** Check: tectonic compiles
   with no undefined reference.
4. **The PA-1 checklist test.** Check: it is seen failing on a `main.tex` with one section
   removed.
5. **A fresh-context verifier** on all new prose against the code, `report.json` and the
   sources. Then commits and `.claude/updates.md`.

## Risks

1. **Citing a source from a snippet (riskiest).** Caught by step 1: no key without a recorded
   check.
2. **The discussion overclaims.** P against S is null, and P against P − plan is null. The text
   says so first, and the verifier checks it.
3. **Page limit unknown.** The draft may run past 8 pages. Reproducibility can move to an
   appendix.

## Proof

| Requirement | Proof |
|---|---|
| PA-1: every section present | the checklist test, seen failing on a known-bad `main.tex` |
| Citations real | the check rows in `paper/litsearch.md` |
| No typed result numbers | `test_latex.py` prose scan over all sections |
| Builds | tectonic log with no errors or undefined references |
