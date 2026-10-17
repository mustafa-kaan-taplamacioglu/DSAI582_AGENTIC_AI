# Plan: Medivade feasibility report — a healthcare-financing multi-agent project (Turkish PDF, 3–4 pages)

(Approved by Kaan 2026-10-16; built 2026-10-16. Copy of the plan-mode file.)

## Context

Kaan asked on 2026-10-16 whether the DSAI 582 final project could be a Cherry-like system:
- a patient-financing / installment platform for dental, medical, psychology/psychiatry,
  dietitian and similar services;
- built as a multi-agent system with orchestrator(s) and an "agent team" in which every agent
  can message every other.

He believes no such service exists in Turkey. He wants a short research report:
- Turkish;
- a PDF of at most 3–4 pages;
- clear about which part of the project rubric is met, and how.

The rubric is unchanged:
- agent system development 10%: planning pipeline, tool integration, execution and feedback
  loop;
- experimental evaluation 10%: quantitative or task-based, against baselines;
- IEEE paper 10%: problem formulation, methodology, results and discussion.

The research is done: 3 Explore agents read the sources on 2026-10-16, and 1 Plan agent stress-tested the design. Their key findings feed the report below.

## The answer the report gives

**Yes, as a research prototype. Not as a real Cherry.**

- The prototype makes no loans, uses no real patient data, has no bureau access and runs on
  synthetic applications.
- The credit decision comes from a trained PD model plus a rules engine, never from the LLM.
- The LLM agents do what a script cannot:
  - read messy Turkish documents;
  - talk to the patient (ask for missing items, counter-offers);
  - route work and repair rule violations;
  - write the offer or decline letter.

**"Türkiye'de yok" is only partly true.** A desk search in October 2026 found no full Cherry
equivalent: in-clinic, a decision in seconds, the platform carrying the risk. Near matches:
- Credoss: the clinic sends a financing request to licensed lenders;
- dtPAY / Diştedavim: card installments, no lending;
- bank "sağlık finansmanı" (Türkiye Finans): not integrated with clinics.

**Real lending in Turkey needs a licence.** It must come from a bank (5411) or a finansman
şirketi (6361 Art. 39). Unlicensed lending is a crime (Art. 46). Payment and e-money
institutions may not lend (6493).

**On Kaan's "everyone talks to everyone" team:** I recommend restricted channels, and I keep
his full mesh as an experimental arm, so his idea is tested rather than dismissed. The reasons:
- KVKK minimisation: the underwriting agent must not see the treatment or provider type.
- Separation of duties: the plan (sales) side must not lobby underwriting.
- The evidence:
  - Kim et al.: errors spread without central verification.
  - MAST: inter-agent misalignment is a major failure category.
  - Tran & Kiela 2026: one agent matches a team at equal reasoning tokens.

## Report content (A4, ~10 pt, max 4 pages)

Title: "Sağlık Hizmetlerinde Hasta Finansmanı için Çoklu-Ajan Prototip: Fizibilite Raporu (DSAI 582)".
"Cherry" stays out of the project name and is used only as the reference.

0. **Özet** (≈0.15 p). Three sentences and the verdict above.
1. **Cherry nedir?** (≈0.4 p).
   - The flow: link → başvuru → soft check → ~35 s karar → klinik 3 iş gününde, komisyon
     düşülerek ödenir.
   - Ranges: 0–35.99% APR, 1–60 months, $35–65k.
   - Lead Bank makes the loans. Cherry says it carries the risk.
   - Cherry has an AI front desk; it is out of scope.
   - All figures are labelled "şirket beyanı, erişim 10/2026".
2. **Türkiye'de benzeri var mı?** (≈0.6 p).
   - **Tablo 1**:
     - Columns: Hizmet | Kim kredi verir | Klinik akışına entegre mi | Karar | Risk kimde | Kaynak no.
     - Rows: Cherry, Credoss, dtPAY, Türkiye Finans, bank alışveriş kredisi.
   - Legal bullets, dated "Ekim 2026 itibarıyla":
     - who may lend;
     - BDDK maturity bands (decision 11152): ≤125k → 36 months; 125–250k → 24; >250k → 12;
     - card installments for health services: 12 months;
     - 6502 rights: 14-day withdrawal, linked credit (Art. 30), acceleration rule;
     - KVKK Art. 6: "açık rıza en uygulanabilir hukuki sebep görünmektedir"; the provider type
       "sağlık verisi sayılabilir";
     - the health-advertising ban (RG 12.11.2025).
