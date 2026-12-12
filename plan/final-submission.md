# Finishing the submission while the local model runs

## Context

- **Where things stand:**
  - The six remote models are done, with their reports committed under `runs/results/models/`.
  - The local model (`qwen3-5-4b-local`, process group 61904) is in its P loop and runs until
    the cut-off, 2026-12-17 18:00.
- **Kaan's request:** don't wait for the local model. Finish everything else with the results
  we have, and add the local model's results when they arrive.
- **Deadline:** 2026-12-20, for three things: the GitHub link, a video of at most 5 minutes,
  and the IEEE paper.
- **What's left for the rubric:**
  - the paper still has nothing on the model study (WR-2);
  - the README has no study commands (WR-3);
  - `docs/rubric.md` has no row for the study;
  - the video outline;
  - the leftovers from October.

**Verified facts the plan rests on (checked 2026-12-12):**
- **The paper code can't go to `main` yet.** `guard.refusal` (`src/medivade/study/guard.py:43`)
  refuses once `src/` differs from the tag `eval-models` in an unlisted file. The local queue
  checks it before every run, so merging `feat/paper-models` (`latex.py`, `cli.py`) would stop
  the local model. The paper prose can't go to `main` either: it cites `models.*` keys, and
  `\res` raises a LaTeX error on an unknown key (`paper/generated/numbers.tex:3`). So all paper
  work happens on `feat/paper-models`, in the worktree `.claude/worktrees/paper-models`, which
  already has its `.venv`.
- **The branch and `main` touch different files.** Since the merge base `9e03373`, `main`
  changed `chat.py`, `tools/` and `tests/llm|study`. The branch changed `latex.py`, `cli.py`,
  `test_latex.py`, `test_cli.py` and `test_freeze.py`. So merging `main` into the branch will
  not conflict.
- **The local model's off run 0 is final now.** All 8 rows × 200 were done on 2026-12-12. In the
  prereg's order, its off repeats and blind check come only after both loops and the on
  condition, so the cut-off will very likely leave its off results as they are now. Only its
  loop's state can still change.
- **`study report` and `study compare` can run now, safely.** Neither checks the gate or takes
  an account lock (`cli.py` `_study_report`, `_study_compare`); both only read traces.
  `compare --cut-off` refuses while a condition that has runs has no report
  (`compare.py:174-177`). So the local model's off report is needed first.
- **`summary.json` holds nothing about the loops** (start and final held-out counts, kept edits,
  rounds, stop). This is in the committed `runs/models/<E>/improve-<p|s>/log.jsonl` files, as
  `start`, `round` and `end` records.

## Steps

### A. Numbers now (2026-12-12/13)

1. **The local model's provisional reports, on `main`:**
   - `uv run medivade study report --engine qwen3-5-4b-local --condition off`, and again with
     `--prefix dev`;
   - then `uv run medivade study compare --cut-off`, which lists local "on" as not run;
   - commit `runs/results/models/` under the launcher's `git.lock` (a `fcntl.flock`, as
     `git_commit` does), with a dated note in `prereg-models.md`: a provisional comparison for
     drafting, while the paper's numbers come from the cut-off run;
   - push.
2. **Merge `main` into `feat/paper-models`.** A merge, not a rebase, so the branch needs no
   force-push. Then run the four-command gate in the worktree.
3. **Loop keys (new; on the branch).** `latex.py` reads each model's `improve-<p|s>/log.jsonl`
   and writes:
   - the keys `models.<E>.loop.<p|s>.{start,final,rounds,kept,best,stop,cost}`;
   - `table-loops.tex`, with one row per model and system: start held-out, final held-out,
     rounds, edits kept, the best candidate reverted, stop.

   `best` shows the +4 ceiling: GLM P's round 4 reached 44 against a champion at 43 and was
   reverted. A loop that is still running is shown with its state at the time of the run. The
   test comes first, on a fixture log, and must be seen failing, with one mutant.
4. **Generate and compile.** In the worktree:
   - run `uv run medivade paper --study runs/results/models`;
   - add `\input{generated/numbers-models.tex}` to `main.tex`;
   - place the three tables: models, tests, loops;
   - `tectonic -X compile main.tex` must exit 0.

### B. Prose and docs on the branch (2026-12-13 to 12-16, one commit per section)

5. **`setup.tex`:**
   - the seven models, with their pinned hosts (DeepSeek on DeepInfra FP8) and the local
     12,384-token ceiling;
   - off and on; train and held-out;
   - the prereg, the tag, the caps, the cut-off.
6. **`method.tex`:**
   - the instruction files;
   - the Improver: one file per round, the digest of scored train failures, the +4 keep rule on
     50 held-out tasks, futility after 3 rounds, its rewrite of its own instructions every 3
     rounds, the code out of its reach;
   - S's loop.
