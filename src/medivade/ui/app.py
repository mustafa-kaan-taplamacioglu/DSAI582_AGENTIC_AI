"""The Medivade app (AS-7). Replay: pick a run and a case, and see its task graph, its steps,
its feedback loop and its decision, read from the trace alone. Live: run P now on a dev or
pilot case, with the simulated patient or a person in its place (`medivade.ui.live`). Review:
the cases a run escalated wait for a person, who approves or overrides each with a note
(`medivade.review`).

Start it from the repo root, so `.streamlit/config.toml` applies (localhost only, no usage
statistics):

    uv run streamlit run src/medivade/ui/app.py
"""

from pathlib import Path

import pandas as pd
import streamlit as st
from pydantic import ValidationError

from medivade.case import CaseInput
from medivade.domain.plan import Plan
from medivade.evaluation.scoring import Score
from medivade.evaluation.scoring import score as score_events
from medivade.finance import format_tl
from medivade.groundtruth import Task, load_tasks
from medivade.human import Decision as HumanDecision
from medivade.human import HumanPatient, Pending, Reply
from medivade.llm.errors import MissingCredential
from medivade.replay import Replay, SignalKind, Turn, graph_dot, load_scores, read_replay
from medivade.review import AlreadyDecided, Decision, decisions, open_cases, record
from medivade.ui import live
from medivade.world import World, load_world

SIGNALS: dict[SignalKind, tuple[str, str]] = {
    "question": ("blue", "Question"),
    "core": ("red", "Conflict (core)"),
    "plan": ("violet", "Plan"),
    "violations": ("orange", "Violations"),
    "compliant": ("green", "Compliant"),
    "counter": ("orange", "Patient counters"),
    "reject": ("red", "Patient rejects"),
    "accept": ("green", "Patient accepts"),
}


def _plain(text: str) -> str:
    """Model-written text for markdown: an image would make the browser fetch its address, so
    image syntax is shown as text (raw HTML is off in Streamlit already)."""
    return text.replace("![", "!\\[")


def _tl(kurus: int | None) -> str:
    return "-" if kurus is None else format_tl(kurus)


def _case_label(path: Path, scores: dict[tuple[str, int], Score]) -> str:
    task_id, _, repeat = path.stem.rpartition("-r")
    score = scores.get((task_id, int(repeat))) if repeat.isdigit() else None
    if score is None:
        return path.stem
    return f"{path.stem} · {score.kind} · {'success' if score.success else 'failed'}"


def _header(replay: Replay, score: Score | None) -> None:
    st.title(f"{replay.task_id} · row {replay.row}")
    st.caption(
        f"Run {replay.run} · {replay.llm_calls} LLM calls · {replay.tool_calls} tool calls · "
        f"${replay.cost_usd}"
    )
    outcome = replay.end.outcome
    columns = st.columns(3)
    columns[0].metric("Decision", outcome.action if outcome else "none")
    columns[1].metric("Expected", score.expected_action if score else "-")
    columns[2].metric("Result", ("success" if score.success else "failed") if score else "-")
    if replay.end.stop != "submitted":
        st.error(_plain(f"The run ended without a decision: {replay.end.stop}. {replay.end.note}"))


def _graph_tab(replay: Replay) -> None:
    if replay.graph is None and replay.rejected_graphs:
        st.error("The orchestrator gave no valid task graph, so the run stopped.")
    elif replay.graph is None:
        st.info(f"Row {replay.row} has no task graph: one agent, or fixed code, runs the case.")
    for error in replay.rejected_graphs:
        st.warning(_plain(f"A graph the schema refused: {error}"))
    if replay.graph is None:
        return
    source = "emitted by the orchestrator" if replay.graph_source == "orchestrator" else "fixed"
    if replay.ran_source == "recorded":
        st.caption(f"Task graph, {source}. Green: the step ran; grey: skipped or not reached.")
    else:
        st.caption(
            f"Task graph, {source}. This trace predates step records, so green marks the step "
            "types its agents and tools show at work: an inference, which can be wrong."
        )
    st.graphviz_chart(graph_dot(replay.graph, replay.ran))
    if replay.graph.reason:
        st.markdown(f"**Why this graph:** {_plain(replay.graph.reason)}")


