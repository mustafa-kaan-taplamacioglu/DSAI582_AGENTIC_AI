"""What the app's pages share: the replay tabs, the plan table, the data they load, and the chat
of a live run (AS-7).

The chat keeps the person's reply form out of the part of the page that refreshes: a fragment
polls the run once a second only while P works, and stops as soon as P asks or offers, so
nothing the person types is lost to a refresh.
"""

import json
import urllib.request
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd
import streamlit as st

from medivade.case import CaseInput
from medivade.domain import ProductType
from medivade.domain.plan import Plan
from medivade.evaluation.latex import Results
from medivade.evaluation.scoring import Score
from medivade.evaluation.scoring import score as score_events
from medivade.finance import format_tl
from medivade.groundtruth import Task, load_tasks
from medivade.human import Decision as HumanDecision
from medivade.human import HumanPatient, Pending, Reply
from medivade.llm import BudgetGuard, load_engines
from medivade.patient import Offer
from medivade.replay import Replay, SignalKind, Turn, graph_dot, read_replay
from medivade.trace import End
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
ACTIONS = {
    "offer": "Offer: a plan that meets every wish",
    "counter_offer": "Counter-offer: the closest plan, since the wishes cannot all hold",
    "decline": "Decline: the credit assessment does not allow it",
    "escalate": "Escalation: a person takes the case over",
}
DECISIONS: dict[str, HumanDecision] = {"Accept": "accept", "Counter": "counter", "Reject": "reject"}
PRODUCTS = {
    ProductType.IN_HOUSE: "clinic instalments",
    ProductType.LINKED_LOAN: "linked loan",
    ProductType.CARD: "credit card instalments",
    ProductType.ZERO_PCT: "0% clinic plan",
}
RESULTS = Path("results") / "test-v2" / "report.json"


def plain(text: str) -> str:
    """Text that is not markdown, made safe for it: an image would make the browser fetch its
    address, and a pair of dollar signs would be read as maths, so both are shown as text (raw
    HTML is off in Streamlit already)."""
    return text.replace("![", "!\\[").replace("$", "\\$")


def tl(kurus: int | None) -> str:
    return "-" if kurus is None else format_tl(kurus)


# ----------------------------------------------------------------------------- data


def runs_root() -> Path:
    return Path(st.session_state.get("runs_folder", "runs"))


def run_names(root: Path) -> list[str]:
    return (
        sorted(d.name for d in root.iterdir() if (d / "traces").is_dir()) if root.is_dir() else []
    )


@st.cache_resource
def world(data: str = "data") -> World:
    return load_world(Path(data))


@st.cache_data
def tasks(splits: tuple[str, ...], data: str = "data") -> list[Task]:
    return [
        t
        for split in splits
        if (Path(data) / "tasks" / f"{split}.jsonl").is_file()
        for t in load_tasks(Path(data) / "tasks" / f"{split}.jsonl")
    ]


@st.cache_data
def cases(data: str = "data") -> dict[str, CaseInput]:
    """The request and health note of every task, for a reviewer to read."""
    return {t.case.task_id: t.case for t in tasks(("dev", "pilot", "test", "healthblind"), data)}


def results(root: Path) -> Results | None:
    path = root / RESULTS
    return Results.model_validate_json(path.read_text()) if path.is_file() else None


def live_budget() -> str:
    if not live.BUDGET.is_file():
        return "No live budget is approved, so live runs are off."
    guard = BudgetGuard.from_file(live.BUDGET)
    spent, total = guard.spent_usd(), guard.config.total_usd
    return f"Live budget: \\${spent:.4f} of \\${total:.2f} spent. A run costs about half a cent."


def ollama_models(base_url: str) -> list[str] | None:
    """The models an Ollama server at `base_url` lists, or None when nothing answers there as
    Ollama does (its OpenAI-style `/models`)."""
    try:
        with urllib.request.urlopen(f"{base_url}/models", timeout=1) as response:
            listed = json.loads(response.read())["data"]
        return [str(model["id"]) for model in listed]
    except (OSError, ValueError, KeyError, TypeError):
        return None


