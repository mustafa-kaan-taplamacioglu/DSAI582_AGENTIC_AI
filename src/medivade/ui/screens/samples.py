"""Sample cases: run P now on a dev or pilot task, with the simulated patient or a person in its
place. Runs with the simulated patient are scored against the task's hidden truth."""

import streamlit as st

from medivade.human import HumanPatient
from medivade.llm.errors import MissingCredential
from medivade.ui import live
from medivade.ui.views import (
    Talk,
    conversation,
    graph_choice,
    live_budget,
    model_choice,
    plain,
    runs_root,
    tasks,
    world,
)

KEY = "sample_talk"
PATIENTS = ("Simulated patient", "I answer as the patient")


def _start() -> None:
    found = {f"{t.case.task_id} · {t.split} · {t.kind}": t for t in tasks(live.LIVE_SPLITS)}
    if not found:
        st.info("No dev or pilot task under data/tasks.")
        return
    task = found[st.selectbox("Case", list(found), key="live_case")]
    st.markdown(f"**Request:** {plain(task.case.request)}")
    if task.case.health_note:
        st.markdown(f"**Health note:** {plain(task.case.health_note)}")
    who = st.radio("Patient", PATIENTS, key="live_patient", horizontal=True)
    engine = model_choice("live_engine")
    row = graph_choice("live_row", engine)
    st.caption(live_budget())
    if st.button("Run P on this case", key="live_start", type="primary"):
        try:
            llm = live.make_llm(engine)
        except (live.NotLive, MissingCredential) as error:
            st.error(f"Cannot start a live run: {error}")
            return
        human = HumanPatient() if who == PATIENTS[1] else None
        run = live.LiveRun.of_task(task, world(), llm, human, runs_root(), engine, row)
        st.session_state[KEY] = Talk(run=run, human=human)
        st.rerun()


def main() -> None:
    st.title("Sample cases")
    st.caption(
        "Dev and pilot tasks, which tuning used; the test tasks stay out of live runs. With the "
        "simulated patient a run is scored against the task's hidden truth."
    )
    if KEY not in st.session_state:
        _start()
        return
    conversation(KEY)
    if st.session_state[KEY].run.done and st.button("Run another case", key="live_again"):
        del st.session_state[KEY]
        st.rerun()


main()
