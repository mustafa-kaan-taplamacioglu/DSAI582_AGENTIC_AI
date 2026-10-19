# The paper's results section

Spec: spec/personalized-health-financing.md (PA-1, PA-2) · Medium change · Status: approved 2026-10-19

## Goal

Write the Results section of the IEEE paper and compile it to PDF with tectonic (installed
2026-10-19, with Kaan's yes). Every table, figure and number in the section comes from a
committed result file, so regenerating gives identical output (PA-2).

The loop and planning figures of plan v2 (success by round, revisions by trigger, distinct
graphs) need statistics that `report.json` does not hold yet. They are read from the traces,
which git ignores, so `medivade report` computes them into `report.json`, which git keeps.
These statistics are descriptive and not in `prereg.md`; the paper says so.

## Files that change

**Loop statistics**
- `src/medivade/evaluation/loop.py` (new): read from one trace:
  - the rounds: one per Planner run, counted at each first Planner request;
  - the signal that ends each round: `infeasible` (the Planner reports no plan it made),
    `violations` (rules_check finds some), `rejected` (the patient counters or rejects the
    offer), or `accepted`;
  - the task graph the Orchestrator emitted, as step types and their edges (step ids are
    the model's own names, so they are mapped to types).
- `src/medivade/evaluation/report.py`: `RowResult` gains `loop: Loop | None`, holding:
  - tasks by rounds used, and successes by rounds used;
  - revisions by trigger: signals followed by a new round;
  - unanswered signals by trigger: signals at a stop, which is all P − feedback gets;
  - distinct emitted graphs per vertical (none for P − plan's fixed graph).

  Rows with no Planner (S, NoTools, R, R-gold) get `None`. `render` gains a loop table.
- `runs/results/test-v1/report.json` and `report.md`: regenerated. Every existing value must
  stay identical; only the `loop` fields are new.

**Paper generator**
- `src/medivade/evaluation/latex.py` (new): from a `Report`, writes LaTeX into
  `paper/generated/`.
  - **Tables:**
    - `table-main.tex`: per row, success with its Wilson interval, P − row with its
      Newcombe interval, the McNemar and Holm p-values, success by difficulty, cost,
      tokens and latency;
    - `table-kinds.tex`: success by kind and by seen and unseen phrasing;
    - `table-errors.tex`: failure stages, faithfulness, violation rate, escalation precision
      and recall, repeated offers;
    - `table-blind.tex`: the health-blind check;
    - `table-graphs.tex`: distinct graphs per vertical.
  - **Figures:** `fig-rounds.tex` and `fig-triggers.tex`, as pgfplots code.
  - **Numbers:** `numbers.tex`, one entry per number. The prose writes `\res{P.success}` (not `\num`, which siunitx defines), and
    an unknown key stops the compile with an error rather than printing nothing.
- `src/medivade/cli.py`: `medivade paper --results runs/results/test-v1 --out
  paper/generated`.

**Paper source**
- `paper/main.tex` (new): IEEEtran conference class. It holds only the sections that exist:
  the title and Results for now; the others are added as they are written.
- `paper/sections/results.tex` (new): the prose. Its subsections:
  1. the main comparison (primary test, Holm family, R-gold's ceiling);
  2. where rows differ: by kind and phrasing;
  3. the feedback loop and planning;
  4. failures and guarantees;
  5. run-to-run spread and cost.

  It reports and does not interpret; interpretation belongs to the Discussion.
- `paper/generated/*.tex`: committed generated output.
- `.gitignore`: `paper/*.pdf` and tectonic's build files. The PDF is built, not kept, until
  the final version.

**Tests**
- `tests/evaluation/test_loop.py`:
  - P's scripted runs from `tests/agents/test_system.py` (counter, violations, the same
    violations twice, four rounds, infeasible, single pass);
  - for each, the signals read from the trace equal P's own revision log
    (`memory.revisions`).
- `tests/evaluation/test_latex.py`:
  - regenerating from the committed `report.json` equals the committed `paper/generated/`;
  - a changed count changes the table;
  - `%`, `_` and `−` are escaped;
  - `results.tex` has no hand-typed result number (no `12.5\%`, no `185/200`), and every
    `\res{…}` key exists.

## Decisions taken in this plan (Kaan can overrule)

- **Figures: pgfplots, generated as text.**
  - The alternative is matplotlib, a new Python dependency with PDF output.
  - pgfplots needs no new package: tectonic already compiles it.
  - Its output is plain text, so the identical-regeneration test is a file comparison.
  - The fonts match the paper.
- **Where the loop statistics live:** in `report.json`, through `medivade report`. The
  alternative is a second file and a second command. One command keeps one home for the
  results.

## Order of work

1. `loop.py` and `test_loop.py`. **Check:**
   - the tests pass;
   - a mutant that misses `infeasible` fails them;
   - on the test traces, P's numbers match the scratch count of 2026-10-19 (P: tasks by
     rounds 30/128/12/17/13; solved within 1–4 rounds 157/167/184/185).
2. The report extension; regenerate. **Check:**
   - a script compares old and new `report.json`: every old value is identical;
   - `report.md` gains only the loop table.
3. `latex.py`, `medivade paper`, `test_latex.py`; generate `paper/generated/`. **Check:** the
   tests; a mutant that drops escaping fails them.
4. `main.tex` and `results.tex`; compile with `tectonic -X compile paper/main.tex`. **Check:**
   - no LaTeX errors;
   - every overfull box warning is read and fixed;
   - I read each PDF page and fix table widths and figure legibility.
5. The gate (pytest, mypy strict, ruff, ruff format); a fresh-context verifier against this
   plan; commits, one concern each; `.claude/updates.md`.

## Risks

1. **The loop counts are read wrongly from the traces (riskiest).** The figures would then
   be wrong without any error. Caught by:
   - comparing with P's own revision log on every scripted scenario;
   - the invariant that every round after the first follows exactly one signal.
2. **Regenerating `report.json` changes a pre-registered number.** Caught by the
   old-against-new comparison in step 2; any difference stops the work and comes to Kaan.
3. **The main table is too wide for IEEE columns.** It spans both columns (`table*`); the
   compiled PDF is read page by page.
4. **The prose overclaims.** P against S is not significant, and neither is P against
   P − plan. The text states both plainly, and Kaan reads it.
5. **Page budget:** the instructor's page limit is still unknown. The section aims at about
   1.5 pages plus tables, and tables can move to an appendix later.

## Proof

| Requirement | Proof |
|---|---|
| PA-2: every table and figure from result files | `test_latex.py`: regeneration equals the committed files |
| Loop statistics read correctly | `test_loop.py` against `memory.revisions`; the mutant fails |
| Pre-registered numbers unchanged | the old-against-new `report.json` comparison, output pasted |
| No hand-typed numbers in the prose | `test_latex.py` scan of `results.tex` |
| The section compiles and reads well | `tectonic` output; PDF pages read; Kaan judges the text |
