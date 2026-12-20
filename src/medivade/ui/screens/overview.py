"""Overview: what Medivade is, how it is built, and what the evaluation found, read from
runs/results/test-v2/report.json."""

import streamlit as st

from medivade.ui.views import results, runs_root

ABLATIONS = {
    "P-plan": "A fixed pipeline",
    "P-feedback": "Without the feedback loop",
    "P-solver": "Without the solver",
}
ALPHA = 0.05  # the primary test's level, as prereg.md fixes it

ARCHITECTURE = """
digraph {
  rankdir=TB; nodesep=0.4; ranksep=0.35;
  node [shape=box, style="rounded,filled", fillcolor=white, fontname=Helvetica, fontsize=11];
  edge [fontname=Helvetica, fontsize=10];
  request [label="Patient's request", shape=note, fillcolor="#f5f5f5"];
  orch [label="Orchestrator (LLM)\\nplans a task graph"];
  intake [label="Intake (LLM)\\nreads, asks"];
  clinical [label="Clinical (LLM)\\nonly reader of health data"];
  credit [label="Credit (code)\\nno health input", fillcolor="#e8e8e8"];
  planner [label="Planner (LLM)\\nCP-SAT solver"];
  comply [label="Compliance (code)\\nrules check", fillcolor="#e8e8e8"];
  patient [label="Patient\\n(simulator or you)", style="rounded,dotted"];
  explain [label="Explainer (LLM)\\nevery number checked"];
  review [label="Human review\\nof escalations", style="rounded,dashed"];
  request -> orch -> intake;
  intake -> clinical; intake -> credit;
  clinical -> planner; credit -> planner;
  planner -> comply [label="plan"];
  comply -> patient [label="offer"];
  comply -> planner [label="violations", style=dashed];
  patient -> planner [label="counter / reject", style=dashed];
  patient -> explain [label="accept"];
  explain -> review [label="escalate", style=dashed];
}
"""


def _pct(successes: int, n: int) -> str:
    return f"{100 * successes / n:.1f}%"


def main() -> None:
    st.title("Medivade")
    st.markdown(
        "**A multi-agent planner that turns a patient's request into a payment plan "
        "that keeps the consumer-credit rules**, without letting health data reach the credit "
        "decision. DSAI 582 Agentic AI, final project."
    )
    st.page_link(
        "screens/start.py",
        label="New here? Start here: each page, a first case and the words the app uses",
        icon=":material/school:",
    )
    what, how, try_it = st.columns(3)
    what.markdown(
        "**What it does**\n\n"
        "- reads the request and asks for what is missing\n"
        "- builds the treatment pathway and checks credit\n"
        "- solves a plan, has it checked, offers it, and revises it after a counter\n"
        "- explains the decision in plain English, every number from a tool"
    )
    how.markdown(
        "**How it is built**\n\n"
        "- an Orchestrator plans each case as a task graph\n"
        "- four LLM agents and two code agents, each with its own tools and view\n"
        "- a CP-SAT solver makes every plan; code sets the final action\n"
        "- a feedback loop of up to four rounds"
    )
    try_it.markdown(
        "**Try it**\n\n"
        "- *New case*: write a request and talk to P as the patient\n"
        "- *Sample cases*: run P on a prepared case\n"
        "- *Results*: the evaluation on 200 test tasks\n"
        "- *Replay* and *Review queue*: look inside any run"
    )
    st.subheader("Architecture")
    st.graphviz_chart(ARCHITECTURE)
    found = results(runs_root())
    if found is None:
        st.info("No results under the runs folder yet (results/test-v2/report.json).")
        return
    rows = {r.row: r for r in found.report.rows}
    vs = {c.other: c for c in found.report.comparisons}
    st.subheader("What the evaluation found (200 test tasks, pre-registered)")
    cards = st.columns(2 + len(ABLATIONS))
    p, s = rows["P"].success, rows["S"].success
    cards[0].metric("P, the multi-agent system", _pct(p.successes, p.n))
    cards[1].metric("S, one ReAct agent", _pct(s.successes, s.n))
    for card, (row, label) in zip(cards[2:], ABLATIONS.items(), strict=True):
        significant_row = vs[row].p_holm < ALPHA
        card.metric(
            label,
            _pct(rows[row].success.successes, rows[row].success.n),
            f"{-100 * vs[row].difference:+.1f} pts"
            + ("" if significant_row else ", not significant"),
            delta_color="normal" if significant_row else "off",
        )
    c = vs["S"]
    significant = "significant" if c.p < ALPHA else "not significant"
    st.caption(
        f"P solved {p.successes} of {p.n} tasks and S {s.successes}: a difference of "
        f"{100 * c.difference:+.1f} points (95% CI {100 * c.interval.low:+.1f} to "
        f"{100 * c.interval.high:+.1f}), exact McNemar p = {c.p:.2f}, so {significant}. The "
        "cards on the right show what removing one part of P costs."
    )
    faithful_p, faithful_s = rows["P"].faithful_rate, rows["S"].faithful_rate
    if faithful_p is not None and faithful_s is not None:
        st.caption(
            f"P and S solve about as many tasks, and fail in different places. Every number in "
            f"P's explanations came from a tool or the request in {100 * faithful_p:.1f}% of "
            f"cases, against {100 * faithful_s:.1f}% for S. The Results page has the rest."
        )


main()
