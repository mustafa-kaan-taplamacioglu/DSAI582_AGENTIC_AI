"""Review queue: the cases a run escalated wait for a person, who approves or overrides each
with a note (`medivade.review`). The scores never read the decisions."""

import pandas as pd
import streamlit as st
from pydantic import ValidationError

from medivade.review import AlreadyDecided, Decision, decisions, open_cases, record
from medivade.ui.views import cases, plain, run_names, runs_root

REASONS = {"red_flag": "red flag: a physician should see it", "no_plan": "no plan was found"}
FIRST = "test-p-r0"


def main() -> None:
    st.title("Review queue")
    root = runs_root()
    names = run_names(root)
    if not names:
        st.info(f"No run with traces under {root}.")
        return
    run = st.selectbox(
        "Run", names, index=names.index(FIRST) if FIRST in names else 0, key="review_run"
    )
    log = root / "review" / "decisions.jsonl"
    waiting = open_cases(root / run, log)
    st.caption(
        f"Decisions are appended to {log}. The scores never read them: a run is scored on "
        "what it did on its own."
    )
    if waiting:
        labels = {f"{c.case} · {REASONS[c.reason]}": c for c in waiting}
        case = labels[st.selectbox(f"{len(waiting)} case(s) wait", list(labels), key="review_case")]
        request = cases().get(case.task_id)
        if request is not None:
            st.markdown(f"**Request:** {plain(request.request_tr)}")
            if request.health_note_tr:
                st.markdown(f"**Health note:** {plain(request.health_note_tr)}")
        if case.red_flags:
            st.markdown("**Red flags:** " + ", ".join(f"`{f}`" for f in case.red_flags))
        st.markdown(f"**What the patient was told:** {plain(case.explanation_tr)}")
        with st.form("decision"):
            note = st.text_area("Note (needed to override)", key=f"note-{run}-{case.case}")
            left, right, _ = st.columns([1, 1, 3])
            approve = left.form_submit_button("Approve the escalation", type="primary")
            override = right.form_submit_button("Override it")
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


main()