def setup_rows(
    environ: Mapping[str, str],
    runs: Path,
    probe: Callable[[str], list[str] | None] = ollama_models,
) -> list[dict[str, str]]:
    """What this computer has for each page that needs more than the repo (Start here, D-4 of
    plan/onboarding-platforms.md): each provider's key, set or not (its value is never read out),
    the local model's Ollama at its `base_url` in engines.toml, and the runs with traces."""
    engines = load_engines(Path("engines.toml"))
    models: dict[str, list[str]] = {}
    for name, label in live.ENGINES.items():
        env = engines[name].api_key_env
        if env is not None:
            models.setdefault(env, []).append(label.split(" (")[0])
    rows = [
        {
            "what": f"{env} in .env",
            "used by": ", ".join(labels),
            "on this computer": "set" if environ.get(env) else "not set",
        }
        for env, labels in models.items()
    ]
    local = engines[live.LOCAL]
    served = probe(str(local.base_url))
    pulled = served is not None and local.model_id in served
    rows.append(
        {
            "what": f"Ollama at {local.base_url}",
            "used by": f"the local model, {local.model_id}",
            "on this computer": "does not answer"
            if served is None
            else f"answers; {local.model_id} {'pulled' if pulled else 'not pulled'}",
        }
    )
    found = run_names(runs)
    rows.append(
        {
            "what": f"runs with traces in {runs}",
            "used by": "Replay and Review queue",
            "on this computer": f"{len(found)}" if found else "none",
        }
    )
    return rows


def model_choice(key: str) -> str:
    """The model a live run will use, one of the model study's seven (B3); Haiku 5.5 first."""
    engine: str = st.selectbox(
        "Model", list(live.ENGINES), format_func=live.ENGINES.__getitem__, key=key
    )
    st.caption(
        "The prompts were tuned on Claude Haiku 5.5; the other models run them as they are, "
        "as in the model study. GPT-6 Luna needs the OpenAI key and the OpenRouter models the "
        "OpenRouter key in .env; the local model needs Ollama running on this machine. For the "
        "local model, the app repairs two slips in its tool calls (None written as a word, a "
        "name in a second pair of quotes) before the agents read them; a local run takes minutes."
    )
    return engine


def graph_choice(key: str, engine: str) -> str:
    """The task graph of a live run: P's, planned per case, or P-plan's fixed pipeline, which is
    the default for the local model. The local model's choice keeps its own key, so switching
    models shows each model's default."""
    rows = list(live.ROWS)
    local = engine == live.LOCAL
    row: str = st.radio(
        "Task graph",
        rows,
        index=rows.index("P-plan") if local else 0,
        format_func=live.ROWS.__getitem__,
        key=f"{key}_local" if local else key,
        horizontal=True,
    )
    st.caption(
        "The fixed pipeline is P without the Orchestrator: the same agents, tools and feedback "
        "loop, in one order for every case. In the model study it solved more test tasks than "
        "P's graphs on six of the seven models, and far more with the local model, which often "
        "emits an invalid graph: it is the local model's default."
    )
    return row


# ----------------------------------------------------------------------------- reading key

