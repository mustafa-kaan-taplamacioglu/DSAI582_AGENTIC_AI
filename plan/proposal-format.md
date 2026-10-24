# The proposal in the instructor's format, with the model study as a further development

Spec: Medium change, no spec · Status: approved 2026-10-24, including the test change

Kaan's request (2026-10-24):
- rewrite `paper/proposal.tex` into the instructor's six-part proposal format;
- up to 3 pages;
- add the model study (`intent/model-study.md`) as a further development;
- all of this before Kaan asks the instructor about the proposal.

The format, as Kaan pasted it:
1. Project title
2. Introduction and literature review
3. Proposed methodology and rationale
4. Proposed dataset
5. Expected results
6. References

## Where the current text goes

The current proposal has one section per item of the course's project brief (eight items). The
new format has no place for them by name, so they become the subsections of section 3. A grader
still finds each rubric item under its own heading.

| Now | In the new format |
|---|---|
| Title | 1. Title, sharpened to name the approach: "Medivade: A Multi-Agent Planner with a Constraint Solver for Rule-Compliant Healthcare Payment Plans" |
| Abstract ("answers the eight items of the brief") | Dropped. The format has no abstract, and the text points at the brief's items. |
| (none) | 2. Introduction and literature review: the problem and why it matters, from `sections/intro.tex`; prior work and the gap, from `sections/related.tex`, citing only keys already in `refs.bib` |
| VI Problem Formulation | 3.A Problem formulation |
| I Reasoning and Planning Pipeline, with Fig. 1 | 3.B |
| II Tool Integration | 3.C |
| III Execution and Feedback Loop | 3.D |
| IV Quantitative and Task-Based Evaluation, V Comparison with Baseline Systems, and VII's protocol | 3.E Evaluation and baselines, with Table I |
| VII Methodology, first part (what language models do and what code does) | 3.F Rationale: why these methods, each tied to the literature in section 2 |
| (none) | 3.G Further developments: the model study, planned and not yet approved |
| IV's task description | 4. Proposed dataset: the synthetic task set (source, contents, access, preparation, why it suits) |
| VIII Results and Discussion | 5. Expected results: how success is measured; the results to date, through `\res` keys; what the model study is expected to show; challenges and limitations |
| Bibliography | 6. References: `refs.bib` plus the dataset's sources |

**What 3.G and section 5 say about the model study** (from `intent/model-study.md`, nothing
beyond it):
- **The engines:** six more, run one at a time: GPT-6 Luna, DeepSeek-V4.1-Flash-1017,
  MiMo-V2.6-Flash, Qwen3.8-Flash, GLM-5.3-Flash, and Qwen3.5 4B running locally.
- **The protocol:** eval-v2's, with nothing changed but the engine. That means the same rows,
  three runs of P and S, the health-blind check, and the same tests.
- **The output:** a seven-model comparison.
- **Expected results:** no direction is predicted. The study asks whether the P-versus-S
  result, the ablation gaps and the failure stages hold across models.
- **Challenges:**
  - adapters that have never made a real call;
  - tokenizers that change cost;
  - provider data policies;
  - one model that cannot switch thinking off;
  - the local model's 16k context and its speed.
- **Status:** the section says plainly that the study is planned and awaits approval. No
  result of it is stated.

**Dataset section, facts from the repo:**
- **Tasks:**
  - 200 test tasks (40 easy, 70 medium, 90 hard), 22 dev, 20 pilot and 20 health-blind cases,
    in `data/tasks/*.jsonl`;
  - built by a seeded generator from 10 templates in 5 verticals;
  - seen and unseen phrasings;
  - a hidden truth for the oracle.
- **Prices:** dental prices from the TDB 2026 tariff; the others ours (`data/catalog/prices.toml`).
- **Rules:** the financing rules with their legal sources (`data/rules/FACTCHECK.md`).
- **Access:** `medivade tasks generate`, plus the release asset for the traces.
- **Why synthetic:** no public dataset has this task, and synthetic data keeps real health data
  out (KVKK).

## Files that change