7. **`results.tex`:** a subsection with the three tables. Every number comes from `\res{models.*}`.
8. **`discussion.tex`, threats:**
   - the +4 ceiling from 47/50, and deviation 2;
   - one held-out set of 50;
   - the Improver runs on the same model;
   - deviation 8, the adapter fix during the runs, with traces kept;
   - local `too_large` failures, by construction;
   - GPT-6 Luna's ledger as a lower bound, because of the cache-write undercount;
   - provider quantization;
   - deviations 1–14 in short.

   Also fix the overstated tariff sentence.
9. **`repro.tex`:**
   - the study's commands, the tag plus the listed fix `93d93d7`, the launcher, where the traces
     are;
   - fix 264 to 262 (line 19).
10. **The abstract, `intro.tex` and `conclusion.tex`:**
    - one or two sentences each on the study;
    - fix the overstated sentences at `conclusion.tex:5` and `results.tex:157`.
11. **`related.tex`:**
    - make the novelty paragraph match the proposal's checked wording; its 4 sources are already
      in `refs.bib`;
    - a short paragraph on self-improving instructions: `autoresearch` (already in `refs.bib`),
      plus at most 3 prompt-optimization works, each opened on its arXiv page before it is cited.
12. **README:**
    - the study's commands (WR-3);
    - the 7-minute demo becomes a **5-minute video outline with a script**.

    And `docs/rubric.md` gets the study's rows.

### C. At the cut-off (2026-12-17 18:00)

13. **Stop the local model** with `kill -INT -61904`, and record the deviation. If Kaan wants it
    to keep running for the viva, the merge waits, because a running model closes the gate.
14. **Final reports:**
    - `study report` for the local model's conditions (and dev, and on if it has runs);
    - `study compare --cut-off`;
    - commit `runs/models/qwen3-5-4b-local` too (its loop logs and rounds; the traces are
      ignored), check every `log.jsonl` line parses, and check no `'user_id': 'user_` is left
      in the queue logs;
    - commit and push.

    Without the loop logs on the branch, `medivade paper` lists the local model's loops as
    not run by the cut-off (added 2026-12-12, at step 3).
15. **Merge `main` into the branch again,** then:
    - run `medivade paper`;
    - diff the provisional `summary.json` against the final one;
    - write the local-only sentences (its loop's state);
    - reread every sentence that reads a significance, since Holm's correction depends on the
      whole family.
16. **Merge the branch into `main`:**
    - the gate on `main`, `tectonic`, push, and a read-back with `git ls-remote`;
    - then a fresh read-only checker (MS8) against the spec's WR and MS lines and this plan;
    - fix what it finds;
    - update `.claude/updates.md`.

### D. Kaan, 2026-12-18/19, submit by 2026-12-20

- Read the paper and review the wording.
- The author block (Kaan gives the name and affiliation).
- Record the video from the outline in step 12.
- Give the grader access to the repository (their GitHub username; Kaan adds them, or approves
  the `gh` command).
- `/security-review` on `8e827fc` and `fcd33f2` (Kaan types it).
- Submit.

## Decisions in this plan (my picks; object before approving)

1. The provisional numbers are committed to `main` now, and the cut-off run replaces them.
2. Merge rather than rebase, so there's no force-push.
3. Add the loop keys and table (step 3). Without them the paper can't cite any loop result,
   because the prose may not type a result number.
4. Related work: at most 3 verified prompt-optimization citations. The alternative is
   `autoresearch` alone.
5. **No page limit is known.** The paper has 10 pages now and will be about 12. If the
   instructor set a limit, tell me.
6. **Traces:** no release (they're 3.3 GB). `repro.tex` says they're kept locally. Releasing them
   stays Kaan's call.
7. **The account id in git history:** leave it (still open, Kaan's call).

## Risks (riskiest first)

1. **Paper code or prose landing on `main` before the local model stops.** It would close the
   gate, and the local model's next run would refuse (exit 2). Everything stays on the branch
   until step 16. My commits on `main` touch only `runs/` and `prereg-models.md`, and they take
   `git.lock`.
2. **Sentences written from provisional numbers that no longer hold.** The remote cells can't
   change, but Holm-adjusted values change if the family grows, for example if the local model
   reaches its on condition. Step 15 diffs the two summaries and rereads each such sentence.
3. **The time after the cut-off is short (2.5 days).** Everything except section C is done
   before 2026-12-17.
4. **A result typed by hand in the prose.** The scan misses bare integers. The MS8 checker greps
   for them.
5. **Power:** unchanged. The queue stops at 35% on battery.

## Verification

- **Code steps (3):** the test is seen failing first, then one mutant. The gate runs bare in the
  worktree: `uv run pytest -q`, `uv run mypy --strict src tests`, `uv run ruff check .`,
  `uv run ruff format --check .`.
- **Paper (4–11):** after each section, `tectonic -X compile main.tex` must exit 0 with no
  "Unknown result key". The page count is read from the PDF.
- **Cut-off (13–16):** the gate on `main` after the merge; `git ls-remote` shows the pushed
  head; the MS8 checker's report.
- **Throughout:** `guard.refusal` stays `None` on `main` until step 13. This is checked after
  each of my commits on `main`.
