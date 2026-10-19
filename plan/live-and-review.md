# AS-7, second half: live mode, a human patient, and the review queue

Spec: spec/personalized-health-financing.md (AS-7; plan v2 "Human-in-the-loop") · Medium change
· Status: approved 2026-10-19

> **Note (2026-10-20):** Medivade has run in English since 2026-10-19 (`plan/english-system.md`).
> The evaluation is `eval-v2` (`prereg.md`); `eval-v1` was withdrawn and moved to the private
> repository `Medivade-v1-archive`.

## Goal

The replay viewer exists (AS-7, first half). This adds the human-in-the-loop part that plan v2
promises:
- **Live mode.** In the Streamlit app, run P on a dev or pilot task and watch it in the same
  tabs as a replay.
- **A human patient.** A toggle lets a person answer P's questions and offers in place of the
  simulator.
- **A review queue.** Escalated cases wait for a person, who approves the escalation or
  overrides it with a note. Each decision is appended to a file.

No test result changes. The evaluation stays frozen at `eval-v1`, and the app never runs a test
task.

## Files that change

- **`src/medivade/ui/live.py`** (new): runs one case of P in a background thread, writes its
  trace to `runs/live-<date>/traces/` and returns it to the viewer.
  - The LLM client goes through a budget guard with its own ledger.
  - It refuses test and health-blind tasks: dev and pilot only.
- **`src/medivade/human.py`** (new): `HumanPatient`, with the same two methods as
  `SimulatedPatient`:
  - `ask` blocks on a queue until the app posts the person's answer;
  - `judge` returns accept, reject or counter, with the person's words.

  A timeout ends the case as given up rather than hanging.
- **`src/medivade/review.py`** (new):
  - the escalated cases of a run directory, each with its red flags or "no plan" reason and
    its explanation;
  - `record(decision)`, which appends to `runs/review/decisions.jsonl`: case, run, approved
    or overridden, the note, the time.
- **`src/medivade/ui/app.py`:** three sidebar modes, Replay (as now), Live and Review.
  - Live has the task picker and the patient toggle (simulator or human). A form shows the
    pending question or offer.
  - Review lists the open cases and has approve and override buttons with a note field.
- **`budget.live.toml`** (new): a separate cap and ledger for live runs. **Its amount needs
  Kaan's yes before the first live call.**
- **Tests:**
  - `tests/test_human.py`: a thread answers `HumanPatient`; a timeout ends the case.
  - `tests/test_review.py`: escalations are listed from a scripted run; a decision appends one
    line and is listed as closed.
  - `tests/test_app.py` (AppTest):
    - the Review mode records a decision;
    - the Live mode runs a scripted case end to end with a fake LLM, so no API call is made;
    - the Live mode refuses a test task.

## Order of work

1. **`review.py` and the Review mode.** Nothing here is paid or threaded. Check: the tests,
   and a screenshot of the queue on `runs/test-p-r0`, whose escalations are real.
2. **`HumanPatient`.** Check: its thread test, with a timeout that is seen to fire.
3. **`live.py` and the Live mode,** driven by a scripted LLM. Check: the AppTest end to end,
   plus a screenshot.
4. **One real live run** on a dev task, within the approved live budget. Check: the trace
   opens in Replay, and the ledger shows the cost.
5. **The gate; a fresh-context verifier against this plan.** Then commits and
   `.claude/updates.md`.

## Risks

1. **Streamlit reruns the script on every interaction (riskiest).**
   - Mitigation: the case runs in a thread that never calls `st.*`. It talks to the page only
     through a queue held in `st.session_state`, and a fragment polls that queue once a
     second.
   - Caught by: the AppTest of step 3, and by looking at the app myself.
2. **Spending money unnoticed.** Every live call goes through `BudgetGuard` with
   `budget.live.toml`; the guard refuses past its cap. The API key is read from `.env` and
   never shown.
3. **A frozen test task run by mistake.** `live.py` refuses any task outside dev and pilot.
4. **A person never answers.** The `HumanPatient` timeout ends the case as given up, so the
   thread does not hang.

## Proof

| Requirement | Proof |
|---|---|
| Review queue: approve or override, recorded | `test_review.py`; AppTest; screenshot |
| Human patient | `test_human.py`, including the timeout; one demo run with a person answering |
| Live mode | AppTest with a scripted LLM; one real dev run in the approved budget; its trace replays |
| No test task, no unbudgeted spend | the refusal test; the live ledger |
