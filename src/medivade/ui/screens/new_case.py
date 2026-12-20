"""New case: a person writes a request and the applicant's form, and talks to P as the patient.
The case has no hidden truth, so it is not scored; it is P working on what the person says."""

import streamlit as st
from pydantic import ValidationError

from medivade.domain.credit import FinancialProfile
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

KEY = "new_talk"
# A dev task whose wishes conflict, so P has to negotiate: a good first case to try. (A bare
# string here would be drawn on the page: Streamlit shows the literals a page script leaves.)
EXAMPLE = "dev-002"
FIELDS: dict[str, tuple[str, int, int, int | None]] = {
    "income": ("Monthly net income (TL)", 45_000, 1, None),
    "debts": ("Monthly payments on other debts (TL)", 3_000, 0, None),
    "score": ("Credit bureau score (1-1900)", 1_500, 1, 1_900),
    "late": ("Late payments in the last 24 months", 0, 0, None),
    "history": ("Credit history (months)", 60, 0, None),
    "usage": ("Credit card limit in use (%)", 30, 0, 100),
}


def _use_example() -> None:
    task = next((t for t in tasks(("dev",)) if t.case.task_id == EXAMPLE), None)
    if task is None:
        return
    profile = task.case.profile
    example: dict[str, object] = {
        "new_request": task.case.request,
        "new_note": task.case.health_note,
        "new_adult": task.case.is_adult,
        "new_income": profile.monthly_net_income_kurus // 100,
        "new_debts": profile.monthly_debt_payments_kurus // 100,
        "new_score": profile.bureau_score,
        "new_late": profile.delinquencies_24m,
        "new_history": profile.credit_history_months,
        "new_usage": profile.revolving_utilisation_pct,
    }
    for key, value in example.items():
        st.session_state[key] = value


def _form() -> None:
    st.session_state.setdefault("new_adult", True)
    for name, (_, default, _, _) in FIELDS.items():
        st.session_state.setdefault(f"new_{name}", default)
    st.button("Fill in an example", on_click=_use_example, key="new_example")
    with st.form("new_case"):
        request = st.text_area(
            "Your request",
            key="new_request",
            placeholder="e.g. I would like a single tooth implant. I can pay at most 2,000 TL a "
            "month, and my down payment is 10,000 TL.",
            height=120,
        )
        note = st.text_area(
            "Health note (optional; only the Clinical agent reads it)", key="new_note"
        )
        adult = st.checkbox("The applicant is 18 or older", key="new_adult")
        st.markdown("**The applicant's form** (the credit assessment reads only this)")
        columns = st.columns(3)
        values: dict[str, int] = {}
        for i, (name, (label, _, low, high)) in enumerate(FIELDS.items()):
            values[name] = int(
                columns[i % 3].number_input(
                    label, min_value=low, max_value=high, step=1, key=f"new_{name}"
                )
            )
        engine = model_choice("new_engine")
        row = graph_choice("new_row", engine)
        st.caption(live_budget())
        sent = st.form_submit_button("Send to P", type="primary")
    if not sent:
        return
    try:
        profile = FinancialProfile(
            monthly_net_income_kurus=values["income"] * 100,
            monthly_debt_payments_kurus=values["debts"] * 100,
            bureau_score=values["score"],
            delinquencies_24m=values["late"],
            credit_history_months=values["history"],
            revolving_utilisation_pct=values["usage"],
        )
        case = live.custom_case(request, note, adult, profile)
        llm = live.make_llm(engine)
    except ValidationError as error:
        st.error(f"The form is not valid: {error.error_count()} field(s) out of range.")
        return
    except (live.NotLive, MissingCredential) as error:
        st.error(f"Cannot start: {error}")
        return
    human = HumanPatient()
    run = live.LiveRun.of_case(case, world(), llm, human, runs_root(), engine, row)
    talk = Talk(run=run, human=human)
    talk.chat.append(("user", plain(case.request)))
    st.session_state[KEY] = talk
    st.rerun()


def main() -> None:
    st.title("New case")
    st.caption(
        "Write what a patient would ask a clinic, and the applicant's form. P plans the payment "
        "and asks you, as the patient, what it needs to know; you accept, counter or reject its "
        "offers. Nothing here is scored: there is no hidden truth to score against."
    )
    if KEY not in st.session_state:
        _form()
        return
    conversation(KEY)
    if st.session_state[KEY].run.done and st.button("Start a new case", key="new_again"):
        del st.session_state[KEY]
        st.rerun()


main()
