# Fact-check of the financing rules (W1 step 6, DAT-3)

Checked 2026-10-18. Every source below was accessed on that date.

This file records the evidence behind every legal parameter that `financing.toml` will carry.
Kaan reads it before the rules file is written, and it is frozen with the data at `freeze-v1`.
The project is a research prototype on synthetic data. Nothing here is legal advice, and the
paper makes no claim that the design is legal to operate.

## How each source was read

The **Read by** column in the summary uses these labels:

| Label | Meaning |
|---|---|
| **Claude, primary** | I opened the primary document myself and read the quoted text. |
| **Agent, primary** | A read-only research agent opened the primary document and quoted it; I did not re-open it. Statute PDFs on mevzuat.gov.tr were read as page images. |
| **Secondary** | News, law-firm or accounting pages. Leads only; never enough for a legal parameter. |
| **Not found** | No source found. |

How some sources were reached:
- **BDDK pages.** bddk.org.tr does not send its intermediate certificate. I added GlobalSign's
  intermediate, downloaded from the leaf certificate's own AIA address and verified against
  the system roots (`openssl verify`: OK), so TLS verification stayed on.
- **Regulation 29363, Annex 1.** The annex is a scanned PDF. I read its page images.

## Summary: parameters the rules file needs

| # | Parameter | Value | Source | Read by | Status |
|---|---|---|---|---|---|
| 1 | Consumer-loan term by amount | ≤ 125,000 TL: 36 months; > 125,000 to ≤ 250,000 TL: 24; > 250,000 TL: 12 | BDDK Board Decision 11152, 13.02.2025 | Claude, primary | Verified |
| 2 | Does 11152 bind finance companies? | Yes. It sets the limit under the Credit Regulation Art. 12(3) **and** the Financial Institutions Regulation Art. 11/A(2) | BDDK 11152 | Claude, primary | Verified |
| 3 | Later change to those bands | None found in BDDK's decision list (Liste/56) up to 01.10.2026 | BDDK decision list | Claude, primary (list titles) | Verified for listed decisions |
| 4 | Card instalments for health services and health products | 9 months | BDDK Board Decision 8198, 11.01.2019, item 2 | Claude, primary | Verified (see note A) |
| 5 | Card instalments, general cap | 12 months | BDDK 8198, item 1 | Claude, primary | Verified |
| 6 | Medicines on card instalments | Not named. "Purchases of health products" (9 months; translated) is the closest category | BDDK 8198 | Claude, primary | Interpretation, needs Kaan (note B) |
| 7 | Annual cost rate formula | IRR-type equation; a year is 360 days or 12 equal months; at least 4 decimals | Regulation 29363, Annex 1 | Claude, primary | Verified |
| 8 | KKDF and BSMV inside the annual cost rate | Yes: "the KKDF and BSMV amounts are part of the instalment and so are included in the effective interest rate" (translated) | Annex 1, assumption 4 | Claude, primary | Verified |
| 9 | Tax rounding | Interest rounded first; each tax computed on the rounded interest and rounded on its own; BSMV on interest only | Annex 1 payment plan | Claude, primary | Verified; reproduced to the kurus in `tests/finance/test_annuity.py` |
| 10 | Current KKDF and BSMV rates (consumer loans) | KKDF 15%, BSMV 10% (Presidential Decision 5729, Official Gazette 11.06.2022) | Search results | Secondary | **Open** (note C) |
| 11 | In-house instalment: written contract and content | Required; content listed in the Regulation's Art. 6(1) | 6502 Art. 17(3); Regulation on Instalment Sales Contracts, Arts. 5–6 | Agent, primary | Verified by agent |
| 12 | In-house withdrawal | 7 days; lost once the service starts with the consumer's approval | 6502 Art. 18(1), 18(3); Regulation Art. 7(6) | Agent, primary | Verified by agent |
| 13 | In-house acceleration | Seller has performed everything, **and** ≥ 2 consecutive missed instalments of ≥ 1/10 of the **contract price** or one of ≥ 1/4, **and** 30 days' written notice | 6502 Art. 19 (as amended by Law 7392); Regulation Art. 9(2) | Agent, primary | Verified by agent |
| 14 | Promissory notes | Only notes made out to a named holder, one per instalment, each ≤ the instalment | 6502 Art. 4(5); Regulation Art. 11 | Agent, primary | Verified by agent |
| 15 | In-house instalment: maximum term | **No fixed cap since 15.10.2026.** The Ministry of Trade may set periods; no decision found | Official Gazette 15.10.2026 No. 33401 | Claude, primary (amendment) + secondary (what was repealed) | **Open, needs Kaan** (note D) |
| 16 | Linked credit | Economic unity presumed in the three cases of Art. 30(2); joint liability; lender liability capped at the credit used, for one year | 6502 Art. 30 | Agent, primary | Verified by agent |
| 17 | Who may lend | Banks and finance companies only; unlicensed financing: 2–5 years' prison; payment and e-money institutions may not lend | 6361 Art. 46(1); 6493 Arts. 14(4), 20(4) | Agent, primary | Verified by agent |
| 18 | Health-service advertising | No price, discount, campaign or promotion information in promotion or information activities | Regulation, Official Gazette 12.11.2025 No. 33075, Art. 5(1)(m) | Agent, primary (extraction had encoding errors) | Verified by agent; re-read before quoting |
| 19 | Pharmacy steering | Pharmacists may not cooperate with third parties to steer prescriptions; the intermediary is fined too | 6197 Art. 24(2) | Agent, primary | Verified by agent |
| 20 | Medicine advertising | No praise or exaggeration of medicines (narrow exceptions) | 1262 Art. 13 | Agent, primary | Verified by agent |