def _turn_title(turn: Turn) -> str:
    who = f"{turn.actor} (code)" if turn.by_code else turn.actor
    if turn.kind == "tool":
        failed = " · error" if turn.is_error else ""
        return f"{turn.index} · {who} · {turn.tool}{failed}"
    called = ", ".join(call.name for call in turn.calls) or "text only"
    return f"{turn.index} · {who} replies → {called}"


def _steps_tab(replay: Replay) -> None:
    st.caption("Every model reply and tool call, in order, as the trace recorded it.")
    for turn in replay.turns:
        with st.expander(_plain(_turn_title(turn))):
            if turn.kind == "llm":
                if turn.text:
                    st.markdown(_plain(turn.text))
                for call in turn.calls:
                    st.markdown(f"`{call.name}`")
                    st.json(call.arguments)
            else:
                left, right = st.columns(2)
                left.markdown("**Arguments**")
                left.json(turn.arguments)
                right.markdown("**Result**")
                right.json(turn.result)


def _feedback_tab(replay: Replay) -> None:
    if not replay.signals:
        outcome = replay.end.outcome
        if outcome is not None and outcome.plan is not None:
            st.info(
                f"Row {replay.row} made its plan without a plan tool, so the trace holds no "
                "feedback loop. The plan is under Decision."
            )
        else:
            st.info("No plan was made: the case ended before planning.")
        return
    st.caption(
        "The feedback loop in order: questions to the patient, the solver's conflict core, "
        "each plan, the compliance check and the patient's reply."
    )
    for signal in replay.signals:
        color, label = SIGNALS[signal.kind]
        plan = f" `{signal.plan_id}`" if signal.plan_id else ""
        st.markdown(f":{color}[**{label}**]{plan} — {_plain(signal.detail)}")
    if replay.plans:
        st.markdown("**Plans made**")
        rows = [
            {
                "plan": c.plan_id,
                "tool": c.tool,
                "relaxed": ", ".join(c.relaxed) or "-",
                "peak a month": c.peak_monthly,
                "down payment": c.down_payment,
                "cost of credit": c.cost_of_credit,
                "violations": "not checked"
                if c.violations is None
                else ", ".join(c.violations) or "none",
                "patient": c.decision or "not offered",
            }
            for c in replay.plans
        ]
        st.dataframe(pd.DataFrame(rows), hide_index=True)


def _plan_view(plan: Plan) -> None:
    rows = [
        {
            "product": s.product.value,
            "phases": ", ".join(s.phase_ids),
            "down payment": format_tl(s.down_payment_kurus),
            "financed": format_tl(s.principal_kurus),
            "months": s.term_months,
            "monthly rate %": f"{s.monthly_rate_bp / 100:.2f}",
            "instalment": format_tl(s.instalments[0].amount_kurus) if s.instalments else "-",
        }
        for s in plan.segments
    ]
    st.dataframe(pd.DataFrame(rows), hide_index=True)
    totals = plan.monthly_totals()
    if totals:
        st.markdown("**Paid each month (TL)**")
        months = sorted(totals)
        frame = pd.DataFrame({"TL": [totals[m] / 100 for m in months]}, index=months)
        st.bar_chart(frame, x_label="month", y_label="TL")


def _decision_tab(replay: Replay, score: Score | None) -> None:
    outcome = replay.end.outcome
    if outcome is None:
        st.info("No decision was submitted.")
        return
    st.markdown(f"**Decision:** {outcome.action}")
    if outcome.conflict:
        st.markdown(f"**Conflict reported:** {', '.join(outcome.conflict)}")
    if outcome.reason_codes:
        st.markdown(f"**Credit reasons:** {', '.join(outcome.reason_codes)}")
    if outcome.red_flags:
        st.markdown(f"**Red flags:** {', '.join(outcome.red_flags)}")
    if outcome.plan is not None:
        _plan_view(outcome.plan)
    st.markdown("**Explanation to the patient**")
    st.info(_plain(outcome.explanation_tr))
    if score is not None:
        st.markdown("**Score** (`medivade score`, against the oracle)")
        missed = [name for name, met in score.preferences.items() if not met]
        st.markdown(
            f"- success: {score.success}\n"
            f"- violations: {', '.join(score.violations) or 'none'}\n"
            f"- preferences missed: {', '.join(missed) or 'none'}\n"
            f"- cost of credit: {_tl(score.cost_kurus)} (oracle {_tl(score.oracle_cost_kurus)})\n"
            f"- every number in the explanation from a tool: {score.faithful}"
        )


