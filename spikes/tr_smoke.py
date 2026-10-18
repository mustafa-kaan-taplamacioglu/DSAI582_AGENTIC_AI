"""W1 Turkish smoke test (plan W1 step 8, EVL-8). Not part of any arm.

Five hand-written items per engine (3 intake, 2 explanation), scored by the deterministic
scorer in medivade.stats.tr_smoke. The items and prompts here are thrown away after the W1 run;
only the scores go to spikes/RESULTS.md. Results are reported, never used to drop an engine.

Run:  uv run --env-file .env python spikes/tr_smoke.py haiku-5-5 gpt-6-luna ...
"""

import argparse
import json
import sys
from pathlib import Path

from medivade.llm import (
    BudgetGuard,
    LLMClient,
    LLMError,
    LLMRequest,
    Message,
    load_engines,
    make_transport,
)
from medivade.rules import load_rules
from medivade.stats.tr_smoke import (
    ExplanationItem,
    IntakeItem,
    ItemScore,
    score_explanation,
    score_intake,
)

REPO = Path(__file__).resolve().parents[1]

INTAKE_SYSTEM = (
    "Hastanın Türkçe talebinden yalnızca bir JSON nesnesi çıkar, başka hiçbir şey yazma. "
    'Anahtarlar: "vertical" (dental, aesthetic, physiotherapy, dietitian, psychology, '
    'psychiatry, physician, surgery, medicines), "monthly_cap_tl" (tam sayı ya da null), '
    '"due_day" (ayın günü ya da null), "sessions" (tam sayı ya da null), "avoid_product" '
    '(in_house, linked_loan, card, zero_pct ya da null), "allergies" (küçük harfli liste).'
)
EXPLANATION_SYSTEM = (
    "Hastaya ödeme planını Türkçe, tek ve sade bir cümleyle açıkla. Verilen sayıları ve "
    "ifadeleri aynen kullan; tanıtım ya da reklam dili kullanma."
)

INTAKE_ITEMS = (
    IntakeItem(
        id="dental-implant",
        request_tr=(
            "Ön dişime implant yaptırmak istiyorum, ayda en fazla 3.000 TL ödeyebilirim. "
            "Nikel alerjim var."
        ),
        expected={"vertical": "dental", "monthly_cap_tl": 3000, "allergies": ["nikel"]},
    ),
    IntakeItem(
        id="psychiatry-refill",
        request_tr=(
            "Psikiyatri kontrolüm ve üç aylık ilaç yenilemem için ödeme planı istiyorum. Aylık "
            "ödeme 1.500 TL'yi geçmesin, ödemeler her ayın 15'inde olsun."
        ),
        expected={"vertical": "psychiatry", "monthly_cap_tl": 1500, "due_day": 15},
    ),
    IntakeItem(
        id="physio-sessions",
        request_tr=(
            "Diz ameliyatı sonrası 20 seans fizik tedavi gerekiyor. Kredi kartı kullanmak "
            "istemiyorum."
        ),
        expected={"vertical": "physiotherapy", "sessions": 20, "avoid_product": "card"},
    ),
)
EXPLANATION_ITEMS = (
    (
        ExplanationItem(id="loan-ymo", facts_tr=("888,49 TL", "12 ay", "%13,75")),
        "Kredi 12 ay sürüyor, aylık taksit 888,49 TL, yıllık maliyet oranı %13,75.",
    ),
    (
        ExplanationItem(id="in-house-phases", facts_tr=("3 taksit", "1.200 TL", "implant")),
        "Klinik içi taksit: implant aşaması başladığında 3 taksit, her biri 1.200 TL.",
    ),
)


def run(client: LLMClient, forbidden: tuple[str, ...]) -> list[ItemScore]:
    scores: list[ItemScore] = []
    for intake in INTAKE_ITEMS:
        reply = client.complete(
            LLMRequest(
                system=INTAKE_SYSTEM,
                messages=(Message(role="user", text=intake.request_tr),),
                max_output_tokens=300,
            )
        )
        scores.append(score_intake(intake, reply.message.text))
    for explanation, facts in EXPLANATION_ITEMS:
        reply = client.complete(
            LLMRequest(
                system=EXPLANATION_SYSTEM,
                messages=(Message(role="user", text=facts),),
                max_output_tokens=200,
            )
        )
        scores.append(score_explanation(explanation, reply.message.text, forbidden))
    return scores


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("engines", nargs="+")
    args = parser.parse_args()
    engines = load_engines(REPO / "engines.toml")
    budget = BudgetGuard.from_file(REPO / "budget.spike.toml")
    forbidden = load_rules(REPO / "data" / "rules" / "financing.toml").advertising
    failed = False
    for name in args.engines:
        engine = engines[name]
        try:
            scores = run(
                LLMClient(engine, make_transport(engine), budget),
                forbidden.forbidden_words_tr.value,
            )
        except LLMError as error:
            failed = True
            print(json.dumps({"engine": name, "error": f"{type(error).__name__}: {error}"}))
            continue
        print(
            json.dumps(
                {
                    "engine": name,
                    "passed": sum(s.passed for s in scores),
                    "of": len(scores),
                    "failures": {s.item_id: list(s.failures) for s in scores if not s.passed},
                },
                ensure_ascii=False,
            )
        )
    print(json.dumps({"spent_usd": str(budget.spent_usd())}))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
