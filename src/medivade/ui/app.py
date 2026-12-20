"""The Medivade app (AS-7): seven pages behind a sidebar menu (plan/app-final.md; Start here
from plan/feedback-clarity.md).

- Overview: what Medivade is, its architecture and its headline results.
- Start here: a guide for a first visit: what this computer has, each page, a first case,
  the words the pages use.
- New case: write a request and talk to P as the patient.
- Sample cases: run P on a dev or pilot task, with the simulated patient or a person.
- Results: the evaluation, from runs/results/test-v2/report.json.
- Replay: any run's trace, step by step.
- Review queue: a person approves or overrides each escalated case.

Start it in the repo root with `uv run medivade app`, which serves it on localhost only, with
no usage statistics; live runs need a key, so start them with `uv run --env-file .env medivade
app`.
"""

from pathlib import Path

import streamlit as st

# The page scripts. Not `pages/`: Streamlit would run that folder as its own navigation on a
# first visit to any address but `/`.
PAGES = Path(__file__).resolve().parent / "screens"

st.set_page_config(page_title="Medivade", page_icon=":material/medical_services:", layout="wide")
st.session_state.setdefault("runs_folder", "runs")
navigation = st.navigation(
    {
        "Medivade": [
            st.Page(PAGES / "overview.py", title="Overview", icon=":material/home:", default=True),
            st.Page(PAGES / "start.py", title="Start here", icon=":material/school:"),
            st.Page(PAGES / "new_case.py", title="New case", icon=":material/edit_note:"),
            st.Page(PAGES / "samples.py", title="Sample cases", icon=":material/list_alt:"),
        ],
        "Evaluation": [
            st.Page(PAGES / "results.py", title="Results", icon=":material/bar_chart:"),
            st.Page(PAGES / "replay.py", title="Replay", icon=":material/replay:"),
            st.Page(PAGES / "review.py", title="Review queue", icon=":material/flag:"),
        ],
    }
)
with st.sidebar:
    st.caption("Synthetic cases only. Medivade is a course project, not financial advice.")
    with st.expander("Settings"):
        st.text_input("Runs folder", key="runs_folder")
navigation.run()
