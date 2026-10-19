# W1 spike results

Run on 2026-10-18 under `budget.spike.toml` ($5 ceiling). Ledger: `runs/spend/w1-spike.jsonl`.

## Engine spike: Claude Haiku 5.5 (`spikes/engines.py haiku-5-5`)

The exchange was multi-turn: a question → the model calls `finance_apr` → the tool result goes
back → the model answers. The spike asked in the system's earlier language; the recorded
exchanges in `tests/fixtures/llm/haiku-5-5/` had their text translated into English on
2026-10-19, and `tests/llm/test_recorded.py` checks them.

| Measure | Value |
|---|---|
| Model ID returned | `claude-haiku-5-5` |
| Thinking | `{"type": "disabled"}` accepted; 0 thinking tokens on both turns |
| Turn 1 | `tool_use`: `finance_apr(net_disbursed_kurus=995000, instalment_kurus=88849, months=12)`. The arguments are correct: 9,950 TL net, 888.49 TL, 12 months. |
| Turn 2 | `end`: "With the 50 TL file fee deducted up front included, the annual cost rate of this loan is 13.75%." (translated) |
| Latency | 1.66 s, then 1.13 s |
| Tokens | 1,482 in and 243 out, over 2 calls |
| Cost | $0.00027 |

## Language smoke test

A W1 smoke test of 5 hand-written items (3 intake, 2 explanation) passed 5 of 5. Its script was
removed on 2026-10-19, when the project moved to English (`plan/english-system.md`); it is in git
history.

## Spend

The total for W1 is **$0.0005236** over 7 calls, against the $5 ceiling.

## What this means for the budget (estimate, to be confirmed at W5)

A real agent call carries system prompts, tool schemas and case context. We assume about 5k
input and 400 output tokens per call, and about 12 calls per task for P.

- **Cost per task** at Haiku 5.5 prices ($0.10 in, $0.50 out per MTok): about $0.006 input
  plus $0.0025 output, so about **$0.009 per task**.
- **Test runs:** 200 tasks × about 10 LLM runs, counting P and S three times plus NoTools and
  the three ablations, is about 2,000 task runs, or about **$18**.
- **Dev runs (W4–W5):** 20 tasks × 6 rows × up to 10 prompt iterations is about 1,200 task
  runs, or about **$11**.

These are guesses until the first real agent runs are traced. The budget guard enforces
whatever Kaan approves.
