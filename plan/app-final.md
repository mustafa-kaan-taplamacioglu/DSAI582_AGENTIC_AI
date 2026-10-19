# The final Medivade app

Spec: spec/personalized-health-financing.md (AS-7) · Medium change · Status: approved 2026-10-19

> **Note (2026-10-20):** Medivade has run in English since 2026-10-19 (`plan/english-system.md`).
> Where this plan says Turkish (requests, questions, explanations, the scorer), read English.
> The evaluation is `eval-v2` (`prereg.md`); `eval-v1` was withdrawn and moved to the private
> repository `Medivade-v1-archive`.

## Goal

Kaan finds the app thin, a replay tool rather than an application (2026-10-19). The final app
has six pages behind a sidebar menu (`st.navigation`):

| Page | What it does |
|---|---|
| **Overview** | What Medivade is, the architecture as a diagram, and the headline results (P against S and the ablations) as metric cards, all read from `report.json`. A line on synthetic data and "not financial advice". |
| **New case** | The person writes their own Turkish request, an optional health note, and the applicant's form (age, income, debts, score…), then talks to P as the patient in a chat. P's questions and offers appear as chat messages. Offers come with Accept, Counter and Reject, and a text box for the person's words. The run ends with the decision, the Turkish explanation and the plan's instalment table. Nothing is scored: there is no hidden truth. |
| **Sample cases** | Today's Live mode: dev and pilot tasks, with the simulated patient or a person, using the same chat. Simulated runs are scored. |
| **Results** | The evaluation from `report.json`: success by row with intervals (a chart), the main table, success by kind and by vertical, the loop figures (success by rounds used, signals by trigger), failure stages and the health-blind check. |
| **Replay** | Today's viewer. It opens on `test-p-r0`, P's first test run, not on whichever run sorts first. |
| **Review queue** | Today's queue, unchanged in what it does. |

The interface is in English, like the paper and the code. The conversation with P is in
Turkish, as the system works. Kaan can overrule this.

## Files that change

- `src/medivade/ui/app.py`: becomes the entry point: page set-up, navigation and shared state.
- `src/medivade/ui/views.py` (new): the parts several pages use:
  - the replay tabs;
  - the plan table;
  - the chat that shows a run's questions and offers and posts the person's replies.
- `src/medivade/ui/pages/` (new), one module per page: `overview.py`, `new_case.py`,
  `samples.py`, `results.py`, `replay.py`, `review.py`.
- `src/medivade/runner.py`: `run_case(arm, case, world, llm, patient, …)`, so a case without a
  task runs through the same path. `run_task` calls it with the task's simulator, and its
  behaviour is unchanged.
- `src/medivade/ui/live.py`: `LiveRun` takes a case, not only a task.
  - A custom case gets the ID `custom-<time>`.
  - Dev and pilot tasks run as today. Test and health-blind tasks are still refused.
- `src/medivade/cli.py`: `medivade app` starts Streamlit from the repo root whatever the
  current folder, so the relative paths always resolve.
- `README.md` (new):
  - what the project is;
  - setup;
  - the commands (tests, report, paper, app);
  - a demo script for Week 14.
- **Tests:**
  - `tests/ui/test_app.py`, `test_live.py` and a new `test_pages.py`: AppTest on each page,
    with no exception and the page's key content;
  - a custom case through the chat, with a scripted model;
  - Results matches `report.json`;
  - Replay opens on `test-p-r0`;
  - `run_case` and `run_task` give the same trace for a task.

## Order of work

1. **`run_case`, and `LiveRun` for any case.** Check: tests; the evaluation path is unchanged
   (`run_task` traces are identical).
2. **The page split and navigation,** with Replay and Review moved as they are. Check: the
   existing UI tests pass on the new pages.
3. **New case and Sample cases with the chat.** Check: an AppTest of a custom case through
   the chat with a scripted model, and the refusal of a test task.
4. **Overview and Results from `report.json`.** Check: an AppTest that the numbers shown
   equal the file.
5. **The app starting from any folder, and the README.** Check: `medivade app` started from
   `/tmp` serves the page.
6. **Look at it:**
   - In the Desktop app's preview (Kaan) or a connected Chrome, with screenshots of every
     page.
   - One real New case run with a person answering. That is Kaan, within the $2 live
     budget.
   - Then a fresh verifier against this plan, the gate, commits and `.claude/updates.md`.

## Risks

1. **The chat and the 1 s refresh (riskiest).** A refresh while the person types could lose
   their words, which AppTest cannot see. Mitigation: the reply box is `st.chat_input` and the
   offer buttons sit outside the polling fragment. Caught by looking in a real browser (step
   6).
2. **A custom case with nonsense input.** The form validates against `FinancialProfile`'s
   bounds before a run starts. A request P cannot place in the catalog ends as P ends it,
   shown to the person, not hidden.
3. **Breaking the evaluation path.** `run_task` keeps its behaviour, and a test compares the
   two on scripted tasks. No test result is re-scored.
4. **Spend.** Every live run goes through `budget.live.toml`. A New case run costs about
   $0.005.

## Proof

| Requirement | Proof |
|---|---|
| Six pages, each working | AppTest per page; screenshots |
| A custom case talks to P | AppTest with a scripted model; one real run by Kaan |
| Results equal `report.json` | AppTest compares the shown numbers with the file |
| Evaluation path unchanged | `run_case`/`run_task` trace test; the full gate |
| Starts from any folder | `medivade app` from `/tmp` serves HTTP 200 |

## Changes after approval (2026-10-19)

- **The page scripts live in `src/medivade/ui/screens/`, not `ui/pages/`** (`3185a67`). Streamlit
  runs a `pages/` folder beside the entry script as its old page system until `st.navigation`
  has run once, so a first visit to a fresh server at e.g. `/results` showed file names and no
  sidebar. Found by verifier 7.
- **"Starts from any folder"** holds for the installed command: `medivade app` started in
  `/tmp` runs Streamlit in the repo root and serves HTTP 200 (checked on port 8662 on
  2026-10-19). `uv run --env-file .env medivade app` must be started in the repo root, since `uv`
  finds the project and the `.env` file from the current folder; the README says so.
- **The reply box is a form with a text box and buttons, not `st.chat_input`.** The intent of
  Risk 1 holds: the form sits outside the polling fragment, and text typed while P waits was
  seen to survive in a real browser.
- **Overview has a card for each ablation**, including P-plan, and marks a difference whose
  Holm p is not below 0.05 as not significant.