## Notes

**A. The card cap was a contradiction between sources.**
- The intent said sources gave 9 or 12 months for health services.
- A secondary source cited a "Decision 8261 (25.02.2019)" raising the cap to 12. That decision
  does not appear in BDDK's own decision list.
- BDDK 10631 (31.07.2023) names 8198 as the decision that set the card instalment periods.
- Six later card or term decisions mention no health category: 9322, 9646, 9993, 10479, 10631
  and 10654.
- Value used: **9 months**, from the primary source.
- Remaining gap: a decision whose title gives no hint of card instalments would not have been
  opened.

**B. Medicines on card instalments.** 8198 names "spending on health and social services" and
"purchases of health products" (both 9 months; translated). No row names pharmacies or medicines.
- Proposal: treat medicine refills as health products, so card terms are at most 9 months.
- The rules file records this as a `design` citation that states the interpretation.

**C. KKDF and BSMV rates.** Only secondary sources were found: KKDF 15% and BSMV 10% for
consumer loans (Presidential Decision 5729, Official Gazette 11.06.2022).
- The planner needs these rates to turn a contract rate into an instalment for the linked loan.
- Before `freeze-v1`, open the text of Decision 5729 and the current KKDF decision.
- Two other questions affect only the in-house instalment and remain open: whether KKDF or BSMV
  applies to a clinic's own instalment sale at all, and how VAT applies to the instalment
  difference (the maturity charge).

**D. In-house instalment term after 15.10.2026.**
- **The amendment (Official Gazette 33401, read through a page fetch):** it rewrote Art.
  12/B(1)–(2) of the Regulation on the Principles and Rules for Retail Trade and repealed paras
  3–5. The Ministry of Trade is now authorised "to set the instalment periods of instalment sales
  of goods and services other than housing" (translated), and its decisions are announced on its
  website.
- **What changed, per secondary news only:** the repealed paragraphs held a general 12-month
  cap for non-housing goods and services.
- **No decision yet:** no Ministry decision setting new periods was found on 2026-10-18.
- **Unclear scope:** whether this retail regulation covers a clinic selling health services on
  instalment is a legal reading.
- **Decision for Kaan:** see "Open points" below.

**E. Wording fixes for the spec and the paper.**
- 6502 Art. 4(5) says "negotiable instruments" (translated), which is broader than the spec's
  "bills of exchange".
- Acceleration counts against the contract price, not the remaining debt (Law 7392).
- 6701 Art. 5 names health services but not credit; credit falls only under "and the like" (translated), so the
  paper says Turkish law *supports* health-blind credit rather than *requires* it.
- KVKK Art. 6(3)(e) covers health-data processing only by persons under a duty of secrecy, so a
  non-clinical planner relies on explicit consent. This matches the design's consent gate.
- The KVKK banking guide §4.3 is addressed to banks and rests on legitimate interest.

## Regulation 29363, Annex 1: the worked example (Claude, primary)

These are the inputs and results printed in the annex.

| Item | Value |
|---|---|
| Loan | 10,000 TL |
| Term | 12 months |
| Monthly contract rate | 1% |
| KKDF | 15% |
| BSMV | 5% |
| Gross monthly rate | 1.20% |
| File fee | 50 TL, paid up front |
| Instalments | 899.75 TL; the last is 899.81 TL |
| Total paid | 10,797.06 TL |
| Of which interest | 664.22 TL |
| Of which KKDF | 99.63 TL |
| Of which BSMV | 33.21 TL |
| Official result | "Effective interest rate (X) = 16.48698695% a year" (translated) |

Our code reproduces all 12 rows of the payment plan to the kurus.

It gives 16.4872077% for the rate, against the official 16.48698695%. The reason is in the
annex itself:
- Annex 1, Note 1 rounds each discounted payment to the kurus before summing.
- At the official X, the unrounded present value is 10,000.00997 TL rather than 10,000.
- Our code solves the unrounded equation.