MODES = ("Replay", "Live", "Review")
PATIENTS = ("Simulated patient", "I answer as the patient")
DECISIONS: dict[str, HumanDecision] = {"Accept": "accept", "Counter": "counter", "Reject": "reject"}
REASONS = {"red_flag": "red flag: a physician should see it", "no_plan": "no plan was found"}


def _runs(root: Path) -> list[str]:
    return (
        sorted(d.name for d in root.iterdir() if (d / "traces").is_dir()) if root.is_dir() else []
    )


@st.cache_data
def _cases(data: str) -> dict[str, CaseInput]:
    """The request and health note of every task, for a reviewer to read."""
    found: dict[str, CaseInput] = {}
    for split in ("dev", "pilot", "test", "healthblind"):
        path = Path(data) / "tasks" / f"{split}.jsonl"
        if path.is_file():
            found |= {t.case.task_id: t.case for t in load_tasks(path)}
    return found


def _replay_mode(root: Path) -> None:
    run = st.sidebar.selectbox("Run", _runs(root))
    if run is None:
        st.info(f"No run with traces under {root}.")
        st.stop()
    run_dir = root / run
    scores = load_scores(run_dir)
    traces = {_case_label(p, scores): p for p in sorted((run_dir / "traces").glob("*.jsonl"))}
    case = st.sidebar.selectbox("Case", list(traces))
    if case is None:
        st.info(f"{run} has no traces.")
        st.stop()
    replay = read_replay(traces[case])
    _show(replay, scores.get((replay.task_id, replay.run)))


def _show(replay: Replay, score: Score | None) -> None:
    _header(replay, score)
    graph, steps, feedback, decision = st.tabs(["Plan graph", "Steps", "Feedback loop", "Decision"])
    with graph:
        _graph_tab(replay)
    with steps:
        _steps_tab(replay)
    with feedback:
        _feedback_tab(replay)
    with decision:
        _decision_tab(replay, score)


@st.cache_resource
def _world(data: str) -> World:
    return load_world(Path(data))


@st.cache_data
def _live_tasks(data: str) -> list[Task]:
    return [
        t
        for split in live.LIVE_SPLITS
        if (Path(data) / "tasks" / f"{split}.jsonl").is_file()
        for t in load_tasks(Path(data) / "tasks" / f"{split}.jsonl")
    ]


def _live_mode(root: Path) -> None:
    st.title("Live run")
    run: live.LiveRun | None = st.session_state.get("live_run")
    if run is None:
        _live_start(root)
    elif not run.done:
        _live_progress()
    else:
        _live_result(run)


def _live_start(root: Path) -> None:
    tasks = {f"{t.case.task_id} · {t.split} · {t.kind}": t for t in _live_tasks("data")}
    if not tasks:
        st.info("No dev or pilot task under data/tasks.")
        return
    task = tasks[st.selectbox("Case", list(tasks), key="live_case")]
    st.markdown(f"**Request:** {_plain(task.case.request_tr)}")
    if task.case.health_note_tr:
        st.markdown(f"**Health note:** {_plain(task.case.health_note_tr)}")
    who = st.radio("Patient", PATIENTS, key="live_patient")
    st.caption("A live run calls the model and spends from the live budget (budget.live.toml).")
    if st.button("Run P on this case", key="live_start"):
        try:
            llm = live.make_llm()
        except (live.NotLive, MissingCredential) as error:
            st.error(f"Cannot start a live run: {error}")
            return
        patient = HumanPatient() if who == PATIENTS[1] else None
        st.session_state["live_human"] = patient
        st.session_state["live_run"] = live.LiveRun(task, _world("data"), llm, patient, root)
        st.rerun()