ROW_KEY = {
    "P": "Medivade, the multi-agent system",
    "S": "one ReAct agent with every tool",
    "P-plan": "P with a fixed pipeline in place of the Orchestrator's task graph",
    "P-feedback": "P with no feedback loop: one plan, checked once",
    "P-solver": "P without the solver: the Planner writes the plan itself",
    "NoTools": "one LLM with no tools, which computes every amount itself",
    "R": "rules and no model: patterns read the request, and the same tools make the plan",
    "R-gold": "R given the hidden truth: what rules reach with full information",
}
"""What each row of the evaluation is; the paper's Table I says the same."""
COLUMN_KEY = {
    "solved": "tasks solved, out of 200",
    "P - row (pts)": (
        "P's success minus the row's, in percentage points: positive when P solved more, "
        "negative when the row did"
    ),
    "95% CI": (
        "Newcombe's 95% interval of that difference; one that contains 0 is consistent with "
        "no difference"
    ),
    "McNemar p": "the exact McNemar test, which pairs P and the row on the same tasks",
    "Holm p": (
        "the McNemar p adjusted for the seven comparisons with P; under 0.05, the difference "
        "is significant"
    ),
    "cost ($)": "what the row's API calls cost for all 200 tasks, in US dollars",
    "latency (s)": "seconds per task, on average",
}
"""What each column of the Results table means."""


def reading_key() -> None:
    """The key of the Results table's rows and columns."""
    st.markdown(
        "**The rows**\n\n"
        + "\n".join(f"- **{row}**: {plain(text)}" for row, text in ROW_KEY.items())
    )
    st.markdown(
        "**The columns**\n\n"
        + "\n".join(f"- **{plain(c)}**: {plain(text)}" for c, text in COLUMN_KEY.items())
    )


# ----------------------------------------------------------------------------- replay


def header(replay: Replay, score: Score | None) -> None:
    st.subheader(f"{replay.task_id} · row {replay.row}")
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
        st.error(plain(f"The run ended without a decision: {replay.end.stop}. {replay.end.note}"))


def _graph_tab(replay: Replay) -> None:
    if replay.graph is None and replay.rejected_graphs:
        st.error("The orchestrator gave no valid task graph, so the run stopped.")
    elif replay.graph is None:
        st.info(f"Row {replay.row} has no task graph: one agent, or fixed code, runs the case.")
    for error in replay.rejected_graphs:
        st.warning(plain(f"A graph the schema refused: {error}"))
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
        st.markdown(f"**Why this graph:** {plain(replay.graph.reason)}")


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
        with st.expander(plain(_turn_title(turn))):
            if turn.kind == "llm":
                if turn.text:
                    st.markdown(plain(turn.text))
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
        st.markdown(f":{color}[**{label}**]{plan} — {plain(signal.detail)}")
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


