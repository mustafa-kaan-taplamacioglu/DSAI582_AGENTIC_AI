"""A score with every field set to a plain success, for tests that change a few."""

from decimal import Decimal

from medivade.evaluation.scoring import Score


def score_of(task_id: str, **fields: object) -> Score:
    base: dict[str, object] = {
        "task_id": task_id,
        "row": "X",
        "run": 0,
        "kind": "plain",
        "difficulty": "easy",
        "vertical": "dental",
        "phrasing": "seen",
        "expected_action": "offer",
        "action": "offer",
        "stop": "submitted",
        "success": True,
        "violations": (),
        "preferences": {},
        "cost_kurus": 100,
        "oracle_cost_kurus": 100,
        "conflict_ok": None,
        "grounded": None,
        "faithful": True,
        "questions": 0,
        "offers": 1,
        "repeated_offers": 0,
        "llm_calls": 2,
        "tool_calls": 4,
        "input_tokens": 10,
        "output_tokens": 5,
        "cost_usd": Decimal("0.01"),
        "latency_s": 1.0,
    }
    return Score.model_validate(base | fields)
