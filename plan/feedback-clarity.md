# Plan: a clearer paper and app after the instructor's feedback (2026-12-20)

**Why.** In the feedback session of 2026-12-20 (Kaan's report), the instructor asked for three
things to be clearer: the harness, Table I with the solver's part in it, and how a person uses
the app (an onboarding page), and for some additions. Kaan's notes from that session show the
questions a reader has: what the harness is in Medivade, what Table I's rows and columns mean,
what the solver gets and returns, what a user can do on each page, and whether a user can choose
the model. Deadline: tonight, 2026-12-20, about 11 hours from 13:00.

**Size.** A Medium change across the paper and the app. Because of the deadline, the intent and
the spec are folded into this plan (Kaan's yes).

## Constraints
- The evaluated system does not change. `tests/test_freeze.py` allows changes since `eval-v2`
  in `src/` only on its list; of the app, only `ui/app.py`, `ui/screens/overview.py`,
  `ui/screens/results.py` and `ui/views.py`. A new file, or a change to `live.py`,
  `new_case.py` or `samples.py`, needs a dated amendment in `prereg-models.md` and the same path
  in the test's list.
- No model runs for the study and no new result. Every result number in the paper is a `\res`
  key; the prose scan (`tests/evaluation/test_latex.py`) refuses a typed rate, count or decimal,
  so a level is written in words.
- The paper is 14 pages and its page limit is unknown: each addition stays short.
- Results reports and Discussion interprets (the header of `results.tex`).
- The gate before every push; no `Co-Authored-By` line; Kaan's Desktop notes stay off the
  record (neither copied nor cited).

## Items, in order

### A. Paper
- **A1. The harness, named** (`method.tex`, a short subsection after the opening paragraph).
  One sentence with the course's definition: the model proposes an action, and the harness, the
  plain Python around it, carries it out and checks it. Then a small table, "What the model
  does" against "What the harness does", one row each for:
  - planning: the Orchestrator emits the graph / the dispatcher runs it, with guards that hold
    whatever the graph says;
  - tools and numbers: agents call tools by name / typed tools, each agent only its own, compute
    every amount, date and rate;
  - data boundaries: none / each agent's view; Credit's form has no health field;
  - the feedback loop: the Planner revises / the dispatcher starts each round, enforces the caps
    (four rounds, 30 LLM and 60 tool calls), stops on repeated violations; code sets the final
    action;
  - explanations: the Explainer writes / the number check, with one rewrite;
  - traces: none / a JSONL record of every call, replayed offline.
  One sentence in Setup names the evaluation harness: the rule-based patient, the oracle and
  the independent checker.
- **A2. Reading Table I** (`results.tex`, `discussion.tex`). The caption gets a key of the rows,
  one phrase each, and the sign of P $-$ row (positive: P solved more), and says that a
  Holm-adjusted p under the five per cent level counts as significant. The first paragraph of
  Discussion VII-A opens with one sentence of what Table I says: the solver and the feedback
  loop carry P's success; neither the task graph nor the split into several agents adds a
  detectable amount.
- **A3. The solver, in one paragraph** (`method.tex`, Tools). What `plan_solve` receives (the
  pathway's phases with their order, durations and prices; the financing products with their
  terms, limits and rates; the patient's preferences); what it returns (each phase's start day,
  product, term, down payment and instalments, or the infeasibility core: the smallest set of
  preferences that cannot hold together); how the Planner uses a core (it asks which preference
  to give up; a plan that still breaks one becomes a counter-offer). An example in words, a
  monthly limit and an end date that cannot both hold, and pointers to equations (1)-(3) and to
  P$-$solver as the measure of the solver's worth.
- **A4. The app in the paper** (`method.tex`, "A person in the loop"): one sentence naming the
  app's pages, Start here among them.

### B. App
- **B1. A Start here page.** Pick: a new page `src/medivade/ui/screens/start.py`, with a dated
  amendment in `prereg-models.md` ("What is frozen") and the path in `test_freeze.py`'s list,
  because no evaluation, study or replay command imports the app (no module outside `ui/`
  imports `medivade.ui`). Alternative: the same content as a section of Overview, with no
  amendment. Content:
  - what you need: Results, Replay and Review queue work without a key; New case and Sample
    cases need the Anthropic key in `.env` and spend from the live budget, whose cap and spend
    the page shows, as the live pages do;
  - your first ten minutes, with a link to each page: run a sample case with the simulated
    patient; open it in Replay and its four tabs; write a case in New case and answer as the
    patient (what Accept, Counter and Reject do); read Results; decide an escalation in Review
    queue;
  - what happens inside a case: A1's table in plain words;
  - a glossary: the eight rows, the four actions, red flag, credit envelope, infeasibility core,
    McNemar, Holm and Wilson.
  Overview stays the landing page (`tests/ui/test_pages.py` and the video show it), with a
  "New here? Start here" link at its top; Start here is listed right after Overview.
- **B2. A reading key on Results** (`results.py`): an expander "How to read this table" with
  the row and column key. The text is one constant in `views.py`, shared with Start here.
- **B3. Stretch, last, Kaan's yes: a model choice** on New case and Sample cases. It changes
  `live.py`, `new_case.py` and `samples.py` (amendment) and `budget.live.toml` (a cap per
  provider; any provider but Anthropic is refused today, GRD-3), and adds a note that the
  prompts were tuned on Haiku. Its proof needs one paid live run per provider, a few cents each.
  About two hours with tests. No rubric line needs it.

### C. Release
- **C1.** README: seven pages, and the paper's page count.
- **C2.** The PDF rebuilt from the final commit and replaced in the release `submission`; the
  notes name the commit. The tag `submission` moves to the final commit so that the tag, the
  code and the PDF agree (Kaan's yes at that step), or stays on `b921f69`.
- **C3.** The video stays as it is: every page it shows still exists.

## Proof
- Paper: `tectonic` exit 0, the page count, no overfull box; `uv run pytest -q`, which runs the
  prose scan and the section order; the new text read out of the PDF.
- A fresh-context, read-only checker compares the text of A1-A4 and B1 with the code at
  `eval-v2` and reports every claim the code does not back.
- App: AppTest tests for Start here (it renders with no exception and links every page) and
  for the key on Results; then the app run locally and each changed page looked at in a
  screenshot. No live run unless B3.
- Freeze: `tests/test_freeze.py` seen failing on the new path before the amendment, passing
  after it.
- The four-command gate before every push.

## Risks
- **Riskiest step: B3**, which touches the money path (the live budget and the client). It
  comes last and is optional.
- The freeze amendment changes a pre-registration record after the study: it is dated, names
  its paths and says why no evaluation reads them.
- The paper grows from 14 pages to about 15.
- A claim in A1 or A3 that the code does not back: the checker's job.
- Time: if A and B run late, B3 drops first, then A4.

## Time (from 13:00)
| Until | Work |
|---|---|
| 15:30 | A1-A4 and the build |
| 18:00 | B1-B2, their tests, screenshots |
| 18:45 | the checker and its fixes |
| 20:45 | B3, if Kaan says yes |
| 22:00 | C1-C2, `updates.md`, gate, push, read-back |
| 24:00 | buffer |