def plan_view(plan: Plan) -> None:
    rows = [
        {
            "product": PRODUCTS[s.product],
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
        plan_view(outcome.plan)
    st.markdown("**Explanation to the patient**")
    st.info(plain(outcome.explanation))
    if score is not None:
        st.markdown("**Score** (`medivade score`, against the oracle)")
        missed = [name for name, met in score.preferences.items() if not met]
        st.markdown(
            f"- success: {score.success}\n"
            f"- violations: {', '.join(score.violations) or 'none'}\n"
            f"- preferences missed: {', '.join(missed) or 'none'}\n"
            f"- cost of credit: {tl(score.cost_kurus)} (oracle {tl(score.oracle_cost_kurus)})\n"
            f"- every number in the explanation from a tool: {score.faithful}"
        )


def show_replay(replay: Replay, score: Score | None) -> None:
    header(replay, score)
    graph, steps, feedback, decision = st.tabs(["Plan graph", "Steps", "Feedback loop", "Decision"])
    with graph:
        _graph_tab(replay)
    with steps:
        _steps_tab(replay)
    with feedback:
        _feedback_tab(replay)
    with decision:
        _decision_tab(replay, score)


# ----------------------------------------------------------------------------- live chat


@dataclass
class Talk:
    """A live run and the chat around it, kept in the session state."""

    run: live.LiveRun
    human: HumanPatient | None
    chat: list[tuple[str, str]] = field(default_factory=list)
    """(role, markdown): "assistant" is P, "user" is the person."""
    pending: Pending | None = None


def _offer_text(offer: Offer) -> str:
    paid = ", ".join(
        f"{PRODUCTS[product]} {tl(kurus)}" for product, kurus in offer.financed_by_product.items()
    )
    return (
        f"**P offers a plan.** {tl(offer.down_payment_kurus)} down, at most "
        f"{tl(offer.peak_monthly_kurus)} a month in all, treatment finished by day "
        f"{offer.last_day}. Paid by: {paid}."
    )


def _pending_text(pending: Pending) -> str:
    if pending.offer is not None:
        return _offer_text(pending.offer)
    return f"**P asks:** {plain(pending.question)}"


def conversation(key: str) -> None:
    """The chat of the live run kept under `key`: P's questions and offers, the person's
    replies, and at the end the decision, the explanation and the plan."""
    talk: Talk = st.session_state[key]
    for role, text in talk.chat:
        with st.chat_message(role):
            st.markdown(text)
    stopped = talk.run.done or (talk.human is not None and talk.human.gave_up)
    if talk.pending is not None and stopped:
        talk.pending = None  # P stopped waiting; a reply now would reach no one
    if talk.pending is not None:
        _reply(key, talk)
    elif not talk.run.done:
        _wait(key)
    else:
        _result(talk)


@st.fragment(run_every=1.0)
def _wait(key: str) -> None:
    talk: Talk = st.session_state[key]
    if talk.human is not None and not talk.human.pending.empty():
        talk.pending = talk.human.pending.get_nowait()
        talk.chat.append(("assistant", _pending_text(talk.pending)))
        st.rerun(scope="app")
    if talk.run.done:
        st.rerun(scope="app")
    st.info(f"P is working on {talk.run.case.task_id}…", icon=":material/hourglass_top:")


def _reply(key: str, talk: Talk) -> None:
    pending = talk.pending
    if pending is None or talk.human is None:
        return
    with st.form(f"{key}-reply", clear_on_submit=True):
        words = st.text_input(
            "Your words" if pending.offer is None else "Your words (optional)",
            key=f"{key}-words",
        )
        if pending.offer is None:
            choice = "Send" if st.form_submit_button("Send") else None
        else:
            buttons = st.columns(len(DECISIONS))
            choice = next(
                (
                    label
                    for label, column in zip(DECISIONS, buttons, strict=True)
                    if column.form_submit_button(label)
                ),
                None,
            )
    if choice is None:
        return
    if pending.offer is None and not words.strip():
        st.error("Write an answer to the question.")
        return
    decision = DECISIONS.get(choice)
    talk.human.replies.put(Reply(text=words, decision=decision))
    said = words.strip() or "(no words)"
    talk.chat.append(("user", f"**{choice}.** {plain(said)}" if decision else plain(said)))
    talk.pending = None
    st.rerun()


def _result(talk: Talk) -> None:
    run = talk.run
    if run.error is not None or run.events is None:
        st.error(plain(f"The live run failed: {run.error}"))
        return
    end = run.events[-1]
    outcome = end.outcome if isinstance(end, End) else None
    if outcome is None:
        why = f" ({end.stop}). {end.note}" if isinstance(end, End) else "."
        st.error(plain(f"P ended without a decision{why}".strip()))
    else:
        with st.chat_message("assistant"):
            st.markdown(f"**{ACTIONS[outcome.action]}**")
            st.markdown(plain(outcome.explanation))
        if outcome.plan is not None:
            st.markdown("**The plan**")
            plan_view(outcome.plan)
    st.caption(
        f"Model: {live.ENGINES[run.engine]}. Task graph: {live.ROWS[run.row]}. Trace written to "
        f"{run.trace}; the Replay page opens it too."
    )
    score: Score | None = None
    if talk.human is not None:
        st.caption(
            "A person answered as the patient, so the case is not scored against the "
            "simulator's hidden answers."
        )
    elif run.task is not None:
        score = score_events(run.events, run.task, world())
    if st.toggle("Show how P worked on it", key=f"{run.trace}-how"):
        show_replay(read_replay(run.trace), score)