3. **Yapılabilir mi? Kapsam, veri, hesap gücü** (≈0.6 p).
   - What is in scope and what is not.
   - **Data:**
     - LendingClub 2007–18 (CC0 is the uploader's declaration) trains the PD model and supplies
       risk profiles. Only unit-free applicant features are used, never term, amount or
       instalment. Income and amounts are quantile-mapped to Turkish ranges.
     - The TDB 2026 rehber tarife gives reference prices.
     - Psychology and dietitian prices are a synthetic range.
   - **Compute:** n=150 test + 50 dev, ≈150–230 M2 machine-hours. This is unmeasured; P1 measures
     throughput and has a gate.
   - **Main risks:** throughput, Turkish parsing at 8B, simulator realism, ceiling effect.
4. **Önerilen sistem** (≈0.7 p).
   - **Şekil 1** (inline SVG) shows:
     - the orchestrator;
     - 5 specialists: Kabul/Belge+Tarife, Risk, Plan, Uyum, Açıklama;
     - a **partitioned blackboard with per-agent access rules** (Risk reads only financial
       fields);
     - 2 direct channels: Uyum→Plan and Risk→Kabul;
     - the tools: PD+SHAP, ödeme gücü, simüle büro skoru, BDDK/6502 kural motoru (tarihli
       config), plan optimizatörü + YMO (Yönetmelik 29363 Ek-1, KKDF/BSMV included), TDB tarife;
     - three loops: compliance repair, counter-offer from a deterministic patient simulator with
       a hidden budget and templated Turkish replies, and missing-document request;
     - **human escalation**, which covers KVKK 11(1)(g) objection to a decision made only by
       automated means, and the HITL topic of weeks 12–13.
5. **Rubrik karşılama** (≈0.9 p).
   - **Tablo 2** has one row per rubric bullet (planning, tools, feedback loop, quantitative
     evaluation, baselines, problem formulation, methodology, results & discussion), each
     giving the component and the evidence or metric.
   - **Primary metric: oracle-match task success**, binary per application. The oracle is the
     deterministic pipeline run on ground-truth fields. An application succeeds when all three
     hold:
     - the right action: offer (total cost ≤ oracle + 2%), decline, request the document, or
       escalate;
     - 0 hard violations;
     - every injected issue flagged.
   - **Secondary metrics:**
     - restructured-approval rate among borderline applicants;
     - issue-detection P/R, split into structured and unstructured;
     - SHAP faithfulness of the stated reasons;
     - counterfactual invariance (swap dental↔psychiatry and name/gender; the decision must not
       change);
     - calls, tokens and latency.
   - **Arms:**
     - B0: rules + honest regex parser, no LLM.
     - B1: a single agent under the same per-application cap (Tran & Kiela).
     - B2: sequential.
     - B3: hierarchical, MASCA-style.
     - A 2×2 of blackboard {no, yes} × peer channels {no, yes}.
     - Full mesh (Kaan's idea).
   - **Statistics:** McNemar with Wilson CIs; pre-registered H1: P > B3. The MDE is ≈10–12.5
     points at n=150.
   - Ablations and the mesh run on a 60-application subset, and repeats on 40.
6. **Takvim P1–P9 ve riskler** (≈0.3 p), riskiest work first:
   - P1: throughput test, PD model, rules as config.
   - P2: generator, oracle and checker, then freeze them.
   - P3: the proposed system end-to-end.
   - P4: the other arms and dev tuning, then freeze prompts.
   - P5–P7: runs.
   - P8: analysis, MAST coding of about 40 failed traces, demo trace.
   - P9: paper. Week 14 is the live demo.
7. **Sonuç** (≈0.1 p).
8. **Kaynaklar** (≈0.35 p, 8 pt, IEEE style).
   - Cherry pages, Credoss, dtPAY, Türkiye Finans.
   - The laws: 5411, 6361, 6493, 6502, 6698; Yönetmelik 29363; BDDK 11152.
   - TDB 2026.
   - The papers: MASCA, MAST, MultiAgentBench, Tran & Kiela, Kim et al., blackboard
     (2510.01285), SHAP faithfulness.
   - LendingClub, LangGraph.

**Wording rules** (from the stress test):
- No claim that the prototype or the US bank-partner model "can operate legally" in Turkey.
- No claim that a Turkish "soft pull" exists.
- Reg V is a US analogue that we adopt as a design principle, not a Turkish obligation.
- The EU AI Act (credit scoring is high-risk) is context only.
- Unverified items are said to be unverified, or dropped:
  - the KKDF/BSMV rates;
  - whether the TDB tariff is binding;
  - the psychology fees;
  - the LendingClub medical count (27,488, our own count).
- The fact checker tries to confirm the medical count via the Hugging Face dataset-viewer
  filter API. If it cannot, the report says "~27 bin, kendi sayımımız".

## Decisions and assumptions
- **Language: Turkish**, because Kaan asked for it explicitly. This differs from the global
  rule "docs always in English"; the explicit request wins for this one artifact. Code and
  comments stay in English.
- **Model:** local Qwen3-8B 4-bit, thinking off, with an API model optional. Data is
  synthetic, so there is no leakage issue. The LLM access budget is unknown, so the report
  gives the local sizing plus the API alternative.
- **Framework:** LangGraph 1.2.15 (MIT). The topologies become the same nodes with different
  edges.
- **Not in the project:** the portfolio/repayment-simulator orchestrator is left to future work,
  because its loop is circular.

## Files

All new; no existing file changes.
- `proposals/medivade_report.html`: the report, the single source. Turkish text, inline CSS and
  an inline SVG figure.
- `proposals/build_medivade_report.py`: about 60 lines, fully typed.
  - Imports `CHROME`, `run` and `BuildError` from `proposals/build_pdf.py` (import only; that
    file is not modified). Sets `sys.dont_write_bytecode` so no `__pycache__` is left behind.
  - Prints the HTML with headless Chrome.
  - Fails with exit 1, leaving any existing PDF untouched, when:
    - the page count is not 3 or 4 (`pdfinfo`);
    - a font is not embedded (`pdffonts`);
    - the extracted text lacks the Turkish check strings, i.e. mojibake (`pdftotext` must
      contain "Türkiye", "ş", "ğ", "ı", "İ").
  - Default output: `medivade_fizibilite_raporu.pdf`.
- `medivade_fizibilite_raporu.pdf` (repo root): the deliverable.
- `proposals/medivade_report_check.md`: the method, the status table, the unverified list, and
  the checker reports verbatim.
- `plan/medivade-feasibility-report.md`: a copy of this plan.

No new dependencies.

## Order of work
1. Write `build_medivade_report.py`. Show it failing on known-bad inputs (see Verification).
2. Write `medivade_report.html` section by section. Build, look, trim until it is ≤4 pages.
   Never trim by shrinking the body font below 9.5 pt.
3. Run the independent checks in parallel, fix every FAIL, rebuild, and re-check the changed
   parts.
4. Save the reports and copy the plan. Give Kaan a Turkish summary: verified, unverified, next
   steps.

## Verification
- **Build.** `python3 proposals/build_medivade_report.py` exits 0, and `pdfinfo` says 3 or 4
  pages.
- **Known-bad inputs.** Scratch copies, none of which may leave a PDF behind:
  - the body duplicated (more than 4 pages) must exit 1;
  - the summary only (fewer than 3 pages) must exit 1;
  - `charset` set to iso-8859-1 (mojibake) must exit 1.
- **Types.** `mypy --strict proposals/build_medivade_report.py` is clean.
- **Visual.** Render every page with `pdftoppm -r 80` and look at each one:
  - tables are not clipped;
  - the figure is legible;
  - no heading is orphaned at the bottom of a page.
- **Fact checker** (fresh context, read-only plus web):
  - re-verifies every factual claim in the PDF text: Cherry, the Turkish players, law and
    article numbers, BDDK figures, KVKK, data licences, papers and venues, framework versions;
  - its input contains one **planted** wrong fact (the BDDK 36-month band written as ≤150k TL),
    which it must catch;
  - it is told to report only to me.
- **Rubric checker** (fresh context, read-only):
  - It gets the PDF text plus an unmarked one-page **decoy** report, in random order. The decoy
    has self-critique as its only feedback, "single prompt" as its only baseline, and no metric
    or n.
  - It grades each report PASS/FAIL with quotes on:
    - R1–R8 and F from `plan/project-proposals.md`;
    - U1–U4: Cherry explained; Turkey answered with evidence; feasibility verdict; how each
      rubric part is met;
    - L: no legal or market overclaim;
    - T: the body is in Turkish.
  - Its verdicts count only if it fails the decoy on R3, R4 and R5.
- If any item still fails after 2 fix rounds, stop and report to Kaan.

## Risks
- **Riskiest: fitting the content into 4 pages and still being concrete.** The builder fails
  loudly above 4 pages. Fixes: cut whole lines; put the reference list in 8 pt; use reference
  numbers in Tablo 1.
- **Legal and market claims go stale or overclaim.** Fixes: date every rule ("Ekim 2026
  itibarıyla"), follow the wording rules, run the fact checker.
- **The design differs from Kaan's full-mesh idea.** It is kept as an arm, and the reason is
  stated in the report. Kaan can overrule at approval.
- **Unverified numbers.** The compute hours and the MDE rest on assumptions. The report labels
  them "tahmin" and names the P1 measurement.
- **Kaan sometimes types into a subagent's view.** The checkers are told to report only to me.
  My summary lists what they found.