- `paper/proposal.tex`: rewritten as above. Its header comment changes from "at most two pages,
  one section per item of the brief" to the new format.
- `paper/refs.bib`: new entries only for the sources section 4 names, each opened at its URL
  from `FACTCHECK.md` or `prices.toml` before it is added:
  - the TDB 2026 tariff;
  - Law 6502;
  - the BDDK decision on terms by amount (11152).

  Regulation 29363 is already in the file.
- `tests/evaluation/test_latex.py`: **needs Kaan's yes.** The typed-number scan reads the "5.3"
  in "GLM-5.3-Flash" as a result number. The proposed fix:
  - Put `GLM-` next to the existing `Haiku~` exception, so that a model version is not read as a
    result.
  - Add one assertion that "GLM-5.3-Flash" passes the scan, and one that a bare 5.3 is still
    caught.
- `paper/proposal.pdf`: rebuilt.
- `README.md`: "Build the two-page proposal" becomes "Build the proposal".
- `.claude/updates.md`: the log entry.

## Order of work

1. Open each new reference at its source and add it to `refs.bib`.
   - Check: each URL resolves, and the title matches the entry.
   - bddk.org.tr omits its intermediate certificate. Fetch GlobalSign's certificate and verify
     against it; never use `-k`.
2. Change the scan's exception.
   - Check: the new assertions fail before the change and pass after it.
   - Check: the existing scan test still catches 0.690, \$0, 22.7 and "85 times".
3. Rewrite `proposal.tex` section by section, following the table above.
   - Check: `tectonic -X compile proposal.tex` exits 0, with no undefined reference or citation.
4. Fit it to the pages.
   - Check: the body is at most 3 pages, read from the PDF itself. Kaan decided on 2026-10-24
     that the references do not count toward the 3 pages and may run onto a fourth. Measured
     cuts could not bring the references within 3 pages without losing the equations or the
     limitations.
   - Look at every page rendered as an image: the figure, the table and the equations are in
     place, with nothing overflowing.
5. The README line.
6. The gate: `uv run pytest -q`, `uv run mypy --strict src tests`, `uv run ruff check .` and
   `uv run ruff format --check .`, each with its own exit code.
7. A fresh read-only verifier compares every claim in the new proposal with the paper,
   `runs/results/test-v2/report.json` and `intent/model-study.md`, and reports any claim stronger
   than its source. A verifier found five such claims in the proposal on 2026-10-19.
8. Commit and push. Kaan reads the PDF before it goes to the instructor.

## Risks

1. **The rewrite claims more than the evidence. This is the riskiest part.** Moving text between
   sections invites summary sentences that overstate, as happened on 2026-10-19.
   - Caught by: the verifier in step 7, and by every number staying a `\res` key.
2. **The model study reads as done or approved.**
   - Caught by: section 3.G and section 5 stating that it is planned and not yet approved, and
     the verifier checking that no result of it is claimed.
3. **The scan exception hides a real typed number.**
   - Caught by: the exception matching only the text `GLM-` before a version, and the
     assertion that a bare decimal is still caught.
4. **The rubric items become hard to find.**
   - Caught by: each of the brief's eight items keeping a subsection heading of its own in
     section 3 or 5.
5. **More than 3 pages.**
   - Caught by: the page count in step 4. Before any content is cut to fit, Kaan sees what would
     go.
6. **A new reference that does not say what we cite it for.**
   - Caught by: step 1, where each source is opened before it is added.

## Proof

| Requirement | Proof |
|---|---|
| The six headings, in the format's order | `grep` of the `\section` lines in `proposal.tex` |
| The body in at most 3 pages; the references may follow | the page on which the references begin, from the PDF |
| It builds cleanly | tectonic's exit code; no undefined reference or citation in its log |
| Every result is a `\res` key, and no number is typed | `tests/evaluation/test_latex.py` passes, and its new assertions were seen failing first |
| The model study is described, as planned work only | the verifier's report |
| Nothing else broke | the gate's four commands and their exit codes |
| It looks right | every page looked at as an image |