@st.fragment(run_every=1.0)
def _live_progress() -> None:
    run: live.LiveRun = st.session_state["live_run"]
    if run.done:
        st.rerun(scope="app")
    human: HumanPatient | None = st.session_state.get("live_human")
    pending: Pending | None = st.session_state.get("live_pending")
    if human is not None and pending is None and not human.pending.empty():
        pending = human.pending.get_nowait()
        st.session_state["live_pending"] = pending
    if pending is None:
        st.info(f"P is working on {run.task.case.task_id}…")
        return
    with st.form("patient"):
        if pending.offer is not None:
            offer = pending.offer
            st.markdown(
                f"**P offers a plan:** {_tl(offer.down_payment_kurus)} down, at most "
                f"{_tl(offer.peak_monthly_kurus)} a month."
            )
            decision = st.radio("Your decision", list(DECISIONS), index=None, key="live_decision")
        else:
            st.markdown(f"**P asks:** {_plain(pending.question_tr)}")
            decision = None
        text = st.text_input("Your words, in Turkish", key="live_words")
        sent = st.form_submit_button("Send")
    if sent and human is not None:
        if pending.offer is not None and decision is None:
            st.error("Choose accept, counter or reject.")
        elif pending.offer is None and not text.strip():
            st.error("Write an answer to the question.")
        else:
            human.replies.put(
                Reply(text_tr=text, decision=DECISIONS[decision] if decision else None)
            )
            for key in ("live_pending", "live_words", "live_decision"):
                st.session_state.pop(key, None)
            st.rerun()


def _live_result(run: live.LiveRun) -> None:
    if run.error is not None or run.events is None:
        st.error(f"The live run failed: {run.error}")
    else:
        st.caption(f"Trace written to {run.trace}; the Replay mode opens it too.")
        if run.human:
            st.caption(
                "A person answered as the patient, so the case is not scored against the "
                "simulator's hidden answers."
            )
            _show(read_replay(run.trace), None)
        else:
            _show(read_replay(run.trace), score_events(run.events, run.task, _world("data")))
    if st.button("Start another live run", key="live_again"):
        for key in ("live_run", "live_human", "live_pending"):
            st.session_state.pop(key, None)
        st.rerun()


def _review_mode(root: Path) -> None:
    st.title("Review queue")
    run = st.sidebar.selectbox("Run", _runs(root), key="review_run")
    if run is None:
        st.info(f"No run with traces under {root}.")
        st.stop()
    log = root / "review" / "decisions.jsonl"
    waiting = open_cases(root / run, log)
    st.caption(
        f"Decisions are appended to {log}. The scores never read them: a run is scored on "
        "what it did on its own."
    )
    if waiting:
        labels = {f"{c.case} · {REASONS[c.reason]}": c for c in waiting}
        case = labels[st.selectbox(f"{len(waiting)} case(s) wait", list(labels), key="review_case")]
        request = _cases("data").get(case.task_id)
        if request is not None:
            st.markdown(f"**Request:** {_plain(request.request_tr)}")
            if request.health_note_tr:
                st.markdown(f"**Health note:** {_plain(request.health_note_tr)}")
        if case.red_flags:
            st.markdown("**Red flags:** " + ", ".join(f"`{f}`" for f in case.red_flags))
        st.markdown(f"**What the patient was told:** {_plain(case.explanation_tr)}")
        with st.form("decision"):
            note = st.text_area("Note (needed to override)", key=f"note-{run}-{case.case}")
            approve = st.form_submit_button("Approve the escalation")
            override = st.form_submit_button("Override it")
        if approve or override:
            try:
                record(
                    log,
                    Decision(
                        run=run,
                        case=case.case,
                        task_id=case.task_id,
                        verdict="overridden" if override else "approved",
                        note=note,
                    ),
                )
            except ValidationError:
                st.error("An override needs a note that says why.")
            except AlreadyDecided as error:
                st.error(str(error))
            else:
                st.rerun()
    else:
        st.success(f"No escalated case of {run} waits for a decision.")
    done = [d for d in decisions(log) if d.run == run]
    if done:
        st.subheader("Decided")
        st.dataframe(
            pd.DataFrame([{"case": d.case, "decision": d.verdict, "note": d.note} for d in done]),
            hide_index=True,
        )


def main() -> None:
    st.set_page_config(page_title="Medivade", layout="wide")
    st.session_state.setdefault("runs_folder", "runs")
    root = Path(st.sidebar.text_input("Runs folder", key="runs_folder"))
    mode = st.sidebar.radio("Mode", MODES, key="mode")
    if mode == "Review":
        _review_mode(root)
    elif mode == "Live":
        _live_mode(root)
    else:
        _replay_mode(root)


main()
