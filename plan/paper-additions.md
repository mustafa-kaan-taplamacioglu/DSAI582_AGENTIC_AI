# The paper's last additions: the fixed pipeline across models, future work, the local model

**Status:** approved by Kaan on 2026-12-15. Done 2026-12-17: part A (`ac72dda`, `b8fb4be`), part B
(`e06a479`, `47fde6d`), and an independent read-only check whose fixes are `771a8a4`.

## Context

The paper is on `feat/paper-models` (worktree `.claude/worktrees/paper-models`, head `cabe1a7`).
It waits for the local model to finish so it can merge. Kaan decided on 2026-12-15:

- **The local model runs to the end.** Its queue (off repeats, then blind, then its reports) is
  expected to finish around **2026-12-16 18:00**, a day before the cut-off. No early stop and no
  deviation.
- **Add the fixed-pipeline finding as a small generated table and a paragraph.** On every one of
  the six models other than Haiku, P−plan (the same agents with one fixed graph, without the
  Orchestrator's per-case graphs) solved more test tasks than P. Today the paper shows P−plan only
  for Haiku.
- **Add a concrete future-work paragraph.**
- **Add the local model's sentences once it finishes.**

The finding, from the committed reports (off condition, test run 0; the Holm adjustment is over
each model's own seven comparisons of P with the other rows):

| Model | P | P−plan | P − P−plan | Holm p (within the model) |
|---|---|---|---|---|
| Haiku 5.5 (eval-v2) | 88.0 | 85.0 | +3.0 | 0.690 |
| GPT-6 Luna | 84.5 | 87.0 | −2.5 | 0.506 |
| DeepSeek-V4.1-Flash-1017 | 87.5 | 92.0 | −4.5 | 0.078 |
| MiMo-V2.6-Flash | 82.0 | 89.5 | −7.5 | **0.033** |
| Qwen3.8-Flash | 75.0 | 75.5 | −0.5 | 1.000 |
| GLM-5.3-Flash | 82.0 | 89.5 | −7.5 | **0.040** |
| qwen3.5:4b (local) | 29.5 | 44.0 | −14.5 | **0.0015** |

**Boundaries:**
- No model runs.
- No `src/` change on `main` until the local queue ends: the study gate would refuse it.
- Every number in the prose is a `\res` key; the prose scan test enforces it.
- Nothing about the video goes into this plan.

## Files that change (all on the branch until step B6)

- `src/medivade/evaluation/latex.py`:
  - **New** `Transfer` (Frozen): engine, P's and P−plan's success, the difference with its
    interval, p, and Holm p.
  - **New** `read_transfer(study, summary, main)`:
    - each reported off cell's `<study>/<engine>/off/report.json`, read with the existing
      `Results` model;
    - Haiku's off cell from eval-v2's report (`main`, already loaded), as `study compare` does;
    - refuses a missing report, and a report without a `P-plan` comparison.
  - **New** `transfer_numbers`, giving `models.<engine>.off.PvsPplan.{diff,ci,p,holm}`.
    P−plan's success key already exists (`models.<engine>.off.P-plan.success`).
  - **New** `table_transfer`: Model | P | P−plan | P$-$P−plan [95% CI] | Holm $p$, in the
    summary's model order.
  - `generate_models` writes `table-transfer.tex` and merges the new keys. Reuse `pct`,
    `points`, `pvalue`, `_ci`, `_tabular`, `tex`, `_model` and `_engines`.
- `src/medivade/cli.py` `_paper`: load `report.json` once, before the study's files, and pass it
  to `read_transfer`. A `ValueError` still exits 2 with "refused".
- `tests/evaluation/test_latex.py`: tests sized like the loop and cost tests next to them:
  - the keys hold each model's difference, interval, p and Holm p;
  - the table has one row per model in order, with Haiku's from eval-v2;
  - a missing report is refused;
  - a report without a `P-plan` comparison is refused.

  Each new test must first be seen failing on a mutant.
- `paper/sections/results.tex` (`sec:results-models`):
  - a new paragraph, **P against the fixed pipeline**, and `\begin{table}` with
    `\input{generated/table-transfer.tex}`;
  - it says the direction holds on all six; the difference is significant within its model's own
    family for MiMo, GLM and the local model; Haiku is the only model where P is ahead; and the
    comparison is outside the study's two confirmatory families and not adjusted across models.
    It never says "systematic".
- `paper/sections/discussion.tex`, "Across models, the single agent keeps up": two sentences.
  - The fixed pipeline keeps the same agents' prompts and drops only the Orchestrator's per-case
    graphs, so the finding narrows the "prompts tuned on Haiku" reading to the Orchestrator's
    graphs.
  - Untested, as the paragraph's other readings are.
- `paper/sections/conclusion.tex`:
  - one clause on the fixed pipeline;
  - the closing future-work sentence becomes a short **Future work** paragraph (no numbers), each
    item tied to our evidence:
    1. real requests and a person in the patient's place, through the app's live mode;
    2. the fixed pipeline as the default, with a task graph only when a case needs one;
    3. an Orchestrator that re-plans after feedback;
    4. self-improvement that re-measures the champion, decides on more held-out tasks with a
       paired test, and edits with a stronger model;
    5. harder tasks and an equivalence test, so "no difference" can be told from "too little
       power";
    6. an S that sets the action in code, to test where its commonest failure comes from;
    7. token counts from the model's own tokenizer.
- `plan/paper-additions.md` on `main`: this plan, committed after approval.

## Order of work

**A. Now, while the local queue runs (about 2.5–3 h)**
1. Write the tests and see each fail on a mutant. Then build `read_transfer`, `transfer_numbers`,
   `table_transfer` and the `cli.py` wiring until the tests pass.
2. Run `uv run medivade paper` on the branch. Check that each row of `table-transfer.tex` matches
   the table above.
3. Write the prose (results, discussion, conclusion).
4. Run the full gate (four commands), `tectonic` (no overfull box; record the page count).
   Commit one concern per commit (`feat(paper): ...`, `docs(paper): ...`). Push the branch.
5. Update `.claude/updates.md` on `main`: the decisions of 2026-12-15 and where this plan stands.

**B. When the local queue ends (expected 2026-12-16 around 18:00; replaces steps 13–15 of
`plan/final-submission.md`)**
1. Wait for `queue done` in `runs/models/queues/local.log`. The launcher writes the local reports
   and commits them.
2. Check the launcher's commit:
   - every `log.jsonl` line parses;
   - no `'user_id': 'user_` in the queue logs;
   - push it.

   No stop and no deviation are needed.
3. Run `uv run medivade study compare`. Every run finished, so no `--cut-off` is needed. If it
   refuses, read why before anything else. Then commit and push `runs/results/models/`.
4. Merge `main` into the branch (never rebase) and run `medivade paper`:
   - diff the provisional `summary.json` against the final one;
   - check that the transfer table's local row did not move;
   - reread every sentence that reads a significance.
5. The local model's sentences:
   - `results.tex`, "The local model": both loops ended by futility with no edit kept (`\res`
     keys from the loop logs: start and rounds). The candidates were refused before measurement,
     mostly because a rewritten file did not keep its first line, and some because the request was
     over the estimated ceiling. So its on condition was skipped (deviation 2).
   - `discussion.tex`, self-improvement: the local Improver produced no valid edit in either loop,
     which fits "a weak model may also be a weak editor".
   - `setup.tex`, the `% Recheck` sentence: every run finished before the cut-off fixed in
     advance.
   - `discussion.tex`, the `% Recheck` threats item: neither loop kept an edit, so its on
     condition was skipped. Remove both `% Recheck` comments.
   - The captions of Tables VII and VIII: drop "not run by the cut-off" and "cut off" if no cell
     or loop shows them any more.
6. Merge the branch into `main`. Run the gate on `main` and `tectonic`; push; read back with
   `git ls-remote`.
7. A fresh read-only checker (the `verifier` agent) against this plan, `plan/final-submission.md`
   and the reports: every new number and every significance claim. Fix what it finds.
8. Update `.claude/updates.md`. Rebuilding the video is outside this plan.

**C. Kaan:** read the paper and submit before 2026-12-20.

## Risks (riskiest first)

1. **Overclaiming the finding.** Six of six in direction is not a cross-model test, and only
   three are significant, within their own families. The prose says exactly that. The final
   checker reads every significance sentence against the reports.
2. **New code in the last week.**
   - Mitigations: tests seen failing on mutants, the full gate, and the checker.
   - The code reads only committed reports, and it refuses rather than guesses when a report or
     comparison is missing.
3. **The local report rewritten at the end could move the local row.** Run 0 is complete, so it
   should not. Step B4 diffs it, and the prose cites keys, so any change flows into the text.
4. **Length:** 14 pages now, about +0.5 page in all. The page limit is unknown (an open question).
5. **The local queue stops or fails before it ends** (power, the lid). Then the cut-off rules of
   `plan/final-submission.md` steps 13–14 apply as written, with a dated deviation.

## Verification

- The new tests are seen failing on mutants first, then passing.
- The gate on the branch and on `main`, each command run bare, with its output pasted:
  - `uv run pytest -q`;
  - `uv run mypy --strict src tests`;
  - `uv run ruff check .`;
  - `uv run ruff format --check .`.
- `uv run medivade paper` writes `table-transfer.tex`, and its rows equal the table above.
- `tectonic paper/main.tex` exits 0 with no overfull box; record the page count.
- The prose scan test passes: no typed result number, and only known keys.
- At the end:
  - the summary diff;
  - `git ls-remote` equal to `HEAD`;
  - the checker's report, with each finding fixed or listed.
