"""Replay: any run's trace, step by step. It opens on P's first test run."""

import streamlit as st

from medivade.evaluation.scoring import Score
from medivade.replay import load_scores, read_replay
from medivade.ui.views import run_names, runs_root, show_replay

FIRST = "test-p-r0"


def _label(stem: str, scores: dict[tuple[str, int], Score]) -> str:
    task_id, _, repeat = stem.rpartition("-r")
    found = scores.get((task_id, int(repeat))) if repeat.isdigit() else None
    if found is None:
        return stem
    return f"{stem} · {found.kind} · {'success' if found.success else 'failed'}"


def main() -> None:
    st.title("Replay")
    root = runs_root()
    names = run_names(root)
    if not names:
        st.info(f"No run with traces under {root}.")
        return
    left, right = st.columns(2)
    run = left.selectbox(
        "Run", names, index=names.index(FIRST) if FIRST in names else 0, key="replay_run"
    )
    run_dir = root / run
    scores = load_scores(run_dir)
    traces = {_label(p.stem, scores): p for p in sorted((run_dir / "traces").glob("*.jsonl"))}
    case = right.selectbox("Case", list(traces), key="replay_case")
    if case is None:
        st.info(f"{run} has no traces.")
        return
    replay = read_replay(traces[case])
    show_replay(replay, scores.get((replay.task_id, replay.run)))


main()
