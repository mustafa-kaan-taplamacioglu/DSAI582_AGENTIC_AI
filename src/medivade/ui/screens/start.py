"""Start here: a guide for a first visit. What this computer has for the pages that need more
than the repo (plan/onboarding-platforms.md, D-4), what each page does and what it needs, a first
case in ten minutes, what happens inside a case, and the words the other pages use
(plan/feedback-clarity.md, B1). It reads the live budget, which keys are set (never their
values), whether Ollama answers and which runs have traces; it starts no run."""

import os

import pandas as pd
import streamlit as st

from medivade.ui.views import (
    ACTIONS,
    live_budget,
    plain,
    reading_key,
    runs_root,
    setup_rows,
)

# How to add what the setup table finds missing, on macOS, Linux and Windows. Code blocks keep
# the dollar sign of PowerShell from being read as maths.
SETUP_HELP = """
**A model's key, for New case and Sample cases.** In the repo folder, copy `.env.example` to
`.env`, write the key after its `=`, then start the app again with the key file. Git ignores
`.env`, so the key stays on this computer. A live run spends from `budget.live.toml`, about half
a cent.

```
# macOS or Linux
cp .env.example .env
uv run --env-file .env medivade app

# Windows (PowerShell)
Copy-Item .env.example .env
uv run --env-file .env medivade app
```

**Ollama, for the local model.** Install it from ollama.com, pull the model, and serve it with
the context the model study used. A local case takes several minutes; pick the fixed pipeline.

```
ollama pull qwen3.5:4b

# macOS or Linux
OLLAMA_CONTEXT_LENGTH=16384 ollama serve

# Windows (PowerShell)
$env:OLLAMA_CONTEXT_LENGTH = "16384"; ollama serve
```

**Traces, for Replay and Review queue.** Your own live runs write theirs. The evaluation's are
the file `medivade-traces-v2-2026-10-19.tar.gz` (22 MB) of the repository's release
`traces-v2-2026-10-19`: download it into the repo folder, unpack it there, and reload this page.
`tar` comes with macOS, Linux and Windows 10 or later.

```
tar xzf medivade-traces-v2-2026-10-19.tar.gz
```
"""

# Each page: its script, title, what it does, and what it needs. (A bare string below a
# constant would be drawn on the page: Streamlit shows the literals a page script leaves.)
PAGES = (
    (
        "screens/overview.py",
        "Overview",
        "what Medivade is, its architecture, the headline results",
        "nothing",
    ),
    (
        "screens/new_case.py",
        "New case",
        "write your own case and talk to P as the patient, on the model and task graph you pick; "
        "not scored",
        "the chosen model's key in .env (Anthropic for Haiku 5.5, the default) or Ollama "
        "for the local model; spends from the live budget",
    ),
    (
        "screens/samples.py",
        "Sample cases",
        "run P on a prepared case, on the model and task graph you pick, with the simulated "
        "patient (scored) "
        "or you",
        "the chosen model's key in .env (Anthropic for Haiku 5.5, the default) or Ollama "
        "for the local model; spends from the live budget",
    ),
    (
        "screens/results.py",
        "Results",
        "the evaluation on 200 test tasks",
        "nothing: it reads the committed results",
    ),
    (
        "screens/replay.py",
        "Replay",
        "any run, step by step",
        "traces: your live runs, or the evaluation's from the release traces-v2-2026-10-19",
    ),
    (
        "screens/review.py",
        "Review queue",
        "approve or override each case a run escalated",
        "traces, as Replay",
    ),
)

# A case, step by step, in plain words.
INSIDE = (
    "**The Orchestrator** (LLM) plans the case as a task graph: which steps run, in which "
    "order, under which condition. The harness checks the graph and runs it.",
    "**Intake** (LLM) reads the request and asks you what is missing; P asks at most three "
    "questions in a case.",
    "**Clinical** (LLM) is the only agent that reads the health note; **Credit** (code) scores "
    "the applicant's form, which has no health field. The two run in parallel.",
    "**The Planner** (LLM) prices the treatment and calls **the solver**, which computes the "
    "plan: when each phase starts, which product pays it, the term, the down payment and the "
    "monthly instalment. When your wishes cannot all hold, the solver names the ones in "
    "conflict, and the Planner's instructions tell it to ask which matters least.",
    "**Compliance** (code) checks the plan against the financing rules; a plan that breaks one "
    "goes back to the Planner.",
    "**You** get the offer: accept it, counter it or reject it. A counter or a rejection "
    "sends it back to the Planner, for at most four rounds.",
    "**The Explainer** (LLM) writes the explanation, and the harness checks every number in "
    "it against the tools and your request. Unless the case was escalated or declined on the "
    "way, code, not a model, sets the final action.",
)

