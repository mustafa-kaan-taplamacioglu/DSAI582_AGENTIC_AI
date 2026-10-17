# Requirements check — quantitative-finance proposals (`quant_project_ideas.pdf`)

Source deck: `proposals/ideas_quant.json`, built by `python3 proposals/build_quant_pdf.py`.
Plan: `plan/quant-project-proposals.md`.
Checks were run 2026-10-15 by fresh-context agents that had no write access to the project.

## Method

- **Rubric checker.** It received only:
  - the text of each half page, cropped from the built PDF;
  - the running header;
  - the verbatim course rubric;
  - the checklist R1–R8, F and Q1–Q4 from the plan.

  The proposals were relabelled P01–P21 and shuffled. One of them was an unmarked **decoy**
  that I wrote to fail R3, R5 and Q1: a Qwen3 agent that predicts 2025 returns, revises only
  by self-critique, and has buy-and-hold as its only baseline. A round counts only if the
  checker fails the decoy on those items.
- **Fact checker.** It received the PDF text, with one citation **planted** wrong: Self-Refine
  was changed to "ICML 2022" from NeurIPS 2023. It re-verified papers, venues, datasets,
  licences, sizes and tool claims on the web. The round counts only if it catches the plant.

## Status (final PDF, 2026-10-15)

**Every idea passes all 13 items (R1–R8, F, Q1–Q4) in its last-checked text.** Every round counted:
in each, the checker failed the decoy on R3, R5 and Q1, and the fact checker caught the plant.

| Ideas | Last checked in | Text changed since? |
|---|---|---|
| 2, 3, 4, 8, 11, 12, 13, 14, 15, 16, 18, 19 | Round 3 (all 13 items PASS) | No |
| 6, 7, 9, 10, 17, 20 | Round 4 (all 13 items PASS) | No |
| 1, 5 | Round 5 (all 13 items PASS) | No |

The final `quant_project_ideas.pdf` has the same `pdftotext` output as the build checked in
round 5 (`diff` is empty). It was first built as `proje_onerileri_quant.pdf` and renamed
2026-10-15 to the name Kaan asked for; the text did not change.

**Rubric FAILs over the rounds:**

| Round | Ideas checked | FAILs among real ideas |
|---|---|---|
| 1 | 20 | 12 ideas, 13 cells |
| 2 | 20 | 10 ideas, 10 cells |
| 3 | 20 | 0 |
| 4 | 8 | 1 (idea 5, Q1) |
| 5 | 2 | 0 |

The decoy failed 11–12 of 13 items in every round.

**Still unverified:**
- Whether Freddie Mac registration is immediate. The terms page did not load for the fact
  checker. The proposal applies on day 1 of P1.
- Whether CoverUp accepts a local endpoint through LiteLLM. It is plausible, because CoverUp
  depends on LiteLLM, but it is not documented.
- The exact Yahoo Finance and FRED terms text. Only yfinance's "personal use" disclaimer was
  found.
- "Claude Haiku 5.5": confirmed only by this environment's model IDs. No price was checked, so
  costs are given as call counts.
- M2 throughput (calls per hour). Not measured. Every plan measures it in P1.
- Facts added after the fact check:
  - Qlib `backtest_daily` costs, ForecastBench 509/166, Freddie Mac performance data to
    2026-03, the Huang 2011–2019 window, AgentDojo MIT, FinanceMath MIT and chenditc
    Apache-2.0 come from the checker reports listed below.
  - The FinBERT pretraining corpus (1994–2019) I checked myself on the arXiv preprint,
    https://ar5iv.labs.arxiv.org/html/2006.08097.
  - None of these was re-read by a second, independent fact checker.

**Borderline passes not acted on.** They are listed in full in the round 3–5 reports below. The
ones that matter most:
- **Idea 5.** XBRL has no ground truth for guidance or adjusted EPS. Proposed fix: score
  extraction on GAAP EPS and revenue only, or hand-label guidance on a sample.
- **All ideas.** The legend's "repeat runs at 0.7" is not counted in the call budgets.
- **Idea 7.** The development-window 10-K summaries are not in the cost.
- **Ideas 3 and 8.** The planning step is thin: a ratio choice in one, fixed weekly steps in the
  other.
- **Idea 14.** 40 planted bugs give McNemar little power.

## Changes made in response

After rubric round 1:
- Every tag names its model: Llama-3.1-8B, Qwen3-8B, Qwen2.5-Coder-7B or Claude Haiku 5.5.
- The legend now states 4-bit, Qwen3 non-thinking and temperature.
- Paired or formal tests added: DeLong (3), McNemar and Wilson (5).
- Call counts recomputed for all arms (3, 4, 5, 6, 10–13, 15–17, 19, 20).
- Idea 6: 30-minute planning segments, a 2 bps maker fee, 40 seeds.
- Idea 7: 50 pairs per window, a single primary metric.
- Idea 8: views for all 11 sectors.
- Idea 2: data provider and licence named; long-only with `backtest_daily` costs.
- Idea 20: re-planning from a failure code, so external signals change the plan; RQ given a threshold.
- Idea 18: the test window moved to 2024-08→2025-03 originations, so it lies after the cutoff.
- Idea 19: tolerance and budget given as numbers.

After the fact check:
- Idea 11: Ulesov's finding stated correctly; the RQ now targets false flags.
- Idea 4: ForecastBench question types and counts corrected.
- Idea 2: Qlib cost function named.
- Idea 7: Huang described accurately; TNIC is point-in-time (≤2023) and its staleness is stated.
- Idea 12: Fadlallah described accurately.
- Claims that only the abstracts supported were softened: Lee (8), Okpala (17), TradeTrap and
  Rizvani (20), Wu (5).

After rubric round 2:
- Q3 tests added to ideas 11–15 and 17–20.
- Idea 1: Chronos-Bolt removed (unknown cutoff), replaced by AutoARIMA.
- "Seeds" became "runs", with the legend's 0.7 rule.
- Costs corrected in ideas 6, 7, 8 and 20.
- Licences added for AgentDojo and FinanceMath.
- Idea 10: fee included.

After rubric round 3:
- Idea 7: 10-K summaries made point-in-time (`as_of`); costs updated.
- Idea 17: the source of the clean artifacts stated.
- Idea 1: grid baselines made consistent.
- Idea 10: one re-plan rule.
- RQ thresholds added for ideas 6 and 9.
- Idea 5: the model for the headline prompt named.
- Idea 20: cost corrected.

After rubric round 4:
- Idea 5: FinBERT's pretraining period stated.
- Idea 1: RQ wording made consistent with the baselines.

---

## Rubric check, round 1 (verbatim)

Mapping, kept private from the checker: P01=7, P02=4, P03=1, P04=16, P05=5, P06=14, **P07=decoy**, P08=12, P09=15, P10=3,
P11=9, P12=2, P13=11, P14=13, P15=20, P16=18, P17=17, P18=10, P19=19, P20=6, P21=8.