Both values are 16.487% to three decimals.

The Isbank example used in AGT-5 (10,000 TL, 12 × 888.49 TL, 50 TL fee, no taxes) gives
13.7509%, which matches its 13.75%.

## Sources

| Source | URL |
|---|---|
| BDDK 11152 | https://www.bddk.org.tr/Mevzuat/DokumanGetir/1270 |
| BDDK 8198 | https://www.bddk.org.tr/Mevzuat/DokumanGetir/758 |
| BDDK 10631 | https://www.bddk.org.tr/Mevzuat/DokumanGetir/1184 |
| BDDK 10654 | https://www.bddk.org.tr/Mevzuat/DokumanGetir/1190 |
| BDDK 10479 | https://www.bddk.org.tr/Mevzuat/DokumanGetir/1155 |
| BDDK 9993 | https://www.bddk.org.tr/Mevzuat/DokumanGetir/1086 |
| BDDK 9646 | https://www.bddk.org.tr/Mevzuat/DokumanGetir/1038 |
| BDDK 9322 | https://www.bddk.org.tr/Mevzuat/DokumanGetir/808 |
| BDDK decision list | https://www.bddk.org.tr/Mevzuat/Liste/56 |
| Regulation 29363 (body) | https://www.resmigazete.gov.tr/eskiler/2015/05/20150522-2.htm |
| Regulation 29363, Annex 1 | https://www.resmigazete.gov.tr/eskiler/2015/05/20150522-2-1.pdf |
| Official Gazette 33401 (15.10.2026) | https://www.resmigazete.gov.tr/eskiler/2026/10/20261015-1.htm |
| Law 6502 | https://www.mevzuat.gov.tr/MevzuatMetin/1.5.6502.pdf |
| Regulation on Instalment Sales Contracts | https://www.mevzuat.gov.tr/File/GeneratePdf?mevzuatNo=20447&mevzuatTur=KurumVeKurulusYonetmeligi&mevzuatTertip=5 |
| Law 6361 | https://www.mevzuat.gov.tr/MevzuatMetin/1.5.6361.pdf |
| Law 6493 | https://www.mevzuat.gov.tr/MevzuatMetin/1.5.6493.pdf |
| Law 6701 | https://www.mevzuat.gov.tr/MevzuatMetin/1.5.6701.pdf |
| Law 6698 (KVKK) | https://www.mevzuat.gov.tr/MevzuatMetin/1.5.6698.pdf |
| Law 6197 | https://www.mevzuat.gov.tr/MevzuatMetin/1.3.6197.pdf |
| Law 1262 | https://www.mevzuat.gov.tr/MevzuatMetin/1.3.1262.pdf |
| Health advertising regulation (Official Gazette 33075) | https://www.resmigazete.gov.tr/eskiler/2025/11/20251112-2.htm |
| KVKK guide No. 51 (special-category data; p. 22, §1.6) | https://www.kvkk.gov.tr/SharedFolderServer/CMSFiles/70f95c73-06a2-44dc-81e9-34201bdd7f5c.pdf |
| KVKK guide No. 50 (banking; pp. 51–52, §4.3) | https://kvkk.gov.tr/SharedFolderServer/CMSFiles/12236bad-8de1-4c94-aad6-bb93f53271fb.pdf |
| TDB 2026 tariff (the PDF calls itself a guide tariff; minimum status unverified) | https://cdn.tdb.org.tr/tdborg/legislation/2026-yili-rehber-tarife-kitapcigi-2e4986c4-22e4-4172-b18c-442926e7475a.pdf |

## Open points

| Point | Who | By |
|---|---|---|
| In-house maximum term after Official Gazette 33401 (note D) | **Decided by Kaan, 2026-10-18:** 12 months as a `design` value; re-check for a Ministry decision before `freeze-v1` | Done |
| Medicines on card instalments (note B) | **Decided by Kaan, 2026-10-18:** count as health products, at most 9 months (`design`) | Done |
| The 12 legal citations still marked `primary_checked = false` (`medivade rules validate --strict` lists them): Claude re-reads each primary text | Claude | Before `freeze-v1` |
| KKDF and BSMV current rates; whether they or VAT apply to a clinic's own instalment (note C) | Claude: primary texts | Before `freeze-v1` |
| A Ministry of Trade instalment decision after 15.10.2026 | Claude re-checks ticaret.gov.tr | Before `freeze-v1` |
| SUT (the health implementation communique) Annex 2B point values for physiotherapy, psychotherapy and examinations (xlsx not opened) | Claude | W2, with the prices |
| TDB 2026 tariff: effective date and whether it is a binding minimum | Claude | W2, with the prices |
| Later amendments to Annex 1 after 2015 | Claude: consolidated annex on mevzuat.gov.tr | Before `freeze-v1` |
