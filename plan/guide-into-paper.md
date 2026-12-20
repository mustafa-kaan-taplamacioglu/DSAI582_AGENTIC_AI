# Plan: the project guide's content in the paper and the README

Status: approved by Kaan 2026-12-20 (full plan, with the generated tables); building.

## Request

Kaan (2026-12-20): the instructor wants the paper, the app and the GitHub page easier to
understand. Bring the content of the combined project guide (44 pages, written from the repo at
`c563fea`) into the paper, in the places where the paper's flow puts it, with no repetition and in
IEEE form. Do the same for the README. Leave out the likely questions, the feedback session, the
talk plan and demo script, and anything that is a task for Kaan. When done, the paper covers both
its present content and the rest of the guide.

## What stays out, and why

- The talk plan and demo script; the likely questions with their answers; the "a likely
  question" boxes; "an honest answer for the instructor"; "what to present as the inference
  layer": Kaan's exclusions. Facts that appear only inside an answer are kept (listed below).
- Notes about the documents themselves: "what changed since the two earlier documents", reading
  notes, the sources box, the addendum's list of paper and video edits, and the timeline's
  feedback-session entry.
- Figures that redraw a table the paper already has: the success bars and the forest plot (Table
  I), the model bars (Tables VII and VIII), the loop dot plot (Table IX), the case-journey strip
  (Fig. 1 plus the new graph figure). These would repeat numbers.
- A glossary section: each term gets defined where the paper first uses it instead (checked term
  by term: typed tool, guards, red flag and KKDF/BSMV are the ones missing now).
- Lines of code per package: one sentence with a rounded total and the finding that measurement
  outweighs the agents, not a chart.
- Facts the code does not support: every fact below is checked against the code or the committed
  result files before it is written; a claim that fails is dropped and named in the summary.

## What goes where in the paper

| Guide | Now in the paper | Change |
|---|---|---|
| The four financing products; the applicant form's fields; taxes on interest | "financing products", "financial profile", "taxes included" | III: name the four products, the form's fields, KKDF and BSMV |
| Agent table: what each produces; violations name their rule; memory filled from tool state | bullets without these | IV-B: add to the bullets |
| The fixed task graph and the graph schema (after, when, unless) | prose only | IV-C: a new figure of P-plan's graph |
| Typed errors; `plan_propose` | not said | IV-D: one sentence each |
| Solver: one worker, seed 0, deterministic time limit | "one worker with a fixed time budget" | IV-D: complete it |
| The LLM layer: one client; ceiling, budget guard with default deny, retries, adapters, ledger, trace; model as configuration; no inference engine of our own; OpenRouter flags; Pi/MCP bridge not used | mostly absent | IV: new subsection "Calling the models"; harness table gets a row for it |
| App: localhost only, no usage statistics, test tasks closed, its own cap; one live check per model after the study | absent | IV-H: one or two sentences, marked as outside the evaluation |
| The eight rows and the parts each has; what each measures | bullets | V-C: an unnumbered matrix (row by part: LLM, several agents, task graph, tools, solver, loop, hidden truth) |
| The runner is the only code that reads the truth (a test enforces it); end reasons | "the hidden truth the agents never see" | V-B: one sentence |
| Escalation precision and recall; `too_large`, `model_error`; why McNemar (paired) | used, not defined | V-D: define |
| How the unseen phrasings were written (Gemma, if the code confirms it) | not said | V-A: one sentence, only if confirmed |
| The models: host, precision, price per million tokens, thinking | prose | V-G: an unnumbered table generated from `engines.toml` (unchanged since `eval-models`, checked) |
| Every row on every model; P beat P-feedback and P-solver within every model's family (checked: all seven, Holm < 0.05); R beat P on the local model; P's failure stages, S's action labels, faithfulness, latency and spend per model | P, S and P-plan only | VI-F: a new Table XI generated from each model's off and on report and the ledgers, with a paragraph |
| Haiku's P-S Holm 0.690 in Table I and 0.835 in Table X | both shown, not explained | VI-F: one sentence |
| Spend: all ledgers 81.08 USD; six remote models 55.29 USD under caps of 317 USD (checked) | per-row costs only | VIII: a cost paragraph, from generated keys |
| What P buys: guarantees by construction (no LLM writes an amount, code sets the action, the note reaches Clinical alone), none of which S has | faithfulness and negotiation | VII-A: add the guarantees; the solver's and the loop's value holds on every model |
| Code layout and tooling (packages, Python 3.12, uv, pydantic, OR-Tools, Streamlit, statsmodels; three tags) | absent | VIII: a "The code" paragraph |
| Abstract, introduction, conclusion | | one clause each for the ablations holding on every model |

Numbering: every new table before Results is unnumbered and inline, as the harness table is, so
the results table stays Table I. The new numbered table comes after Table X, so no table number
changes. The new figure in Method moves the results figures from 2 and 3 to 3 and 4.

## What goes where in the README

- **At a glance** (new, near the top): the problem, the design in one paragraph, the five
  findings, Table I in Markdown, and P and S on the seven models.
- **How it works** (new): the architecture figure as an image cropped from the paper's PDF
  (`docs/architecture.png`), the agents table (sees, tools, produces), the four actions, a case's
  steps.
- **The rows** (new): what each row has and what it measures.
- **Reading the results** (new): a short key of the metrics.
- **Where each part lives** (new, beside Layout): harness part to file.
- **The models**: the engines with host and price (merged with the engines line of Commands).
- **Quick start**: a note that a shallow clone fails the tests that read the tags (count measured
  first).

## Files that change

- `src/medivade/evaluation/latex.py`: `table-engines.tex`, `table-models-rows.tex`, the new
  `models.*` keys (other rows' tests within each model, failure stages, faithfulness, latency,
  spend) and `spend.*` keys from `runs/spend/`.
- `tests/evaluation/test_latex.py`: a test for each new output, seen failing first.
- `paper/generated/*`: regenerated with `uv run medivade paper`.
- `paper/sections/{problem,method,setup,results,discussion,repro,conclusion,intro}.tex`,
  `paper/main.tex` (abstract), `paper/figures/` (the graph figure).
- `README.md`, `docs/architecture.png`, `docs/rubric.md` where a section name moves.
- `.claude/updates.md`.

## Order of work

1. Verify the guide's code claims (a read-only check is running).
2. Generator and tests; regenerate; gate.
3. Paper text, section by section; build with tectonic; look at each changed page.
4. README and the image.
5. A fresh-context read-only check of the new paper text against the code and result files.
6. Gate, push, CI on `main`, move the tag `submission`, rebuild and replace the release PDF,
   update the release notes, read everything back signed out.

## Risks

- **Time.** Due tonight. Steps 2–4 are the bulk. If time runs short, ship what passed the gate
  and say what is left; the tag moves only to a commit with green CI.
- **Page count.** 15 now, about 17–18 after. The page limit is still unknown.
- **The riskiest step** is the generator: `test_the_committed_files_are_what_report_json_gives`
  regenerates every file, so a new output that differs on CI's platforms would fail the gate
  there. The new outputs read only committed JSON and TOML, no solver.
- A guide claim the code contradicts would put an error in the paper; step 1 and step 5 guard
  against it.

## Proof

- The four-command gate, pasted; each new test seen failing on a known-bad input.
- `tectonic -X compile main.tex`: exit 0, no overfull box, the page count; the changed pages
  rendered and looked at.
- The README read back from GitHub after the push; the image loads.
- CI green on all three OSes; the tag at the final commit; the release PDF's sha256 read back
  signed out.