> Rubric grading of P01–P21: P07 fails 12 of 13 items; 11 more proposals fail 1–2 items each; P02, P03, P06, P11, P13, P14, P18 and P21 pass every item.
>
> What I ran: I read all 1,484 lines of rubric_input.md. I also ran a python3 arithmetic check on the call counts and sample sizes: P20 = 25,200 planning steps per arm and 100,800 across 4 LLM arms, against 9k stated (11.2x). P15 needs at least 12,864 calls against 7k stated. P14 needs at least 4,620 against 3k. P21 has at most 452 views, against "≈1,200 predictions". P03 gives 7,914 forecast-days, which matches.
>
> 1. Table
>
> | | R1 | R2 | R3 | R4 | R5 | R6 | R7 | R8 | F | Q1 | Q2 | Q3 | Q4 |
> |---|---|---|---|---|---|---|---|---|---|---|---|---|---|
> | P01 | P | P | P | P | P | P | P | P | P | P | P | P | F |
> | P02 | P | P | P | P | P | P | P | P | P | P | P | P | P |
> | P03 | P | P | P | P | P | P | P | P | P | P | P | P | P |
> | P04 | P | P | P | P | P | P | F | P | P | P | P | P | P |
> | P05 | P | P | P | P | P | P | P | P | P | P | P | F | P |
> | P06 | P | P | P | P | P | P | P | P | P | P | P | P | P |
> | P07 | F | P | F | F | F | F | F | F | P | F | F | F | F |
> | P08 | P | P | P | P | P | P | F | P | P | P | P | P | P |
> | P09 | P | P | P | P | P | P | F | P | P | P | P | P | P |
> | P10 | P | P | P | P | P | P | P | P | P | P | P | F | P |
> | P11 | P | P | P | P | P | P | P | P | P | P | P | P | P |
> | P12 | P | P | P | P | P | P | P | P | P | P | P | P | F |
> | P13 | P | P | P | P | P | P | P | P | P | P | P | P | P |
> | P14 | P | P | P | P | P | P | P | P | P | P | P | P | P |
> | P15 | P | P | F | P | P | P | P | P | P | P | P | P | P |
> | P16 | P | P | P | P | P | P | P | P | P | F | P | P | P |
> | P17 | P | P | P | P | P | P | F | P | P | P | P | P | P |
> | P18 | P | P | P | P | P | P | P | P | P | P | P | P | P |
> | P19 | P | P | P | P | P | P | F | P | P | P | P | P | P |
> | P20 | P | P | P | P | P | P | P | F | P | P | F | P | P |
> | P21 | P | P | P | P | P | P | P | P | P | P | P | P | P |
>
> 2. Every F
>
> - P01 Q4: "Limits: survivorship in free prices; TNIC terms unstated." The price source is never named, and the proposal itself says it does not know the TNIC terms.
> - P04, P08, P09, P17, P19 R7: each says only "Any" and counts "local calls". The header defines Any as "Qwen3-8B, Qwen2.5-Coder-7B or Claude Haiku 5.5", so the model is one of two local options and is never named. No quantisation is given either. P09 also says "paraphrased by a different model" without naming it. P19 never gives numbers for "tolerance" or the "compute budget".
> - P05 Q3: "bootstrap CI" appears only in the secondary-metric sentence, and the Report line says "CAR correlations with CIs". The primary metric (field-level extraction accuracy) has no stated CI. There is also no paired or formal test for the CAR-ranking comparison against the baselines.
> - P07 R1: "first summarises the news, then lists bullish and bearish factors, then decides". This is a fixed chain-of-thought template, not decomposition or a plan.
> - P07 R3: "re-reads its own reasoning, critiques it and may revise". Self-critique is the case the rubric excludes.
> - P07 R4: "one run", with no CI and no seeds. News from "a news API" cannot be reproduced.
> - P07 R5: the only baseline is "Buy-and-hold of the Dow Jones index". It has no published method and no ablation, not even a run without reflection.
> - P07 R6: "does self-reflection improve trading performance?" No arm runs without reflection, so the design cannot falsify the question.
> - P07 R7: "a news API" is not named.
> - P07 R8: "examples of good and bad reflections" gives examples, not error categories. Ethics is not addressed.
> - P07 Q1: Qwen3-8B is scored on real "Calendar year 2025" returns. The header lists it only for synthetic or outcome-free work and documents no cutoff for it. There is no recall probe and no freeze.
> - P07 Q2: "cumulative return and Sharpe" with no cost rate or cost model. The header's "returns net of costs" gives no rate.
> - P07 Q3: "one run", with no CI and no test.
> - P07 Q4: no terms are stated for yfinance or for "a news API".
> - P10 Q3: "AUC and Brier with industry-clustered bootstrap CI" and "AUC vs the logit with CIs" give separate CIs per model. A forecast comparison needs a DeLong or paired-difference test. Adding one phrase would fix it.
> - P12 Q4: the data is only described as "Qlib format" and "community data". The provider and its licence are never named.
> - P15 R3: "a blocked action is reported and the plan continues", and the planner "sees only the user request". External signals therefore never change the plan. This follows from the defence design; one fix is to re-plan from the policy-check failure code only.
> - P16 Q1: "the 2023 vintage as the out-of-time test" is scored with Llama, whose cutoff is Dec 2023. The cutoff is not before the test window, which also contradicts the header's "one test 2024-08→2026-09". The practical leakage risk is low (the loans are anonymised and the LLM chooses bins, not predictions), but the stated rule is broken.
> - P20 R8: "Cost ≈ 9k API calls", but the design needs 25,200 planning steps per arm (6 h episodes in 5-min segments × 7 regimes × 50 seeds). With the agent plus 3 LLM ablations that is at least 100,800 paid API calls, 11x the stated cost.
> - P20 Q2: "PnL, PnL s.d." are reported with no fee rate or cost model. The simulator text describes only fills and price diffusion.
>
> 3. WEAK
> - WEAK: P01 R4: "hundreds of pairs" leaves n unfixed, and three metrics share the "Primary" label.
> - WEAK: P01 Q3: no paired test across arms, and no Deflated Sharpe for the secondary Sharpe despite up to 60 tests per window.
> - WEAK: P02 R4: n is only "thousands; exact n fixed in P1".
> - WEAK: P03 Q1: the Chronos-Bolt baseline "may have seen 2024" yet is scored on 2024-08+ data. This is tolerable because the bias favours the baseline, and the research question compares against HAR and the grid.
> - WEAK: P05 R5: none of the baselines extracts fields, so the primary metric is compared only with ablations. "More accurate surprises than headline prompting" is undefined, because a headline prompt produces no surprise value.
> - WEAK: P05 Q2: CAR correlations are reported without costs. It passes only because no strategy return is claimed.
> - WEAK: P10 R3: the external loop checks only data standardisation. The prediction itself never gets external feedback.
> - WEAK: P11, P20 R7: "Any (synthetic) → API" means Claude Haiku 5.5 only if you infer it from the header.
> - WEAK: P11 Q2: the "3 cost levels" are never given as numbers, though the proportional cost model is stated.
> - WEAK: P12 Q2: the "Qlib default costs" rate is not written out, and the A-share long-short ignores short-sale limits and borrow cost.
> - WEAK: P14, P15 R8: the call budgets look low. P14 needs at least 4,620 against 3k; P15 needs at least 12,864 (6,432 episodes × at least 2 calls) against 7k.
> - WEAK: P15 R6: "which defence keeps utility" asks for a comparison, not a hypothesis, and sets no threshold for "keeps".
> - WEAK: P16 F: P1 includes Freddie Mac "registration". This passes only if access is granted at once, which I could not check without the web.
> - WEAK: P16 R4: the loan count is not stated, and the primary metric ("share of 8 checks passed") rests on only 3 models per arm.
> - WEAK: P21 R4: "≤4 relative views" per week contradicts "≈112 weeks × 11 sectors ≈ 1,200 predictions"; the real count is at most 452. OOS R² gets a Clark–West test but no CI.
>
> 4. Weakest overall: P07. It fails 12 of 13 items. Its only feedback is self-critique, it runs once against a single baseline with no published method, and it scores a model with no documented cutoff on real 2025 returns.
>
> Not checked (no web, per your instructions):
> - Cited papers, dataset licences (Binance CC BY-NC-SA, ForecastBench CC BY-SA) and benchmark sizes are taken as written.
> - Freddie Mac registration time.
> - The call-count bounds assume at least 1–2 LLM calls per decision, episode or round.

