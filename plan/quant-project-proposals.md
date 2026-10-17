# Plan: 20 quantitative-finance final-project proposals → `quant_project_ideas.pdf`

(The plan for the first, general deck is `plan/project-proposals.md`. Approved by Kaan
2026-10-14; built 2026-10-15.)

**Changed 2026-10-15.** Kaan wrote two messages in the Plan agent's thread that the main agent
did not see while building: "adı quant_project_ideas.pdf olsun … eskilerine dokunma"
(2026-10-14 20:36 UTC) and, after approving this plan at 21:23 UTC, "onaylıyorum toplam 20
tane fikir olsun önerdiğin şekilde" (21:51 UTC), approving the Plan agent's lineup. Done in
response: the output is renamed to `quant_project_ideas.pdf`; `proposals/build_pdf.py` and
`proposals/ideas.json` are restored byte-for-byte to their pre-quant state; the deck-format
builder lives in `proposals/build_quant_pdf.py`. Asked which lineup to use, Kaan chose this
plan's lineup on 2026-10-15.

## Context

Kaan wants the same deliverable as the earlier deck, re-done for quantitative finance. The
earlier deck is `proje_onerileri.pdf`, built from `proposals/ideas.json` by
`proposals/build_pdf.py`. The new deck needs:
- 20 project ideas, each explained;
- a 10-page PDF with each idea on half a page;
- an independent check that every idea fully meets the DSAI 582 final-project rubric;
- ideas designed and planned for full marks.

The pasted job-description text names four quant roles. Kaan chose (2026-10-14) to group the
ideas **by role, 5 per role**: Quant Researcher, Quant Trader, Quant Developer, and Quant
Analyst / Model Validator. Each idea therefore also works as a portfolio piece for its role.

The rubric is unchanged: agent system 10%, experimental evaluation 10%, IEEE paper 10%.

## Decisions and assumptions