# The words the other pages use.
WORDS = {
    "Harness": "the plain Python code around the models: it runs what a model asks for, checks "
    "it and records it. The models only read and write text; every amount, date and rate of a "
    "plan comes from a tool.",
    "Red flag": "a health finding that sends the case to a physician; the case is escalated.",
    "Credit envelope": "what the credit assessment allows: the products open to the applicant, "
    "with their rates, terms and caps, and a monthly limit.",
    "Infeasibility core": "the wishes that cannot all hold together, as the solver reports "
    "them; the Planner is told to ask which one to give up.",
    "Task graph": "the Orchestrator's plan of a case: its steps, their order and conditions.",
    "Feedback loop": "the rounds of plan, check and offer; at most four.",
    "Wilson interval": "the 95% interval of a success rate: the lines on the Results chart.",
    "Fixed pipeline": "P without the Orchestrator: the same agents, tools and feedback loop in "
    "one order for every case, as in the ablation P-plan; the surer choice for the local model.",
    "Trace": "the record of a run: every model reply, tool call and step, from which Replay "
    "rebuilds it.",
}


def _before() -> None:
    st.header("Before you start")
    st.markdown(
        "Overview, Start here and Results work as soon as the app opens. New case and Sample "
        "cases need a model: its provider's key in `.env`, or Ollama for the local model. "
        "Replay and Review queue need traces. What this computer has now:"
    )
    st.table(pd.DataFrame(setup_rows(os.environ, runs_root())).set_index("what"))
    with st.expander("How to add what is missing, on macOS, Linux or Windows"):
        st.markdown(SETUP_HELP)


def _pages() -> None:
    st.header("What each page does")
    st.table(
        pd.DataFrame(
            [
                {"page": title, "what it does": does, "what it needs": needs}
                for _, title, does, needs in PAGES
            ]
        ).set_index("page")
    )
    st.caption(live_budget())


def _first_case() -> None:
    st.header("Your first ten minutes")
    st.markdown(
        "1. **Run a prepared case.** On *Sample cases*, pick a case, a model and a task graph "
        "(the fixed pipeline for the local model), keep *Simulated patient* and press *Run P on "
        "this case*. P works on its own; at the end you get the "
        "decision, the explanation and the plan. *Show how P worked on it* opens the run step by "
        "step: its questions, offers and score."
    )
    st.page_link("screens/samples.py", label="Open Sample cases", icon=":material/list_alt:")
    st.markdown(
        "2. **Look inside it.** On *Replay*, choose the run named `live-` and today's date, then "
        "the case. The tabs show the task graph (green steps ran), every step, the feedback loop "
        "round by round, and the decision."
    )
    st.page_link("screens/replay.py", label="Open Replay", icon=":material/replay:")
    st.markdown(
        "3. **Be the patient.** On *New case*, press *Fill in an example* or write your own "
        "request, health note and form, pick a model and a task graph, then *Send to P*. "
        "Answer each question in your own words. To an offer, press *Accept*, *Counter* (say "
        "what you want changed) or *Reject*. "
        "P waits ten minutes for each reply. The case is not scored: there is no hidden truth."
    )
    st.page_link("screens/new_case.py", label="Open New case", icon=":material/edit_note:")
    st.markdown(
        "4. **See how P compares.** On *Results*, the evaluation on 200 test tasks; "
        "*How to read this table* explains each row and column."
    )
    st.page_link("screens/results.py", label="Open Results", icon=":material/bar_chart:")
    st.markdown(
        "5. **Decide an escalation.** On *Review queue*, pick a run and an escalated case, then "
        "approve it or override it with a note. Decisions are kept apart from the run and change "
        "no score."
    )
    st.page_link("screens/review.py", label="Open Review queue", icon=":material/flag:")


def _inside() -> None:
    st.header("What happens inside a case")
    st.markdown("\n".join(f"{i}. {step}" for i, step in enumerate(INSIDE, start=1)))
    st.markdown(
        "**The four actions:**\n\n" + "\n".join(f"- {plain(text)}" for text in ACTIONS.values())
    )


def main() -> None:
    st.title("Start here")
    st.caption(
        "A guide for a first visit: what this computer has, what each page does and needs, a "
        "first case in ten minutes, what happens inside a case, and the words the other pages "
        "use."
    )
    _before()
    _pages()
    _first_case()
    _inside()
    st.header("Words")
    st.markdown("\n".join(f"- **{word}**: {plain(text)}" for word, text in WORDS.items()))
    with st.expander("The rows and columns of the results"):
        reading_key()


main()