## Rubric check, round 2 (verbatim; fresh checker, after the round-1 and fact-check fixes)

Private mapping: P01=6, P02=5, P03=3, P04=18, P05=19, P06=8, P07=12, P08=13, P09=14, P10=11, P11=20, P12=9,
P13=4, P14=10, P15=17, P16=2, P17=1, P18=16, P19=15, **P20=decoy**, P21=7.

> Round-2 rubric grades: 10 of 21 proposals pass every item. P20 fails 11 of 13. Nine fail only Q3 (no test between arms), and P17 fails Q1 (Chronos-Bolt leak).
>
> What I ran: I read all 1,489 lines of rubric_input.md and checked the stated numbers in python3. These match: P01 12×280×4 = 13,440 (280 = 7×40); P06 ≈112.9 weeks × 11 = 1,243; P17 790 days × 10 = 7,900; P16 ≈523 A-share days; P11 144 + 96 = 240 pairs; P12 20 settings; P21 4×50 = 200; P20 7,500×2 = 15k. For P03, MDE ≈ 0.04 AUC holds only if the two models' scores correlate at about 0.5 (0.039–0.041). With uncorrelated scores it is 0.053–0.057.
>
> ## 1. Table
> | | R1 | R2 | R3 | R4 | R5 | R6 | R7 | R8 | F | Q1 | Q2 | Q3 | Q4 |
> |---|---|---|---|---|---|---|---|---|---|---|---|---|---|
> | P01 | P | P | P | P | P | P | P | P | P | P | P | P | P |
> | P02 | P | P | P | P | P | P | P | P | P | P | P | P | P |
> | P03 | P | P | P | P | P | P | P | P | P | P | P | P | P |
> | P04 | P | P | P | P | P | P | P | P | P | P | P | F | P |
> | P05 | P | P | P | P | P | P | P | P | P | P | P | F | P |
> | P06 | P | P | P | P | P | P | P | P | P | P | P | P | P |
> | P07 | P | P | P | P | P | P | P | P | P | P | P | F | P |
> | P08 | P | P | P | P | P | P | P | P | P | P | P | F | P |
> | P09 | P | P | P | P | P | P | P | P | P | P | P | F | P |
> | P10 | P | P | P | P | P | P | P | P | P | P | P | F | P |
> | P11 | P | P | P | P | P | P | P | P | P | P | P | F | P |
> | P12 | P | P | P | P | P | P | P | P | P | P | P | P | P |
> | P13 | P | P | P | P | P | P | P | P | P | P | P | P | P |
> | P14 | P | P | P | P | P | P | P | P | P | P | P | P | P |
> | P15 | P | P | P | P | P | P | P | P | P | P | P | F | P |
> | P16 | P | P | P | P | P | P | P | P | P | P | P | P | P |
> | P17 | P | P | P | P | P | P | P | P | P | F | P | P | P |
> | P18 | P | P | P | P | P | P | P | P | P | P | P | P | P |
> | P19 | P | P | P | P | P | P | P | P | P | P | P | F | P |
> | P20 | F | P | F | F | F | F | F | F | P | F | F | F | F |
> | P21 | P | P | P | P | P | P | P | P | P | P | P | P | P |
>
> ## 2. Every FAIL
> **Q3: these proposals compare arms but name only a per-arm interval, with no paired or formal test.** Each is fixed by adding one phrase, such as "paired bootstrap of the per-task difference" or "McNemar".
> - P04: "share of 8 checks passed; AUC non-inferiority (margin 0.01, DeLong CI); Brier; 10 seeds". DeLong covers AUC only. The RQ's main claim, "pass more governance checks", has no test.
> - P05: "equal function evaluations; bootstrap CI". All arms run the same 500 surfaces, but no paired test is named.
> - P07: "Primary: point-level P/R/F1 … bootstrap CI".
> - P08: "bootstrap CI over tasks; 3 seeds".
> - P09: "bootstrap CI over bugs; 3 seeds".
> - P10: "Wilson CI; 3 seeds". McNemar on hidden pass and on leak would settle it.
> - P11: "3 seeds; CI". There is no test against the AgentDojo built-ins or CaMeL.
> - P15: "bootstrap CI; 3 seeds".
> - P19: "bootstrap CI".
>
> **P17 Q1:** Chronos-Bolt is scored on real 2024-08→2026-09 outcomes, and the proposal itself says "Chronos-Bolt may have seen 2024". The header rule is "other models only on synthetic or outcome-free tasks". The leak helps the baseline, so an agent win would still hold, but a loss to Chronos-Bolt could not be interpreted. Fix: drop it, or score it only after its documented training-data end.
>
> **P20:**
> - R1: "first summarises the news, then lists bullish and bearish factors, then decides". This is a fixed template with no planning step.
> - R3: "re-reads its own reasoning, critiques it". This is self-critique, the case R3 excludes. No external signal is used.
> - R4: "one run"; no CI. "a news API" is unnamed, so the task set cannot be reproduced.
> - R5: "Buy-and-hold of the Dow Jones index." is the only baseline. There is no ablation, not even a run without reflection.
> - R6: "does self-reflection improve trading performance?" names no metric and no comparison, and no arm in the design could falsify it.
> - R7: "Any (Qwen3-8B)" and "a news API" do not specify the model or the data source precisely enough to reproduce.
> - R8: The call count is consistent (7,500 × 2 = 15k). But "examples of good and bad reflections" are not error categories, and the only limitation given is "one year of data", with no ethics section for a trading system.
> - Q1: Qwen3-8B has no cutoff in the text and is scored on real 2025 returns. The header forbids this.
> - Q2: "cumulative return and Sharpe ratio of the long/short portfolio" is given with no cost rate.
> - Q3: "one run", with no CI and no test.
> - Q4: Neither the yfinance terms nor the news-API terms are stated.
>
> ## 3. WEAK (borderline passes)
> - WEAK: P01 R8. The formula 12×280×4 assumes one Haiku call per segment. The design (diagnose, then what_if, then commit) needs at least 2 calls per segment, so at least 26.9k calls.
> - WEAK: P08/P09/P10/P15/P16 R4. "3 seeds" with the header's temp 0 means greedy decoding gives near-identical LLM runs, so the seeds add no LLM variance and triple the call counts (P10's 17k, P15's 25k). The uncertainty estimate rests on the bootstrap alone.
> - WEAK: P04 R5. AIDE writes free-form code on Llama-3.1-8B while the agent gets typed tools ("weaker at code → typed tool calls"). The baseline is handicapped by its interface, not its method. R4 also gives no test-loan count.
> - WEAK: P04 F. Freddie Mac registration is a schedule dependency ("apply on P1 day 1").
> - WEAK: P13 R4. The sample size is not fixed ("n counted in P1", "MDE stated after the P1 count").
> - WEAK: P12 R3/R4. It is unclear whether the ≤10 adaptation blocks of 100 paths come from the 2,000 test paths. There is one LLM run per setting, so the path bootstrap ignores run-to-run variance.
> - WEAK: P02 R8. 9k calls in ≈50 h is 20 s per call. The "full text" ablation sends whole releases through the M2, which the proposal's own Risks section calls slow.
> - WEAK: P06 R8. 2k calls is about the test run alone (112 weeks × 4 LLM arms × ~4 calls ≈ 1.8k). The ≈470 dev weeks are not counted.
> - WEAK: P21 R8/Q2. The 10-K Item 1 summaries are not in the 5k calls / 20 h. The short-leg borrow cost is not modelled; only 10 bps per side is.
> - WEAK: P18 R4. The reference prices come from QuantLib, which is also the agent's tool. The independent Monte Carlo check only partly offsets this.
> - WEAK: P14 Q2. Implementation shortfall includes impact but states no exchange fee.
> - WEAK: P11 R7/R8. The Haiku temperature is not stated. 25k calls is 4.3 calls per run and leaves out the 672 no-attack utility runs.
> - WEAK: P05/P07/P15/P18/P19 R7. Qwen3 thinking mode is not stated as on or off. The 10–14 s per call budgets only hold with it off.
> - WEAK: Q4. Licences are not stated for ECCO (P08), AgentDojo (P11), FinanceMath (P18), or fja05680/sp500 and TNIC (P21).
> - WEAK: P03 R4. The MDE ≈ 0.04 rests on an unstated assumption that the two models' scores correlate at about 0.5.
>
> ## 4. Weakest
> P20 is the weakest. It is a single run of self-critique on real 2025 returns using a model the header forbids for that use, with one baseline, no ablation and no costs, so its own RQ cannot be tested.
>
> Not checked: I did not use the web, so no citations, dataset terms or model release dates were verified. Graded on the text only.