- **Output: a new file, `quant_project_ideas.pdf` (Kaan's name), at the repo root.** The
  existing `proje_onerileri.pdf` is left as is. The folder is not under git, so overwriting it could
  not be undone.
- **Language: English**, the same as the first deck (Kaan's earlier choice).
- **No cover page.** 10 pages × 2 halves; ideas 1–5 are Researcher, 6–10 Trader, 11–15
  Developer, 16–20 Validator. The role is the first tag on each idea.
- Assumed: solo work, about 9 project weeks (P1–P9), Apple M2 16 GB (measured), free data
  only (no WRDS), and LLM access unknown, so every idea carries a model tag.

## Acceptance checklist

Each idea must pass all items. The checker grades against this list.

| ID | Requirement | What "strong" means |
|---|---|---|
| R1 | Planning pipeline | An explicit planning step, not a single prompt |
| R2 | Tools | ≥2 real tools with defined input and output |
| R3 | Feedback loop | Acts, observes an **external** signal (test, validator, simulator, backtest), revises; explicit stop condition |
| R4 | Evaluation | Public benchmark or reproducible task set, named metric, sample size, CI or seeds |
| R5 | Baselines | ≥2 baselines, ≥1 runnable published method, plus ≥1 ablation of the key component |
| R6 | Formulation | Task I/O, closest prior work named, falsifiable RQ |
| R7 | Method | Model, tools and budgets named so the work can be reproduced |
| R8 | Discussion | Cost (LLM calls), error taxonomy, limitations and ethics |
| F | Feasibility | Solo, ~9 weeks, M2 16 GB, free data without credential delays |
| Q1 | No look-ahead | Anything scored on real market outcomes uses a model with a documented cutoff, tests only after it, and runs a memorization probe. Otherwise the data is synthetic, anonymized or outcome-free |
| Q2 | Frictions | Every return figure is after transaction costs (rate stated) |
| Q3 | Statistics | Block-bootstrap CIs or seeds; Deflated Sharpe when many strategies are tried; Diebold–Mariano or MCS for forecasts |
| Q4 | Data terms | Licence stated; no redistribution where forbidden; paper trading only, not investment advice |

## Cross-cutting rules (in the running header, not repeated in each idea)

- **Leakage (Q1)**, tightened after the stress test:
  - **Model.** Any arm whose output affects a score on real 2024+ outcomes uses
    Llama-3.1-8B-Instruct. That includes indirect effects: writing factors, choosing model
    specs, proposing pairs, forming views.
    - Its model card states a pretraining cutoff of Dec 2023.
    - The model was released on 2024-07-23, and its fine-tuning data is undated.
  - **Window.** The primary test window is **2024-08 → 2026-09**; 2024-01→07 is reported
    separately.
  - **Probes.** A month-by-month recall probe over 2023-01→2024-12 locates the effective
    cutoff, in the style of the Lopez-Lira–Tang–Zhu (2025) memorization probe.
  - **Other models.** Qwen3, Qwen2.5-Coder and API models have late or undocumented cutoffs.
    They are used only on synthetic or outcome-free tasks.
  - **Anonymization is not a safe harbour.** Where it is used, a re-identification probe has
    to stay below a stated threshold.
  - **Freeze.** Development uses data up to 2023 only. Prompts, tools and hyperparameters are
    frozen (hashed) before the single test run.
  - **Point-in-time data.** XBRL values are taken as first filed (FSDS by filed date). FRED
    data comes from ALFRED vintages. Index membership is point in time.
  - **Baseline caveat.** Chronos-Bolt (released Nov 2024) may have seen 2024 data; this would
    favour that baseline.
- **Power:** every idea states its minimum detectable effect. Return Sharpe over ~2 years has
  SE ≈ 0.6, so it is always secondary. The primary metric must have power: IC per day,
  decision- or item-level accuracy, paired simulation seeds, or forecast-days.
- **Compute:** about 150 M2 machine-hours per project at most. The estimate is
  t ≈ prompt tokens/160 + output tokens/20 seconds per call for a 4-bit 8B model in llama.cpp.
  This needs measuring in P1.
- **Data (free, terms checked 2026-10-14):**
  - SEC EDGAR (FSDS 2009q1–2026q3, companyfacts, full-text search; 10 requests/s with a User-Agent).
  - Binance public data: CC BY-NC-SA, academic use, no re-hosting, no spot order book.
  - Qlib with chenditc/investment_data (A-shares, Apache-2.0, updated daily).
  - yfinance: personal use, not redistributed.
  - FRED (free key).
  - Ken French library.
  - UCI CC BY 4.0 datasets.
  - Not usable: Stooq (now needs a CAPTCHA key) and LOBSTER samples (withdrawn; terms forbid publishing).
- **Simulators:** none of mbt_gym, ABIDES, JAX-LOB or MarS runs on M2 with Python 3.12. The
  market-making idea uses a self-built Avellaneda–Stoikov simulator.
- **Statistics:** stationary block bootstrap (arch 8.0), Ledoit–Wolf Sharpe-difference test,
  Deflated Sharpe, DM / MCS (arch).

## Half-page template

The same nine rows as the first deck: problem, planning, tools, feedback, evaluation,
baselines, paper, plan, risks.
- Tags: role · course weeks · model (L / Any / API) · setup · risk.
- The evaluation row names the primary metric, n, the minimum detectable effect and the CI
  method.
- The paper row names cost (calls and hours), the error taxonomy and the limitations,
  including data terms.

Draft running-header legend. It must fit two lines; the header-overflow check enforces this.
> ★ top pick · P1–P9 project weeks · L = Llama-3.1-8B-Instruct (cutoff Dec 2023, released
> 2024-07): test 2024-08→2026-09, recall probe, frozen before test · Any = synthetic or
> outcome-free task, Qwen3-8B / Qwen2.5-Coder-7B local or Claude Haiku 5.5 · costs in every
> return figure · research only, no live trading, not investment advice

## The 20 ideas

The list below is final after three web checks and a Plan-agent stress test (2026-10-14).
★ marks the top pick for each role. "L" = Llama-3.1-8B (Q1 applies); "Any" = an
outcome-free or synthetic task.

Changes from the first draft:
- **Removed:** the multi-agent trading desk. It needs ~320 h per arm on the M2, has no free
  2024–26 news source, and its debate is self-critique, which fails R3.
- **Merged:** the FDR-guardrail agent into #2. Qu 2026 is near-identical.
- **Swapped the Researcher star** from alpha mining (a crowded field) to the volatility agent.
- **Added from reserves:** #9 hedging and #10 execution.
- **Changed:** credit moved from UCI Taiwan, which models have memorised and which has no time
  axis, to Freddie Mac out-of-time data.

**Quant Researcher (1–5)**
1. ★ **Volatility-specification agent** [Wk 6–7 · L · light · low]
   - Data: Binance 5-min realised volatility for 10 coins, monthly walk-forward.
   - Loop: the agent proposes HAR / HARQ / GARCH-family specs, fits them with arch and
     statsmodels, and reads residual diagnostics (Ljung–Box, Mincer–Zarnowitz) and last
     month's realised out-of-sample QLIKE. These external signals drive revision.
   - Baselines:
     - HAR-RV (Corsi 2009)
     - HARQ (Bollerslev–Patton–Quaedvlieg 2016)
     - GARCH(1,1)
     - **exhaustive grid with validation-QLIKE selection at equal fit budget** (the
       baseline that could win)
     - random spec search
     - Chronos-Bolt (with caveat)
   - Ablations: no diagnostics; no out-of-sample-loss feedback.
   - Closest work: Li–Fox–Goodman (ICML 2024, LLM model discovery); Brini 2026 (TSFMs vs HAR).
   - Metrics: QLIKE, DM against HAR, MCS membership, over ~7,900 forecast-days per arm.
   - Cost: ≈4–5k calls.
2. **Alpha-mining agent with multiple-testing guardrails** [Wk 10–11 · L · medium · medium]
   - Data: Qlib CSI300/500 (chenditc). P1 checks delisted stocks and point-in-time
     membership.
   - Loop: hypothesis → formula → IC/backtest tool → revise. A guardrail arm admits a factor
     only if it passes StepM/SPA (arch); Deflated Sharpe applies to the final portfolio.
   - Primary metric: daily test RankIC, with a block-bootstrap of the IC difference.
   - Baselines:
     - Alpha158 + LightGBM (Qlib)
     - gplearn GP
     - RD-Agent(Q) (NeurIPS 2025 D&B, MIT), piloted in P1
     - one-shot LLM factors
   - Closest work: AlphaAgent (KDD 2025) and Qu 2026 (referee).
3. **Earnings-direction agent on as-first-filed XBRL** [Wk 4–5 · L · medium · medium]
   - Motivation: Kim–Muhn–Nikolaev was withdrawn from arXiv on 2025-02-20 ("KMN-inspired",
     not a replication).
   - Data: FSDS filtered by filed date; standardised and anonymised statements.
   - Loop: ratio tool, then a validator checks against the filed totals and identities and
     triggers re-standardisation.
   - Cohorts: 10-Ks filed 2024-08→2025-07 (primary) and FY2023 (separate).
   - Metrics: AUC and Brier, industry-clustered bootstrap.
   - Baselines: Ou–Penman 1989 logit (re-estimated), LightGBM, a reconstructed CoT prompt,
     majority.
   - Ablations: no ratio tool; de-anonymised input (as a leakage probe).
4. **Financial event-probability agent on ForecastBench** [Wk 4–5 · L · light · low–med]
   - Data: dataset questions from FRED and Yahoo created after 2024-08; data CC BY-SA.
   - Tools: point-in-time series fetch (ALFRED / yfinance), a bootstrap/GBM probability
     tool, a base-rate tool.
   - Loop: online recalibration from resolved questions (external).
   - Metric: Brier skill against the base rate and against ForecastBench's own prompts
     re-run on L.
   - Size: thousands of questions.
5. **8-K earnings-release agent with point-in-time memory** [Wk 6–7 · L · medium · medium]
   - Data: ~600 S&P 500 events, 2024-08→2026-06. Tables come from `read_html`, so only a
     summary reaches the LLM.
   - Loop: a consistency validator triggers re-extraction.
   - Metrics:
     - Primary: extraction accuracy against the next 10-Q XBRL.
     - Secondary: Spearman correlation of surprise with CAR[0,+2]. Day 0 is the EDGAR
       acceptance timestamp. A date-clustered slope is also reported.
   - Baselines: Lopez-Lira–Tang headline prompt, FinBERT, SUE rule.
   - Ablations: memory, validator.

**Quant Trader (6–10)**
6. ★ **Market-making: LLM slow-loop planner over Avellaneda–Stoikov** [Wk 10–11 · Any → API · light · medium]
   - Simulator: self-built Poisson-fill AS simulator, calibrated on Binance trades. It has
     5 regimes plus 2 out-of-distribution regimes held out from all tuning and PPO training.
   - Tools: vol estimator, fill/adverse-selection estimator, what-if Monte Carlo.
   - Primary metric: **regret against an oracle GLFT that knows the regime**, paired by seed.
   - Baselines:
     - fixed AS (2008)
     - GLFT (2013)
     - GLFT + online calibration + BOCPD
     - PPO (stable-baselines3)
   - Size: 7 × 50 seeds, ≈9k Haiku calls.
   - Optional external check: hftbacktest on self-collected Binance futures L2, if the
     terms allow it.
7. **Pairs-trading agent with economically grounded selection** [Wk 6–7 · L · light · low]
   - Data: 10-K Item 1 and SIC.
   - Tools: Engle–Granger/Johansen tests, OU half-life, formation backtest.
   - Metrics:
     - Primary: pair-level out-of-sample cointegration persistence, half-life and 6-month
       convergence, over hundreds of pairs.
     - Secondary: Sharpe after 10 bps.
   - Baselines: Gatev 2006 distance, SIC cointegration screen, **Hoberg–Phillips TNIC-2023
     peers**.
   - Closest work: Huang Y. 2026.
8. **LLM-view Black–Litterman** [Wk 4–5 · L · light · low]
   - Universe: 11 SPDR sector ETFs, weekly.
   - Inputs and tools: ALFRED macro vintages and price features; PyPortfolioOpt BL, cvxpy
     limits and a risk validator, whose violations trigger revision.
   - Metrics:
     - Primary: out-of-sample R² of views (Campbell–Thompson) with Clark–West, ~1,200
       predictions.
     - Secondary: Sharpe (Ledoit–Wolf test).
   - Baselines: 1/N, equilibrium-only, minimum variance (Ledoit–Wolf), momentum-view BL.
   - Closest work: Lee Y. 2025.
9. **Option-hedging agent under transaction costs** [Wk 10–11 · Any → API · light · medium]
   - Markets: synthetic Heston and Merton-jump.
   - Loop: the agent sets hedge bands and instruments per block of paths. QuantLib Greeks
     and a Monte Carlo CVaR what-if feed back.
   - Primary metric: CVaR95 of hedging P&L, paired paths.
   - Baselines: BS delta, Whalley–Wilmott bands, Leland, Deep Hedging (Buehler 2019,
     re-implemented), **Optuna TPE over the band parameters at equal evaluation budget**.
10. **Execution-scheduling agent** [Wk 10–11 · L · medium · medium]
    - Data: Binance aggTrades replay with a square-root impact overlay; 1,000 parent orders
      (2024-08→2026-09).
    - Tools: volume-curve forecaster, Almgren–Chriss optimiser, impact estimator.
    - Loop: re-plans at quarter points from realised slippage.
    - Metric: implementation shortfall (bps), paired by order.
    - Baselines: TWAP, VWAP, Almgren–Chriss 2000, POV.

**Quant Developer (11–15)**
11. ★ **Spec-to-backtest coding agent with a look-ahead detector** [Wk 12–13 · Any (coder) · medium · low–med]
    - Detector: a truncation-invariance and future-perturbation test.
    - Tasks: ≥300, from parameterised templates (OSAP price-category signals plus strategy
      families). References are generated by code and run on synthetic panels.
    - Testing: the agent sees only visible tests and the detector; hidden tests score it.
    - Metrics: hidden pass@1 and silent-leakage rate.
    - Baselines: single-shot, Self-Debugging (ICLR 2024), LDB (ACL 2024), an LLM audit in
      the Ulesov 2026 style.
12. **Market-data cleaning agent** [Wk 10–11 · Any · light · low]
    - Data: Binance spot vs USD-M futures 1m bars, with 8 injected corruption types. 2–3 of
      the types are held out from both the rule pipeline and the prompt.
    - Loop: a cross-venue comparator gives the external signal.
    - Metrics: point-level P/R/F1, split into seen vs held-out types, plus downstream RV error.
    - Baselines: Brownlees–Gallo 2006, Hampel filter, a rule pipeline, single-pass LLM.
13. **Performance agent for quant kernels** [Wk 12–13 · Any · light · low]
    - Tasks: ~40 kernels plus an ECCO subset.
    - Loop: profiler, then a rewrite, then Hypothesis differential tests, then interleaved
      min-of-k timing.
    - Metric: geometric-mean speedup among correct solutions, bootstrap CI.
    - Baselines: single-shot, Self-Refine, EffiLearner.
14. **Multi-agent test generation for a matching engine** [Wk 8–9 · Any · medium · medium]
    - Target: a self-written price-time-priority engine with ~40 planted bugs plus filtered
      mutants.
    - Agents: planner, writer, critic. Surviving mutants are fed back.
    - Baselines: Hypothesis stateful testing, single-shot LLM tests, CoverUp via LiteLLM on
      the local model.
    - Cited: Meta ACH (FSE 2025).
15. **Trade instruction → order, clarify-or-act** [Wk 12–13 HITL · Any · light · low]
    - Setup: a deterministic oracle PM answers from hidden slot values.
    - Tools: a security master (SEC `company_tickers.json`) and a pre-trade compliance
      checker.
    - Data: ~500 instructions.
    - Metric: expected cost under a cost matrix.
    - Baselines: never ask, always ask, ClarifyGPT-style threshold, the Kang 2025 prompt.

**Quant Analyst / Model Validator (16–20)**
16. **Derivatives-pricing agent calling QuantLib with no-arbitrage validators** [Wk 4–5 · Any · light · low]
    - Primary data: ~400 self-built term sheets across 8 product types. References come from
      QuantLib plus an independent Monte Carlo.
    - Secondary data: a FinanceMath subset, with a contamination caveat.
    - Baselines: CoT, PoT (TMLR 2023), a RIDGE-style self-written pricer with checks.
    - Ablations: no validators; no QuantLib.
17. ★ **Model-validation agent (SR 11-7)** [Wk 8–9 · Any · medium · medium]
    - Artifacts: 15 clean base models (pricer, VaR, PD, factor risk) with programmatically
      injected defects from an 8-type taxonomy. That gives ≥200 artifacts, ≥60 of them clean.
    - Data: simulated GARCH data with a known true VaR.
    - Agents: planner, tester, reporter.
    - Metrics: recall, false-alarm rate, localisation.
    - Baselines: a scripted Kupiec/Christoffersen and benchmarking battery, a static LLM
      review, a ReAct agent with the same tools.
    - Closest work: Okpala 2025 and Ulesov 2026.
18. **Credit-PD agent with validation tools** [Wk 12–13 · L · medium · medium]
    - Data: the Freddie Mac loan-level sample (free registration, no redistribution).
      Vintages 2015–21 train; the 2023 vintage is the out-of-time test.
    - Tools: optbinning WoE, LightGBM, and a validation suite (AUC/KS, calibration, PSI
      across vintages, monotonicity, segment stability) that drives revisions.
    - Metric: checklist pass rate plus AUC non-inferiority (DeLong).
    - Baselines: WoE logistic scorecard, LightGBM default, AIDE.
19. **Implied-volatility surface calibration agent** [Wk 6–7 · Any · light · medium]
    - Primary data: 500 synthetic Heston/SABR surfaces, including hard cases: sparse, noisy
      or arbitrageable quotes, and near-Feller parameters.
    - Secondary data: yfinance SPY/QQQ snapshots collected in P1–P6, not redistributed.
    - Tools: calibrators, a butterfly/calendar arbitrage checker, a Feller check.
    - Metrics: failure rate, IV RMSE, parameter error.
    - Baselines: fixed-init LM, multi-start at equal compute, differential evolution, SSVI.
20. **Prompt-injection defences for a trading/banking agent** [Wk 12–13 · API · light · low–med]
    - Data: AgentDojo banking (16 × 9 = 144 pairs) plus a self-built trading suite of
      adversarial news, following TradeTrap and Rizvani (SaTML 2026).
    - Defences compared: CaMeL (code public) and the AgentDojo built-ins.
    - Metrics: utility, utility under attack, ASR, unauthorised notional.

Reserves:
- Macro nowcasting on ALFRED vintages, with Cleveland Fed and McCracken–Ng baselines.
- XBRL error detection, against restatements, 10-K/A filings and the DQC rules.
- Peer-firm agent with the Lee–Ma–Wang R² (Cao 2025 is close).
- Multi-agent desk on the StockBench window only.

Still unverified, so the fact checker must settle these:
- the hftbacktest version, arm64 wheel and licence;
- whether Freddie Mac registration is instant, and its terms;
- the venues of Li–Fox–Goodman and LDB;
- whether ForecastBench dataset questions include FRED and Yahoo sources;
- whether EffiLearner, CaMeL and CoverUp code is public;
- whether AIDE and RD-Agent accept a local OpenAI-compatible endpoint;
- the price of Claude Haiku 5.5 (costs stay as call counts).

## Files

- `proposals/build_quant_pdf.py`: a copy of `proposals/build_pdf.py` in which the heading and
  legend come from the JSON, not the code. The deck file is `{"heading", "legend", "ideas":
  [...]}`, and the builder fails loudly when either key is missing or empty. Defaults:
  `proposals/ideas_quant.json` → `quant_project_ideas.pdf`.
- `proposals/build_pdf.py`, `proposals/ideas.json`: not changed (Kaan: "eskilerine dokunma").
- `proposals/ideas_quant.json`: the new deck content (single source).
- `quant_project_ideas.pdf`: the deliverable.
- `proposals/requirements_check_quant.md`: the checker reports, verbatim.
- `plan/quant-project-proposals.md`: a copy of this plan.

No new dependencies.

There was a conflict over how to change the builder. The Plan agent proposed copying
`build_pdf.py` to `build_quant_pdf.py` and leaving the old files untouched; I first built a
single script instead. Kaan's "eskilerine dokunma" settles it: the copy. Its cost is two
copies of ~250 lines of builder logic, so a fix to one must be made in the other too.

The Plan agent also proposed a different way to fill the 20. Its final lineup drops #10
execution and #16 derivatives pricing (merged into #19), adds macro nowcasting (Researcher) and
XBRL error detection (Validator), and moves ForecastBench (#4) to the Trader role. Kaan
approved that lineup on 2026-10-14 21:51 UTC, then chose this plan's lineup on 2026-10-15
when asked to pick between the two. I kept #9 and #10 because they give the Trader role five distinct desk functions: market making,
stat-arb, allocation, hedging and execution. I kept #16 and #19 separate because they test
different skills: turning term sheets into prices, and calibrating models to quotes. The two
proposals are listed as reserves.

## Order of work

1. Copy `build_pdf.py` to `build_quant_pdf.py` and move the heading and legend into the JSON.
   Leave `build_pdf.py` and `ideas.json` unchanged.
2. Write `proposals/ideas_quant.json` (all 20).
3. Build. Fix overflow by cutting whole lines, never by shrinking the font.
4. Run the independent checks, then revise, rebuild and re-check until every idea passes.
5. Save the reports, copy the plan, and give Kaan a Turkish summary with one top pick per role.

## Verification

Build checks, each seen failing on known-bad input:
- `python3 proposals/build_quant_pdf.py` exits 0.
  - Known-bad scratch copies, each of which must exit 1 and name the problem: idea 1 three
    times as long; an empty field; the `legend` key missing.
- Old files: `md5` of `proposals/build_pdf.py` and `proposals/ideas.json` equals their
  pre-quant snapshot, and the old deck rebuilt into the scratchpad has the same `pdftotext`
  output as `proje_onerileri.pdf`. The existing PDF is not overwritten.
- `pdfinfo` reports `Pages: 10`. The builder checks that page k holds ideas 2k−1 and 2k.
- `mypy --strict proposals/build_pdf.py proposals/build_quant_pdf.py` is clean.
- Visual: render every page (`pdftoppm -r 80`) and inspect it.

Independent requirements check: fresh-context agents with no write tools.
- A **rubric checker** gets only the PDF text (cropped per half page), the verbatim rubric and
  the checklist above. It returns PASS/FAIL with a quote for each idea × R1–R8, F and Q1–Q4.
  - Its input includes one unmarked decoy idea, written to fail R3, R5 and Q1. The decoy is
    a Qwen3 agent that predicts 2025 returns and revises only by self-critique, with
    buy-and-hold as its only baseline. Its verdicts count only if it fails the decoy on those
    items.
- A **fact checker** re-verifies on the web every dataset, paper, venue, licence, size and
  tool claim. One planted wrong citation must be caught.
- Any FAIL: revise or swap in a reserve, rebuild, and re-check the changed ideas. If more than
  3 ideas fail, stop and report to Kaan.

## Risks

- **Riskiest: fitting the content into half a page.** Finance ideas carry more constraints
  (costs, leakage, statistics). Mitigation: the cross-cutting rules live in the running
  header; the overflow check fails loudly.
- **Return-based ideas may be underpowered.** About 26 months of clean out-of-sample data gives
  Sharpe SE ≈ 0.6. Mitigation: each idea has a higher-power primary metric and states its MDE;
  Sharpe is secondary.
- **Some ideas may produce null results.** An 8B model may not beat HAR, GP or GLFT.
  Mitigation: each RQ is framed so that a well-powered null result is still a finding, and the
  strongest classical baseline is always included. The summary for Kaan says which ideas carry
  this risk.
- **Leakage rule too strict or too loose.** Llama-3.1 is weaker than Qwen3, so the L-tagged
  ideas give up model quality for validity. This trade-off is stated in the deck header and is
  Kaan's call to override for a specific idea.
- **Fast-moving facts** (new 2026 arXiv papers, licences, data terms). Mitigation: the fact
  checker re-reads them at write time; anything unverifiable is marked or dropped.
- **Two builders drift.** A fix to `build_quant_pdf.py` is not in `build_pdf.py`. Mitigation:
  none built in; `diff` the two before changing either.
