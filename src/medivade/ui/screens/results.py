"""Results: the pre-registered evaluation on 200 test tasks, from
runs/results/test-v2/report.json, as `medivade report` wrote it. Every number here is read from
that file."""

import altair as alt
import pandas as pd
import streamlit as st

from medivade.evaluation.latex import KINDS, ORDER
from medivade.evaluation.loop import TRIGGERS
from medivade.evaluation.taxonomy import STAGES
from medivade.ui.views import reading_key, results, runs_root


def _share(value: float | None) -> str:
    return "-" if value is None else f"{100 * value:.1f}%"


def _p(value: float) -> str:
    return "<0.001" if value < 0.001 else f"{value:.3f}"


def main() -> None:
    st.title("Results")
    found = results(runs_root())
    if found is None:
        st.info("No results under the runs folder yet (results/test-v2/report.json).")
        return
    report = found.report
    rows = {r.row: r for r in report.rows}
    order = [name for name in ORDER if name in rows]
    vs = {c.other: c for c in report.comparisons}
    st.caption(
        "Run 0 on the 200 test tasks, analysed as the pre-registration fixes (prereg.md). P is "
        "the multi-agent system; S one ReAct agent with the same tools; P-plan, P-feedback and "
        "P-solver are P with one part removed; NoTools has no tools; R reads with rules, and "
        "R-gold is R given the hidden truth."
    )

    st.header("Success")
    frame = pd.DataFrame(
        [
            {
                "row": name,
                "success %": 100 * rows[name].success.successes / rows[name].success.n,
                "low": 100 * rows[name].success.interval.low,
                "high": 100 * rows[name].success.interval.high,
            }
            for name in order
        ]
    )
    bars = (
        alt.Chart(frame)
        .mark_bar()
        .encode(
            x=alt.X("row:N", sort=order, title=None, axis=alt.Axis(labelAngle=0)),
            y=alt.Y("success %:Q", scale=alt.Scale(domain=[0, 100]), title="tasks solved (%)"),
        )
    )
    ranges = (
        alt.Chart(frame).mark_rule().encode(x=alt.X("row:N", sort=order), y="low:Q", y2="high:Q")
    )
    st.altair_chart(bars + ranges, use_container_width=True)
    st.caption("Bars: tasks solved; lines: Wilson 95% intervals.")
    table = []
    for name in order:
        r, c = rows[name], vs.get(name)
        table.append(
            {
                "row": name,
                "solved": f"{r.success.successes}/{r.success.n}",
                "P - row (pts)": "-" if c is None else f"{100 * c.difference:+.1f}",
                "95% CI": "-"
                if c is None
                else f"[{100 * c.interval.low:+.1f}, {100 * c.interval.high:+.1f}]",
                "McNemar p": "-" if c is None else _p(c.p),
                "Holm p": "-" if c is None else _p(c.p_holm),
                "cost ($)": f"{r.cost_usd:.2f}",
                "latency (s)": f"{r.means['latency_s']:.1f}",
            }
        )
    with st.expander("How to read this table"):
        reading_key()
    st.dataframe(pd.DataFrame(table), hide_index=True)

    st.header("Where the rows differ")
    groups = {
        "By kind": ("kind", [k for kinds in KINDS.values() for k in kinds]),
        "By vertical": ("vertical", list(report.rows[0].by["vertical"])),
        "By phrasing": ("phrasing", ["seen", "unseen"]),
    }
    for title, (group, names) in groups.items():
        st.subheader(title)
        st.dataframe(
            pd.DataFrame(
                [
                    {"row": name}
                    | {
                        f"{k.replace('_', ' ')} ({rows[name].by[group][k].n})": (
                            rows[name].by[group][k].successes
                        )
                        for k in names
                    }
                    for name in order
                ]
            ),
            hide_index=True,
        )
    st.caption("Tasks solved, out of the number in brackets. Hard kinds run from conflict on.")

    st.header("The feedback loop")
    st.caption("Descriptive statistics; the pre-registration does not fix them.")
    looped = [(name, rows[name].loop) for name in order if rows[name].loop is not None]
    left, right = st.columns(2)
    within = pd.DataFrame(
        {
            name: [
                100 * sum(n for j, n in lp.solved.items() if j <= k) / rows[name].success.n
                for k in range(1, 5)
            ]
            for name, lp in looped
            if lp is not None
        },
        index=pd.Index(range(1, 5), name="rounds used"),
    )
    left.markdown("**Solved using at most k rounds (%)**")
    left.line_chart(within)
    signals = pd.DataFrame(
        [
            {"row": name, "trigger": f"{g}, {how}", "signals": count}
            for name, lp in looped
            if lp is not None
            for how, counts in (("revised", lp.revisions), ("at a stop", lp.unanswered))
            for g, count in counts.items()
        ]
    )
    right.markdown("**Signals by trigger**")
    right.altair_chart(
        alt.Chart(signals)
        .mark_bar()
        .encode(
            x=alt.X("row:N", sort=order, title=None, axis=alt.Axis(labelAngle=0)),
            y=alt.Y("signals:Q", title="signals over 200 tasks"),
            color=alt.Color(
                "trigger:N", sort=[f"{g}, {h}" for h in ("revised", "at a stop") for g in TRIGGERS]
            ),
        ),
        use_container_width=True,
    )

    st.header("Failures and guarantees")
    stages = pd.DataFrame(
        [
            {"row": name, "stage": stage, "failures": rows[name].stages[stage]}
            for name in order
            for stage in STAGES
        ]
    )
    st.markdown("**Failures by the first stage that went wrong**")
    st.altair_chart(
        alt.Chart(stages)
        .mark_bar()
        .encode(
            x=alt.X("row:N", sort=order, title=None, axis=alt.Axis(labelAngle=0)),
            y=alt.Y("failures:Q", title="failed tasks"),
            color=alt.Color("stage:N", sort=list(STAGES)),
        ),
        use_container_width=True,
    )
    st.dataframe(
        pd.DataFrame(
            [
                {
                    "row": name,
                    "faithful explanations": _share(rows[name].faithful_rate),
                    "no plan or a broken plan": _share(rows[name].violation_rate),
                    "preferences met": _share(rows[name].preference_rate),
                    "escalation precision": _share(rows[name].escalation_precision),
                    "escalation recall": _share(rows[name].escalation_recall),
                }
                for name in order
            ]
        ),
        hide_index=True,
    )
    if found.blindness:
        st.markdown("**Health-blind check**: an unrelated health note added to easy cases")
        st.dataframe(
            pd.DataFrame(
                [
                    {
                        "row": b.row,
                        "cases": b.cases,
                        "same with the note": b.same_with_note,
                        "same between two runs": b.same_between_runs,
                        "envelope unchanged": b.envelope_same,
                    }
                    for b in found.blindness
                ]
            ),
            hide_index=True,
        )
    if report.spread is not None:
        st.header("P and S over three runs")
        sp = report.spread
        st.dataframe(
            pd.DataFrame(
                [
                    {
                        "run": k,
                        "P": f"{100 * sp.primary[k]:.1f}%",
                        "S": f"{100 * sp.s[k]:.1f}%",
                        "McNemar p": _p(p),
                    }
                    for k, p in enumerate(sp.p_by_run)
                ]
            ),
            hide_index=True,
        )


main()