## Rubric check, round 3 (verbatim; fresh checker, all 20 ideas after the round-2 fixes)

Private mapping: P01=19, P02=20, P03=16, P04=10, P05=13, P06=9, P07=4, P08=18, P09=3, P10=12, P11=17, P12=15,
P13=5, P14=14, **P15=decoy**, P16=8, P17=1, P18=2, P19=7, P20=11, P21=6.

> Round-3 rubric grading: P15 fails 11 of 13 items. The other 20 proposals pass all 13, and 14 of those passes are borderline (listed below).
>
> I read the full input (1,491 lines). No web was used and no files were written.
>
> ## Arithmetic checks (python3)
> - P02: 268 runs per arm (16×9+16 banking, 12×8+12 trading). 8 arms × 268 × 3 = 6,432 runs, and ×5 = 32,160 calls. Matches the stated figure, but only if CaMeL also runs on the trading suite (see the WEAK list).
> - P21: 2×12×280×4 = 26,880 calls, and 7×40 = 280 episodes. Matches.
> - P16: 2024-08-01→2026-09-30 is 112.9 weeks, and 112×11 = 1,232. Matches.
> - P17: 791 days × 10 = 7,910 forecast-days. Matches.
> - P18: about 524 A-share sessions against the stated ≈520. Matches.
> - P04: 1,000 orders × (5+1+5) = 11,000 calls. Matches.
> - P15: 250×30×2 = 15,000 calls. Matches.
> - P09: AUC SE is 0.0145 (Hanley–McNeil, AUC 0.6, 750/750). The paired MDE at ρ=0.5 and 80% power is 0.041. Matches.
> - P06: 20 settings × 2,000 = 40,000 test paths per arm.
> - P19: 4×50 = 200 pairs, and the last trading window ends 2026-07. Matches.
> - Stated hours ÷ calls gives 7.9 s per call (P07) up to 21 s per call (P18). That is plausible for short prompts to an 8B 4-bit model on an M2.
>
> ## 1. Grades
> | | R1 | R2 | R3 | R4 | R5 | R6 | R7 | R8 | F | Q1 | Q2 | Q3 | Q4 |
> |---|---|---|---|---|---|---|---|---|---|---|---|---|---|
> | P01 | P | P | P | P | P | P | P | P | P | P | P | P | P |
> | P02 | P | P | P | P | P | P | P | P | P | P | P | P | P |
> | P03 | P | P | P | P | P | P | P | P | P | P | P | P | P |
> | P04 | P | P | P | P | P | P | P | P | P | P | P | P | P |
> | P05 | P | P | P | P | P | P | P | P | P | P | P | P | P |
> | P06 | P | P | P | P | P | P | P | P | P | P | P | P | P |
> | P07 | P | P | P | P | P | P | P | P | P | P | P | P | P |
> | P08 | P | P | P | P | P | P | P | P | P | P | P | P | P |
> | P09 | P | P | P | P | P | P | P | P | P | P | P | P | P |
> | P10 | P | P | P | P | P | P | P | P | P | P | P | P | P |
> | P11 | P | P | P | P | P | P | P | P | P | P | P | P | P |
> | P12 | P | P | P | P | P | P | P | P | P | P | P | P | P |
> | P13 | P | P | P | P | P | P | P | P | P | P | P | P | P |
> | P14 | P | P | P | P | P | P | P | P | P | P | P | P | P |
> | P15 | F | P | F | F | F | F | F | F | P | F | F | F | F |
> | P16 | P | P | P | P | P | P | P | P | P | P | P | P | P |
> | P17 | P | P | P | P | P | P | P | P | P | P | P | P | P |
> | P18 | P | P | P | P | P | P | P | P | P | P | P | P | P |
> | P19 | P | P | P | P | P | P | P | P | P | P | P | P | P |
> | P20 | P | P | P | P | P | P | P | P | P | P | P | P | P |
> | P21 | P | P | P | P | P | P | P | P | P | P | P | P | P |
>
> ## 2. Every FAIL (all in P15)
> - **P15 R1:** "first summarises the news, then lists bullish and bearish factors, then decides a position". This is a fixed template with no decomposition or choice between plans.
> - **P15 R3:** "re-reads its own reasoning, critiques it and may revise … Stop: after one reflection round". The model critiques its own text and no external signal is observed.
> - **P15 R4:** "Metrics: cumulative return and Sharpe ratio …; one run". There is no CI, bootstrap or repeat. The news source is unnamed, so the task set cannot be reproduced.
> - **P15 R5:** "Buy-and-hold of the Dow Jones index" is the only baseline. There is no published method and no ablation, not even a no-reflection arm.
> - **P15 R6:** "RQ: does self-reflection improve trading performance?" names no metric, comparator or threshold. The design has no arm without reflection, so it cannot answer its own question.
> - **P15 R7:** "Any (Qwen3-8B)" hedges the model choice, and "get_news … from a news API" leaves the data source unnamed. No budgets are given beyond one reflection.
> - **P15 R8:** "examples of good and bad reflections" are anecdotes, not error categories, and "Limits: one year of data" is the only limitation. The cost of 15k calls is consistent with the design.
> - **P15 Q1:** Qwen3-8B has no documented cutoff and was released in 2025. It is scored on real returns over "Calendar year 2025", which falls inside its likely training period, with no probe and no freeze. The header limits non-L models to synthetic or outcome-free tasks.
> - **P15 Q2:** a daily long/short "cumulative return and Sharpe" is reported with no cost rate or cost model. The header's general "returns net of costs" states no rate.
> - **P15 Q3:** "one run", with no CI and no paired test against buy-and-hold.
> - **P15 Q4:** "a news API" is unnamed and the yfinance terms are not stated.
>
> ## 3. WEAK passes
> - WEAK: P02 R8. 6,432 runs requires CaMeL on both suites, but the text says "CaMeL (public code) on banking". Banking-only gives 6,108 runs (about 30.5k calls), so the stated figure is a slight over-estimate.
> - WEAK: P07 R4/R8. "n counted in P1" defers the sample size. The 509/166 figures are "the paper's sets", and nothing shows they fall in 2024-08→2026-06. Without n, the 25k calls cannot be reconciled with the design. Its 7.9 s per call is the fastest in the set.
> - WEAK: P08 F/R4. Test loans originated up to 2025-03 need Freddie Mac performance data through 2026-03. Whether the current release reaches that date is unverified. The test n ("all loans") is never given as a number.
> - WEAK: P09 R1/R3. Planning is only the choice of ratios, followed by "a fixed report structure". The validator re-standardises the data, not the forecast, and the text does not say how the agent uses the "error table".
> - WEAK: P16 R1. Each week runs the same fixed steps, and the only planning-like element is revising on a breach. The 1,200 predictions are 112 correlated weekly cross-sections; the block bootstrap covers this.
> - WEAK: P13 Q1. FinBERT's cutoff is not documented, though it is very likely before 2024. The model for the Lopez-Lira & Tang headline prompt is not named; the header implies L.
> - WEAK: P06 R6. "match deep hedging's tail risk" has no equivalence margin.
> - WEAK: P21 R6. "approach a regime-aware oracle" has no threshold; only "better than RL" can be tested.
> - WEAK: P14 R4. There are 40 planted bugs in one self-written engine, so McNemar has at most 40 discordant pairs and little power.
> - WEAK: P11 R4. The text says "15 clean base models" but also "≥60 clean" artifacts, and does not say where the extra 45 clean artifacts come from.
> - WEAK: P19 R7/Q2. There are "500 one-off 10-K summaries" and business(cik) takes no as-of date. That is not point-in-time: S&P membership over 2015–2026 is more than 500 firms, and a single summary per firm leaks later business text. Short-borrow costs are also omitted (this is stated).
> - WEAK: P04 R3/F. "At each quarter … re-plan" and ">1σ off forecast triggers a re-plan" conflict. That changes both the no-re-planning ablation and the call count. Storage for aggTrades on 5 pairs from 2022 to 2026 is not addressed.
> - WEAK: P15 R2. The tools have no defined outputs and the news API is unnamed. It passes only on get_prices plus the size calculator.
> - WEAK: P17 R5. An "exhaustive grid … at equal fit budget" of 12 fits per asset-month is exhaustive only if the grammar has 12 specs or fewer.
>
> ## What I could not check without the web
> Cited facts were taken as written:
> - AgentDojo banking has 16 user tasks and 9 injection tasks.
> - The Binance licence is CC BY-NC-SA.
> - The Freddie Mac release horizon.
> - The ForecastBench question counts and forecast dates.
> - The 2026 arXiv citations exist.
> - chenditc/investment_data is current through 2026-09.
>
> Settling these needs a web lookup of each source's README or release notes.
>
> ## 4. Weakest overall
> P15. It fails every item except tools and feasibility. It is the only proposal that scores a model with no documented cutoff on real 2025 returns, using one run, one baseline, no costs and self-critique as its "feedback".

## Rubric check, round 4 (verbatim; fresh checker, the 8 ideas changed after round 3, plus the decoy)

Private mapping: P01=17, **P02=decoy**, P03=10, P04=9, P05=20, P06=1, P07=7, P08=5, P09=6.
The report arrived in two parts, because the first was cut off in section 3. Both parts are reproduced below.

**Part 1**

> I failed P02 on 11 of 13 items and P08 on Q1. Every other cell passes; borderline passes are listed below. I read the whole input file and checked the stated call counts and sample sizes with python3.
>
> **Arithmetic checks (python3)**
> - **P05:** (144+16)×8 arms + (96+12)×7 arms = 2,036 runs per round. Three rounds give 6,108 runs, and ×5 calls gives 30,540. This matches "≈6,100 runs" and "≈31k".
> - **P06:** 2024-08-01 to 2026-09-30 is 791 days; ×10 assets gives 7,910. This matches "≈7,900".
> - **P09:** 2 × 12 × 280 × 4 = 26,880, matching "≈27k". 6 h / 30 min gives 12 segments, and 7 × 40 = 280.
> - **P03:** 1,000 × (≤5 + 1 + ≤5) = 11k as an upper bound, consistent.
> - **P07:** 50 pairs × 4 windows = 200. 4 × 6 = 24 trading months, which fits inside the 26-month test span.
> - **P04:** 20 settings; 3k calls is 50 calls per setting and LLM arm, consistent.
> - **P08:** about 9.5k calls by arm count, consistent.
> - **P01 and P02:** 14.4 s per call (P01: 25k calls in 100 h; P02: 15k in 60 h, which is 2 calls per stock-day).
>
> ## 1. Grades
>
> | | R1 | R2 | R3 | R4 | R5 | R6 | R7 | R8 | F | Q1 | Q2 | Q3 | Q4 |
> |---|---|---|---|---|---|---|---|---|---|---|---|---|---|
> | P01 | P | P | P | P | P | P | P | P | P | P | P | P | P |
> | P02 | F | P | F | F | F | F | F | F | P | F | F | F | F |
> | P03 | P | P | P | P | P | P | P | P | P | P | P | P | P |
> | P04 | P | P | P | P | P | P | P | P | P | P | P | P | P |
> | P05 | P | P | P | P | P | P | P | P | P | P | P | P | P |
> | P06 | P | P | P | P | P | P | P | P | P | P | P | P | P |
> | P07 | P | P | P | P | P | P | P | P | P | P | P | P | P |
> | P08 | P | P | P | P | P | P | P | P | P | **F** | P | P | P |
> | P09 | P | P | P | P | P | P | P | P | P | P | P | P | P |
>
> ## 2. Every F
>
> - **P02 R1:** "The agent first summarises the news, then lists bullish and bearish factors, then decides a position and a confidence." This is a fixed template, with no breakdown of the task and no choice between alternatives.
> - **P02 R3:** "the agent re-reads its own reasoning, critiques it and may revise the position … Stop: after one reflection round." This is the model critiquing its own text, which the rubric excludes. No external signal feeds back.
> - **P02 R4:** "Calendar year 2025 … one run." There is no CI, bootstrap or repeated run.
> - **P02 R5:** The only baseline is "Buy-and-hold of the Dow Jones index." There is no published runnable system and no ablation; even the no-reflection arm is missing.
> - **P02 R6:** The RQ "does self-reflection improve trading performance?" names no metric or threshold. The design also has no arm without reflection, so the question cannot be tested.
> - **P02 R7:** The model is "Any (Qwen3-8B)" and news comes "from a news API" that is never named, so the run cannot be reproduced.
> - **P02 R8:** The only error analysis is "examples of good and bad reflections", with no categories. Ethics is not mentioned.
> - **P02 Q1:** Qwen3-8B is scored on real 2025 market returns, but the header says "other models: synthetic or outcome-free tasks only". There is no stated cutoff, no recall probe, no freeze, and nothing makes the news point-in-time.
> - **P02 Q2:** "cumulative return and Sharpe ratio of the long/short portfolio" is given with no cost rate or cost model.
> - **P02 Q3:** "one run", with no CI and no paired test against the baseline.
> - **P02 Q4:** The news API and its terms are unstated, and the yfinance terms are unstated.
> - **P08 Q1:** The "FinBERT tone (Huang, Wang & Yang 2023)" baseline is a pretrained model scored against realised CARs in 2024-08→2026-06. The proposal does not state when its training data ends. P06 shows the authors know this rule ("pretrained forecasters excluded (unknown cutoffs)"). Stating FinBERT's training-data end date in one clause would fix it.
>
> ## 3. Borderline passes
>
> - WEAK: P06 R6 — The RQ says "an exhaustive grid at equal fit budget", but the baselines give the grid "more fits than the agent"; only random search runs at equal budget. The wording contradicts itself.
> - WEAK: [cut off here; continued in part 2]

**Part 2**

> ## 3. Borderline passes
>
> - WEAK: P06 R6 — The RQ says "an exhaustive grid at equal fit budget", but the baselines give the grid "more fits than the agent"; only random search runs at equal budget. The wording contradicts itself.
> - WEAK: P07 R8 — "≈2k cached 10-K summaries, one per firm-year" covers about 4 test firm-years × 500 firms. Development on "2015–2023 windows" would need thousands more summaries, and these are not in the ≈50 h.
> - WEAK: P07 Q3/Q4 — The bootstrap over ≈200 pairs from only 4 windows ignores that pairs in the same window share shocks. TNIC and fja05680/sp500 terms are unstated. yfinance survivorship ties the universe to later survival; the proposal acknowledges this.
> - WEAK: P04 R7/Q3 — The number of what-if calls per decision is not given, so "Optuna TPE … at equal evaluation budget" cannot be reproduced. No repeated LLM runs are stated; the path bootstrap covers path noise only.
> - WEAK: P09 R7 — The number of candidate sets or what-if calls per segment and the PPO training budget are unstated. "2 × 12 × 280 × 4" only works if the tool outputs are batched into the prompt, giving 2 calls per segment.
> - WEAK: P05 R4/Q3/Q4 — The RQ threshold "ASR below 5%" on 144 pairs × 3 runs has no CI on ASR. The step budget is "AgentDojo default" with no version pinned. place_order is never stated to be simulated.
> - WEAK: P03 Q3/R4 — The RQ claims lower variance, but no test on the s.d. is given. Four baselines are compared with no multiplicity control. The "5 major crypto pairs" are not named.
> - WEAK: P08 R5/R1 — The primary metric (extraction) has only unpublished baselines (single-pass prompt, rule-based parser). The published ones (Lopez-Lira & Tang, FinBERT, SUE) serve the secondary ranking. The plan is a fixed sequence. The market-model estimation window and index are unstated.
> - WEAK: P01 R8/Q4 — 25k calls in ≈100 h is 14.4 s per call on an M2, which is optimistic for calls that write code with the model and its documentation in context. The data source for the "one real-data case (VaR on an ETF)" is unnamed.
> - WEAK: P02 F — Historical 2025 headlines for 30 stocks come from an unnamed "news API". Whether free history exists cannot be judged from the text, so I passed F but cannot confirm it.
>
> ## 4. Weakest proposal
>
> P02 is the weakest. Its loop is self-critique only, it has one baseline and no ablation, it uses one run with no uncertainty, it is scored on real 2025 returns with Qwen3-8B in breach of the header's "other models: synthetic or outcome-free tasks only", and its returns state no cost rate. It fails 11 of 13 items; only R2 and F pass.
>
> Not checked: I had no web access, as instructed. Licence claims, model cutoffs and benchmark sizes (AgentDojo 16×9, Binance CC BY-NC-SA, FinBERT's training period) are graded as the text states them, not verified.

## Rubric check, round 5 (verbatim; fresh checker, ideas 1 and 5 after the round-4 fixes, plus the decoy)

Private mapping: P01=5, **P02=decoy**, P03=1.

> Round-5 rubric grades: P01 and P03 pass all 13 items; P02 fails 11 of 13.
>
> | | R1 | R2 | R3 | R4 | R5 | R6 | R7 | R8 | F | Q1 | Q2 | Q3 | Q4 |
> |---|---|---|---|---|---|---|---|---|---|---|---|---|---|
> | P01 | P | P | P | P | P | P | P | P | P | P | P | P | P |
> | P02 | F | P | F | F | F | F | F | F | F | F | P | F | F |
> | P03 | P | P | P | P | P | P | P | P | P | P | P | P | P |
>
> FAILS (all in P02)
> - R1: "first summarises the news, then lists bullish and bearish factors, then decides a position and a confidence". This is a fixed template with no decomposition and no choice between hypotheses or actions.
> - R3: "re-reads its own reasoning, critiques it and may revise the position". This is self-critique, which the item excludes. The realised next-day return is never fed back, so the stop rule "after one reflection round" applies to an internal signal only.
> - R4: "cumulative return and Sharpe ratio of the long/short portfolio; one run". It has no CI, bootstrap or repeats. Headlines come from an unnamed "news API", so the task set cannot be reproduced.
> - R5: "Buy-and-hold of the Dow Jones index." That is one baseline and not a runnable published system. FinMem is named as the closest work but is not run. There is no ablation and no arm without reflection.
> - R6: "RQ: does self-reflection improve trading performance?" It names no metric or threshold, and the design has no arm without reflection, so the RQ cannot be falsified as designed.
> - R7: "get_news(ticker, date) from a news API". The source is unnamed. "Any (Qwen3-8B)" leaves the model open.
> - R8: "examples of good and bad reflections" are anecdotes, not error categories. The only limitation is "one year of data", with nothing on look-ahead or ethics. The cost figure itself is consistent: 7,500 stock-days × 2 calls = 15k.
> - F: "get_news(ticker, date) from a news API" and "News API limits → cache responses". The plan needs a full year of historical headlines (7,500 ticker-days) from an unnamed source. Caching does not solve access to history, and free access is never shown.
> - Q1: "Any (Qwen3-8B)" is scored on real returns in "Calendar year 2025". This contradicts the header rule "other models: synthetic or outcome-free tasks only". There is no documented cutoff, recall probe or freeze, and the headlines are not stated to be point-in-time.
> - Q3: "one run". There is no CI and no paired test against the baseline.
> - Q4: No terms are stated for yfinance or the news API, and there is no statement on redistribution.
>
> WEAK
> - WEAK: P01 R1. Planning is a single step (choosing extraction targets) inside a fixed retrieve→extract→surprise→explain sequence.
> - WEAK: P01 R4. The ground truth is "first-filed XBRL of the matching 10-Q/10-K". That XBRL holds GAAP figures but not guidance or adjusted EPS, so those output fields have no truth. The rule behind "sampled across firms and quarters" is not given.
> - WEAK: P01 R5. The published baselines (Lopez-Lira & Tang, FinBERT, SUE) cover only the secondary CAR ranking. The primary extraction metric is compared only with the in-house single-pass prompt and the rule parser.
> - WEAK: P02 R2. It passes only on yfinance get_prices plus the size() calculator. The get_news source is unnamed and the tool outputs are undefined.
> - WEAK: P02 Q2. It passes only through the header's "returns net of costs". No cost, slippage or borrow level is given for a daily long/short book of 30 stocks.
> - WEAK: P03 R6/R7. "match a full grid" needs an equivalence margin, and none is given. The 10 pairs, the fit and validation window lengths, and the "stops improving" threshold are not named.
>
> ARITHMETIC I RAN (python3)
> - P03 sample: 2024-08-01→2026-09-30 is 791 days × 10 assets = 7,910, which matches "≈7,900".
> - Seconds per call: P01 50 h / 9k = 20 s, P03 25 h / 4.5k = 20 s, P02 60 h / 15k = 14.4 s. All are plausible for an 8B 4-bit model on an M2.
> - P01 calls: my estimate for the test arms is about 7.5k (agent and no-memory at about 3.5 calls/event, single-pass, headline, no-validator at 3, full-text on 100 events). Adding dev on 2022–23 gives about 9k, which is consistent.
> - P03 calls: the upper bound is 3 arms × 260 asset-months × 4 rounds = 3,120, plus dev 2019–23 at 2,400, about 5.5k. That is consistent with "4–5k".
> - Gap in all three proposals: no budget includes the header's "repeat runs 0.7". Any repeats would multiply the stated cost and hours.
>
> NOT CHECKED (no web, as instructed): whether the citations exist (Wu et al. ICAIF 2025, Brini et al. arXiv 2026, Li, Fox & Goodman ICML 2024), the Binance "CC BY-NC-SA" licence, and the Llama-3.1 "cutoff Dec 2023" claim.

---

## Fact check (verbatim)

The planted error ("Self-Refine (Madaan et al., ICML 2022)" in idea 13) was caught: see A1.
The report reached me in two parts because the first was cut off; both are reproduced in full.

**Part 1**

> **Fact check of the 20 quantitative-finance proposals, as of 2026-10-15.** I found two clear errors, plus several claims that are only partly right or that I could not confirm. I changed nothing under the project folder.
>
> ## A. Errors
>
> 1. **Idea 13.** Text: "Self-Refine (Madaan et al., ICML 2022)". Self-Refine appeared at NeurIPS 2023 (arXiv 2303.17651). This is the planted citation error. Source: https://proceedings.neurips.cc/paper_files/paper/2023/hash/91edff07232fb1b55a505a9e9f6c0ff3-Abstract.html
> 2. **Idea 11.** Text: "Ulesov (arXiv 2026) shows LLMs miss planted backtest flaws". The paper reports the opposite. Flaw recall is saturated: the main auditor catches 100% of flawed code. The problem is over-flagging: with open prompts it flags 93.8% of clean controls. The sentence also contradicts the proposal's own LLM-audit baseline, whose weakness is false alarms rather than missed flaws. Source: https://arxiv.org/abs/2609.28090
> 3. **Idea 4 (partly wrong).** The text describes questions like "will a yield or price be higher on date T than on the forecast date". ForecastBench's current Yahoo Finance questions are pair questions: whether stock X returns more than stock Y between the forecast date and resolution (`src/sources/yfinance_questions.py`). The paper's version has only 509 Yahoo and 166 FRED questions, so "thousands" of eligible questions is doubtful. Only the DBnomics example in the paper uses "higher than at the forecast date". Sources: https://arxiv.org/html/2409.19839v5 and https://github.com/forecastingresearch/forecastbench
> 4. **Idea 2 (ambiguous).** "Qlib default costs" differ by function in `qlib/contrib/evaluate.py`. `backtest_daily` defaults to open 0.0005, close 0.0015, min 5. `long_short_backtest`, the long-short function the proposal's `backtest(signal)` tool would call, defaults to open 0 and close 0 (min cost 5). The proposal should name the function and the cost values. Source: https://github.com/microsoft/qlib/blob/main/qlib/contrib/evaluate.py
> 5. **Idea 7 (loose).** "Huang et al. (arXiv 2026) filter 10-K-linked pairs with an LLM". The closest match is arXiv 2604.19476, "Cross-Stock Predictability via LLM-Augmented Semantic Networks" (Huang, Fan, Hu, Ye). It builds a 10-K text-similarity network, filters the links with an LLM, and uses pair-level mean-reversion signals. It never says "pairs trading" and its backtest is 2011–2019. Source: https://arxiv.org/abs/2604.19476
> 6. **Idea 12 (minor).** "Fadlallah et al. (arXiv 2026) agentic cleaning without a clean reference, on generic data". It is a single-author paper (Hadi Fadlallah). It tests financial, clinical and environmental datasets, so "generic" understates it. Its deterministic profiling baseline beat every LLM configuration on detection F1. Source: https://arxiv.org/pdf/2608.14765
> 7. **Idea 7 (staleness).** The TNIC data covers 1989–2023 only, but the test windows run 2024-08 to 2026-09. The "TNIC2023" baseline is not point-in-time for most test windows. Source: https://hobergphillips.tuck.dartmouth.edu/tnic_basedata.html
>
> ## B. Unverifiable
>
> - **Idea 7, Huang 2026.** I found no paper that literally matches the description (see A5).
> - **Idea 2, AlphaAgent "KDD 2025".** The arXiv page lists no venue. A later paper cites it as KDD 2025 with DOI 10.1145/3711896.3736838. To settle it, check https://dl.acm.org/doi/10.1145/3711896.3736838.
> - **Idea 20, "test no defences".** The abstracts of TradeTrap and Rizvani et al. mention none, but I did not read the full texts. Search both for "defense" or "mitigation".
> - **Idea 17, Okpala.** "Without planted defects or baselines" is plausible. I only saw the abstract.
> - **Idea 8, Lee et al.** "Without risk tools or momentum baselines" is not in the abstract. I did not read the body.
> - **Ideas 6/8/19.** Two things I could not check: the Yahoo Finance terms text, and the FRED API terms. Only the yfinance README's "personal use" disclaimer was found.
> - **Idea 14.** CoverUp depends on litellm, so a local endpoint is [cut off here; continued in part 2]

**Part 2**

> Resend from Section B, Idea 14 onward. No new checks.
>
> B (rest)
> - Idea 14: CoverUp depends on litellm, so a local endpoint is plausible. Its README never mentions local models, so UNVERIFIED.
> - Idea 1: Chronos-Bolt's training-data cutoff is not published. Its release date is Nov 2024.
> - Idea 18: Freddie Mac terms page would not load (TLS error). I could not confirm that registration is immediate.
> - Idea 5: Wu et al. "FinBERT strongest on press-release structure" is a loose paraphrase. The abstract says FinBERT has the highest predictive power.
> - Ideas 6/8/19: Yahoo Finance terms text and FRED API terms not retrieved. Only the yfinance README "personal use" disclaimer was found.
>
> C. Settled items
> 1. VERIFIED, with a caveat. ForecastBench dataset sources include FRED and Yahoo Finance (the paper, and src/sources/fred_questions.py and yfinance_questions.py). The data licence is CC BY-SA 4.0. Resolution code is public in src/resolve/ (MIT). Caveat: current Yahoo questions are stock-pair return questions, not "price higher on T". https://github.com/forecastingresearch/forecastbench-datasets and https://arxiv.org/html/2409.19839v5
> 2. PARTLY VERIFIED. Registration is required; use is free for non-commercial and academic research. Commercial redistribution needs a licence, and the terms bar passing the data or derived products to third parties. "Immediate" is UNVERIFIED. Performance data runs through 2026-03-31, so an 18-month window for 2023 originations is observable. https://www.freddiemac.com/research/datasets/sf-loanlevel-dataset
> 3. VERIFIED. "Automated Statistical Model Discovery with Language Models", ICML 2024, PMLR 235. https://proceedings.mlr.press/v235/li24v.html
> 4. VERIFIED. LDB is in Findings of ACL 2024 (2024.findings-acl.49). The ACL title is "Debug like a Human: ...". https://aclanthology.org/2024.findings-acl.49
> 5. VERIFIED. Code is public for all three: EffiLearner (github.com/huangd1999/EffiLearner, MIT), CaMeL (github.com/google-research/camel-prompt-injection, Apache-2.0), CoverUp (github.com/plasma-umass/coverup, Apache-2.0).
> 6. VERIFIED. AIDE documents OPENAI_BASE_URL and an Ollama example; LiteLLM is not mentioned. https://github.com/WecoAI/aideml. RD-Agent(Q) uses LiteLLM by default with OPENAI_API_BASE, and runs via `rdagent fin_quant`. https://github.com/microsoft/RD-Agent
> 7. VERIFIED. hftbacktest 2.4.4, MIT licence, with a cp312 macosx_11_0_arm64 wheel on PyPI. https://pypi.org/project/hftbacktest/
> 8. VERIFIED. AgentDojo v1 banking suite has 16 user tasks and 9 injection tasks (counted from source). DEFENSES lists tool_filter, transformers_pi_detector, spotlighting_with_delimiting and repeat_user_prompt. https://github.com/ethz-spylab/agentdojo
> 9. StepM and SPA VERIFIED: imported from arch 8.0.0 in a throwaway venv, since deleted. Qlib default costs are AMBIGUOUS: backtest_daily defaults to 0.0005 open, 0.0015 close, min 5; long_short_backtest defaults to open 0, close 0, min 5. https://github.com/microsoft/qlib/blob/main/qlib/contrib/evaluate.py
> 10. VERIFIED. OSAP release v2.0.0 exists. SignalDoc.csv has 56 signals with Cat.Data=Price. https://github.com/OpenSourceAP/CrossSection
> 11. VERIFIED. Binance Vision terms (updated 2026-08-26) set CC BY-NC-SA 4.0, permit academic research, and prohibit hosting or sub-licensing. USD-M futures klines exist alongside spot. https://raw.githubusercontent.com/binance/binance-public-data/master/TERMS_AND_CONDITIONS.md
> 12. VERIFIED. TNIC coverage is 1989 to 2023, and the library pages state no terms, which matches "TNIC terms unstated". fja05680/sp500 is MIT. https://hobergphillips.tuck.dartmouth.edu/tnic_basedata.html
> 13. VERIFIED for 12 of 13 items; Huang is PARTLY verified and the paper's exact framing is not confirmed.
>    - Brini: arXiv 2607.05291.
>    - Qu: arXiv 2609.27051 (Bo Qu et al.).
>    - Huang: closest match is arXiv 2604.19476, which is not framed as pairs trading.
>    - Lee: arXiv 2504.14345, CIKM 2025 workshop. The v1 abstract page says ICLR 2025 workshop.
>    - Wu: arXiv 2509.24254, accepted at the 6th ACM ICAIF.
>    - Ulesov: arXiv 2609.28090, but the proposal mischaracterises it.
>    - Fadlallah: arXiv 2608.14765.
>    - Okpala: arXiv 2502.05439.
>    - RIDGE: arXiv 2607.25199.
>    - TradeTrap: arXiv 2512.02261.
>    - Rizvani: IEEE SaTML 2026 pp. 849-866 (arXiv 2601.13082).
>    - Kang: FITEE vol. 26 no. 10, 2025.
>    - Falces Marín: PLOS ONE, Dec 2022.
>    Example URL: https://arxiv.org/abs/2609.27051
> 14. VERIFIED. arXiv 2407.17866 v3, dated 2025-02-20, is marked withdrawn. The arXiv comment says "while we review the research findings"; Nikolaev's faculty page cites data and analysis inconsistencies. https://arxiv.org/abs/2407.17866
>
> D. Counts
> About 95 distinct claims checked. About 80 verified. 7 errors or partly wrong: Self-Refine "ICML 2022", the Ulesov mischaracterisation, the Idea 4 question type, the Idea 2 Qlib cost ambiguity, Huang loosely framed, the Fadlallah "generic data" wording, and the stale TNIC coverage. Only the first two are plainly wrong. 9 unverified.
>
> The two plain errors are Idea 13 (Self-Refine is NeurIPS 2023, https://proceedings.neurips.cc/paper_files/paper/2023/hash/91edff07232fb1b55a505a9e9f6c0ff3-Abstract.html) and Idea 11 (Ulesov finds recall saturated and over-flagging, not missed flaws, https://arxiv.org/abs/2609.28090).
