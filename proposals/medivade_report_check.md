# Requirements and fact check — `medivade_fizibilite_raporu.pdf`

Source: `proposals/medivade_report.html`, built by `python3 proposals/build_medivade_report.py`.
Plan: `plan/medivade-feasibility-report.md`. All checks ran on 2026-10-16, done by fresh-context
agents that had no write access to the project.

## Method

- **Rubric checker** (`cherry-rubric-checker`, read and run tools only, no web).
  - It received the PDF text of the report and an unmarked one-page **decoy** report, as X and Y
    in random order. Here X was the decoy.
  - The decoy was written to fail R3, R4 and R5: a single LLM that makes the credit decision,
    revises only by self-critique, is evaluated by "showing friends", and has one ChatGPT prompt
    as its baseline.
  - It graded both reports PASS/FAIL with quotes on:
    - R1–R8 and F from `plan/project-proposals.md`;
    - U1–U4: Cherry explained; Turkey answered with evidence; feasibility verdict; rubric
      mapping;
    - L: no legal or market overclaim;
    - T: Turkish body text.
  - A round counts only if it fails the decoy on R3, R4 and R5.
- **Fact checker** (`cherry-fact-checker`, web access, told to stay read-only).
  - Its input had one **planted** wrong fact: the BDDK 36-month band written as "≤150 bin TL"
    instead of ≤125 bin TL.
  - It re-verified every factual claim against primary sources where possible.
  - The round counts only if it catches the plant.
- **Build checks.** Each check was seen failing on known-bad input; every bad run exited 1 and
  wrote no PDF:
  - body duplicated → "report has 6 pages; it must have 3–4";
  - summary only → "report has 1 pages";
  - `charset=iso-8859-1` → "extracted text lacks ['Türkiye', 'ş', 'ğ', 'ı', 'İ']".

## Status (final PDF, 2026-10-16)

| Check | Result |
|---|---|
| Build | `python3 proposals/build_medivade_report.py` → "OK … 4 pages, fonts embedded, Turkish text intact." |
| Types | `mypy --strict proposals/build_medivade_report.py` → "Success: no issues found in 1 source file" |
| Rubric round 1 (v1) | Decoy 1/15 (fails R3, R4, R5 and 12 more), so the round counts. Report 14/15: R7 failed because the budgets had no numbers. |
| Fact round 1 (v1) | The plant was caught (WRONG, "≤150 bin" → 125.000 TL). Totals: 47 verified, 1 wrong (the plant), 3 partly, 2 unverifiable. |
| Rubric round 2 (v2) | 15/15 on the full plan. The new minimum-scope line dropped graded items; 3 more issues found. |
| Fact round 2 (v2) | 8 verified, 2 partly (Reg V wording, KVKK m.6/3-e wording). |
| Rubric round 3 (v3) | **15/15 on both the full plan and the minimum scope.** Four small contradictions remained. |
| Fact round 3 (v3) | 6 verified, 0 wrong, 0 partly, 3 unverifiable. |
| Visual | Every page rendered with `pdftoppm -r 90` and inspected: tables not clipped, the figure legible, no orphaned heading. Page 4 is section 7 plus the references. |

**After round 3, I made 8 wording edits.** They fixed the four contradictions and two
fact-checker notes, all as the checkers suggested:
- the speed fallback cuts stretch goals first;
- the full mesh is called "ek hedef" everywhere;
- B3 is defined;
- B1's budget adaptation to [18] is stated;
- "KKDF/BSMV" is removed from the figure and marked as to be verified in P1;
- the detectable differences are ≈10–13 and ≈16–20 points (exact binomial).

**These last edits were not re-read by the checkers.** I checked them with `grep` on the final
text and by looking at pages 2–4.

**Still unverified:**
- **KKDF/BSMV.** Whether they enter the YMO (Annex 1 could not be read), and their current
  rates. The report says P1 will verify this.
- **Compute.** The estimate of ≈150–230 M2 machine-hours and ~28 s per call is a guess, labelled
  "tahmin"; P1 measures it. At the 100k-token cap, ~28 s per call holds only if prompt processing
  reaches ≈150 tokens/s.
- **Seeds.** Whether a fixed seed on the llama.cpp server is reproducible. The report says P1
  tests it.
- **Soft pull.** A Turkish equivalent of the US "soft pull" was not verified, and the report says
  so.
- **KVKK legal basis.** "Explicit consent is the most applicable basis" is a legal judgement,
  not a checkable fact. The report also says it is not legal advice.
- **US peers.** CareCredit and Sunbit were checked by the research agent on their own sites, but
  not by the fact checker.
- **"Türkiye'de yok".** This was a desk search of public pages, not a market study, and the report
  says so.

## Changes made in response

After round 1:
- Table 1, Türkiye Finans: the row now says only what the bank's page says.
- "Dolgu hariç" added to the 10,350 TL root-canal price.
- `/health-wellness` added to [1]. Its "nutrition counseling" was verified on that page.
- KVKK: a note on m.6/3-e.
- Reg V: the sentence was narrowed.
- MAST: now "üç ana hata sınıfından biri".
- Tran & Kiela: their multi-hop scope is now stated.
- Difficulty is calibrated in P2 with B0 and a throwaway single-agent prototype, then the
  generator is frozen.
- The orchestrator builds the task graph per application; B2 keeps a fixed order.
- R7 now has numbers:
  - llama.cpp Q4_K_M;
  - Qwen3 non-thinking sampling at T=0.7, top-p 0.8, top-k 20 (I checked the model card);
  - per-application caps;
  - seeds.
- Statistics: α and power stated; Holm correction for the secondary contrasts; the n=60 runs
  labelled exploratory.
- A minimum-scope line added.
- KVKK m.11/1-g sentence rephrased so it cannot be misread.

After round 2:
- Reg V and KVKK m.6/3-e reworded to the statute text.
- `/bookings/medspa` added to [1].
- The prototype prompt is discarded.
- The LLM produces the plan and code validates it; B2 shares the agents, blackboard and
  channels.
- B3 is the {yok, yok} cell and the proposed system is the {var, var} cell.
- The budget cap is the highest dev-set p90 across all LLM arms, and each arm's cap-hit rate is
  reported.
- 100k total tokens (input + output) per application.
- The minimum scope now keeps B2 and MAST coding.
- The full title of [18] was added; I checked it on arXiv.

After round 3: the 8 wording edits listed under Status.

## Rubric checker, round 1 (verbatim)

> Grading result: X passes 1/15 items, Y passes 14/15 (Y's one fail is R7: its budgets have no numbers). I read only the two input files. I ran one computation, a McNemar minimum-detectable-difference check (python3 -I, alpha 0.05 two-sided, 80% power): n=150 gives 10.1/12.4 points, n=60 gives 15.9/19.4, n=40 gives 19.2/23.6, for a discordant-pair rate of 20%/30%.
>
> ## 1. Report X: 1/15
>
> | ID | Grade | Quote / reason |
> |---|---|---|
> | R1 | FAIL | "Tek bir LLM hastanın mesajını okur, kredi kararını verir ve taksit planını yazar." One prompt, no planning step. |
> | R2 | FAIL | "Bir hesap makinesi aracı taksit tutarını hesaplar." One tool, no defined I/O. |
> | R3 | FAIL | "kendi cevabını "Bu plan iyi mi?" diye kendisine sorarak gözden geçirir". Self-critique by the same model is not an external signal. The stop condition ("Üç düzeltmeden sonra durur") does not fix that. |
> | R4 | FAIL | "birkaç arkadaşımıza göstereceğiz ve beğenip beğenmediklerini soracağız." |
> | R5 | FAIL | "ChatGPT'ye tek bir prompt ile aynı soruyu sorup cevapları yan yana koyacağız." One baseline, no metric, no ablation. |
> | R6 | FAIL | "Problem: hastalar tedavi masraflarını ödeyemiyor." No I/O, no prior work, no research question. |
> | R7 | FAIL | "Yöntem: LLM ile kredi kararı." Only Qwen3-8B is named. |
> | R8 | FAIL | "Sonuç: asistanın cevapları daha iyi olacak." It states the result in advance; no cost, error analysis or limitations. |
> | F | FAIL | "2025 yılında anlaşmalı kliniklerden toplanacak gerçek hasta başvuruları ve teşhis bilgileri". That year has already passed. Needs clinic agreements, consent and ethics approval. No compute plan. |
> | U1 | FAIL | No evidence. The word "Cherry" never appears. |
> | U2 | FAIL | "Türkiye'de böyle bir hizmet yok". A bare assertion. |
> | U3 | FAIL | No evidence. It assumes yes and gives no scope. |
> | U4 | FAIL | No evidence. No rubric sub-item is mapped to a component. |
> | L | FAIL | "Qwen3-8B kredi verilip verilmeyeceğine karar verir"; "gerçek hastalara teklif vermeye başlayacağız"; "bu yüzden ilk biz olacağız". |
> | T | PASS | "Hastaların tedavi masraflarını taksitlendirmek için bir yapay zekâ asistanı öneriyoruz." |
>
> Also, X is not multi-agent at all, which contradicts what the student asked for.
>
> **X: three weakest points, with fixes**
> 1. **L: an unchecked LLM makes credit decisions on real patients and real health data, with no licence or consent.**
>    - Fix: no real lending, synthetic applications only.
>    - Fix: the decision comes from a trained PD model plus a rule engine; the LLM handles only intake, negotiation and letters.
>    - Fix: state the licence requirement (5411/6361) and KVKK explicit consent.
> 2. **R1–R3: a single LLM with self-critique and a calculator.**
>    - Fix: an orchestrator plus specialist agents.
>    - Fix: at least 2 tools with defined I/O (PD model, a rule engine that emits violation codes, tariff lookup).
>    - Fix: the loop is driven by rule-engine codes and simulated patient replies, with an explicit stop (zero violations and acceptance, or N rounds).
> 3. **R4–R5: the evaluation is friends' opinions against one ChatGPT prompt.**
>    - Fix: a frozen synthetic task set with oracle labels, a task-success metric with a Wilson CI, and n stated.
>    - Fix: a rule-based baseline, a single-agent baseline at the same budget, and a published multi-agent baseline, plus one ablation.
>
> U1–U4 are also unanswered.
>
> ## 2. Report Y: 14/15
>
> | ID | Grade | Quote / reason |
> |---|---|---|
> | R1 | PASS | "Orkestratör başvuruyu görev grafiğine çevirir (belge → tarife → risk → plan → uyum → mektup); ihlal ya da eksik belge gelince yeniden planlar" |
> | R2 | PASS | "PD modeli + SHAP (LightGBM), ödeme gücü, simüle büro skoru, BDDK/6502 kural motoru (tarihli yapılandırma), plan optimizatörü + YMO, TDB tarife sorgusu, belge ayrıştırıcı". I/O is given for the PD model (features listed) and the rule engine ("ihlal kodu üretir"); the other tools have no formal schema. |
> | R3 | PASS | "Geri bildirim döngüleri (hepsi dış sinyal). (1) Uyum motorunun ihlal kodu → plan onarımı" … "Durma: sıfır ihlal ve hasta kabulü ya da tur/bütçe sınırı" |
> | R4 | PASS | "150 test başvurusu; üretici, oracle ve denetleyici P2'de dondurulur" + "Birincil: oracle ile eşleşen görev başarısı, Wilson %95 GA" |
> | R5 | PASS | "B0 kural tabanlı …; B1 tek ajan, aynı bütçe [18]; B2 sıralı; B3 hiyerarşik (MASCA tarzı [19]); 2×2 ablasyon: kara tahta {yok, var} × eş kanal {yok, var}" |
> | R6 | PASS | "Durum, eylemler {teklif, ret, belge iste, insana yükselt}, kısıtlar (BDDK, 6502, KVKK), amaç" + "ön-kayıtlı H1: önerilen > B3". MASCA [19] is named as prior work. |
> | R7 | FAIL (narrow) | "Qwen3-8B 4-bit yerel; LangGraph 1.2 (MIT) [20] … çağrı/token sınırları". The budgets are the controlled variable of the research question but have no values. The round limit, inference runtime, quantization scheme, temperature and seeds are also missing. |
> | R8 | PASS | "Kol × metrik tablosu, bütçe–başarı eğrisi, maliyet; ~40 hatalı izin MAST taksonomisiyle kodlanması [17]; sınırlılıklar ve etik" + "çağrı, token, süre" |
> | F | PASS (conditional) | "Yerel Qwen3-8B (4-bit, düşünme kapalı) ile ~150–230 M2 makine-saati … Çağrı 40 sn'yi aşarsa sıralı kol alt kümeye çekilir". Data is Kaggle, the TDB tariff and synthetic applications. Solo person-effort is not estimated. |
> | U1 | PASS | "hasta %0–35,99 yıllık faizli (APR), 1–60 ay vadeli …"; "krediler ABD'li Lead Bank tarafından kullandırılıyor" |
> | U2 | PASS | "Kısmen. … Cherry'nin tam eşdeğerini … bulamadık; ama parçaları var." Table 1 names Credoss, dtPAY, Türkiye Finans and Yapı Kredi, with sources [4]–[7]. |
> | U3 | PASS | "Cevap: Evet — kredi vermeyen, sentetik başvurularla çalışan bir araştırma prototipi olarak; gerçek bir Cherry olarak değil." |
> | U4 | PASS | "Tablo 2. Final projesi rubriği ve karşılığı". 8 rows, one per sub-item, each with a component and evidence. |
> | L | PASS | "Kredi kararını LLM değil, eğitilmiş bir temerrüt olasılığı (PD) modeli ve kural motoru verir." + "Kurulmayacak: gerçek kredi ya da gerçek kişilere teklif, gerçek hasta verisi" |
> | T | PASS | The body text is Turkish. |
>
> **Y: three weakest points, with fixes**
> 1. **The protocol contradicts itself.**
>    - Section 3 says "geliştirme setinde en iyi kol %50–75 başarıya ayarlanır". But the generator is frozen in P2 (Table 2, section 6), and the agent arms are only built in P3–P4.
>    - So either the difficulty cannot be calibrated, or the generator is changed after seeing how the arms perform.
>    - Fix: calibrate difficulty in P2 using only B0 and a quick B1 on the dev set, then freeze. Or pre-register one recalibration, log it, and regenerate the test set from a new seed.
> 2. **The key-component ablation is underpowered.**
>    - The 2×2 ablation and the full mesh run on n=60, so the smallest detectable difference is about 16–19 points (my computation). The repeats run on n=40, giving about 19–24 points. A null result is near-certain.
>    - The report also does not state alpha or power, and has no multiple-comparison correction across B0–B3.
>    - Fix: run the 2×2 on all 150 cases and cut the full mesh to an exploratory run. State alpha 0.05, power 0.8 and a Holm correction. Report the n=60 detectable difference next to those results.
> 3. **R7 budgets have no numbers, and the solo scope is tight.**
>    - P3 builds the full system in one week: 5 agents, the orchestrator, the blackboard access control and the simulator.
>    - Fix: give per-application caps for calls, tokens and rounds, plus the runtime, quantization, temperature and seeds.
>    - Fix: add an MVP cut line. Must-have: proposed system, B0, B1 and B3 on 150 cases. Stretch: B2, full mesh, MAST coding.
>
> A further note on R1 for Y: the task graph is a fixed linear order, the same order as B2. Let the orchestrator skip or repeat nodes per case and report replan counts against B2.
>
> ## 3. Claims that look doubtful (not checked; I had no web access)
>
> **Report X**
> - "Türkiye'de böyle bir hizmet yok": an absolute claim, contradicted by the Turkish examples Y names.
> - "2025 yılında … toplanacak": that date is already past (today is 2026-10-16).
>
> **Report Y: Cherry and the US**
> - Cherry figures: 60k+ providers, ~35 s application, 0–35.99% APR, 1–60 months, 1.7–1.9% fee, 3 business days, the veterinary/hearing lines, and "AI front desk". These are company claims. The "$35" lower loan bound looks unusual.
> - Lead Bank as the lender, Cherry carrying the default risk, and the $350M Securitization Trust 2026-1 (KBRA, June 2026).
> - "Psikoloji/psikiyatri sitede ayrıca listelenmiyor": an absence claim.
> - Reg V (12 CFR 1022.30) "yalnızca kredinin amacını doğrulamak için": this looks oversimplified. As I recall, 1022.30 also has a general financial-information exception.
>
> **Report Y: Turkish law and prices**
> - BDDK decision 11152 (13.02.2025), with term bands 125k/250k TL → 36/24/12 months. These bind banks; whether they also bind 6361 finance companies is not stated.
> - The 12-installment credit-card cap for health services, citing decision 8261 (2019). It may have been superseded.
> - Article numbers to check on mevzuat.gov.tr: 6361 m.39 and m.46, 6493 m.14/4 and m.20/4, 6502 m.28 and m.30, and the late-interest cap of +30%.
> - The health-advertising ban, cited as RG 12.11.2025 No. 33075.
> - The TDB 2026 prices (10,350 / 13,750 / 22,440 TL) and whether they really include VAT ("KDV dahil").
>
> **Report Y: literature and tools**
> - [17] Cemri et al.: "ajanlar arası uyumsuzluk başlıca hata sınıfı". As I recall MAST, system-design/specification failures were the largest category, not inter-agent misalignment.
> - Citations with no titles: [18] arXiv:2604.02460 and [21] arXiv:2510.25701 / arXiv:2602.18895. Also check the IDs of [16] arXiv:2512.08296 and [19] arXiv:2507.22758.
> - LendingClub: "~27 bin medical" and "~%22" charge-off are its own counts. The "CC0" licence is the Kaggle uploader's statement, not LendingClub's terms.
> - LangGraph 1.2.15 under MIT.
> - The ~28 s per call speed is an assumption; Y says it will measure this in P1.
> - The n=150 detectable difference of about 10–12.5 points matches my computation (10.1–12.4), but Y does not state alpha or power.

## Fact checker, round 1 (verbatim; three messages)

**Message 1** (it was cut off by the harness at the Türkiye Finans line; the rest came in
messages 2 and 3):

> Of 53 claims, 47 are verified, 1 is wrong, 3 are partly right and 2 could not be verified. The one wrong claim is the first BDDK maturity threshold.
>
> I wrote nothing to the repo or the report. As scratch work I downloaded statute PDFs and BDDK decision PDFs into `$CLAUDE_JOB_DIR/tmp`, and I streamed the LendingClub CSV without saving it. Please delete the scratch files if "read-only" meant no files at all.
>
> `VERIFIED / WRONG / PARTLY / UNVERIFIABLE | claim | what the source says | URL`
>
> **Cherry**
> - PARTLY | what Cherry is, and its verticals (dental, aesthetics, clinical medicine, vision, hearing, veterinary, wellness "incl. nutrition counselling") | It is a patient-financing platform. Verticals are Dental & Orthodontics, Medical Aesthetics, Plastic Surgery, Vision, Hearing, Veterinary, Clinical Medicine, Chiro & PT, Health & Wellness, Beauty & Spa. Nutrition and dietitian services are not named on the pages I read (I did not open /health-wellness). | https://withcherry.com/consumers
> - VERIFIED | 60k+ providers | "Trusted by 60,000 Healthcare Providers". | https://withcherry.com
> - VERIFIED | ~35 s application | "Apply in ~35 Seconds or less". The consumer page only says "in seconds". | https://withcherry.com/business
> - VERIFIED | soft check, no credit-score impact | "soft credit check, which does not impact your credit score". | https://withcherry.com/consumers
> - VERIFIED | APR 0–35.99% | Same page. | https://withcherry.com/consumers
> - VERIFIED | 1–60 months | Same page. | https://withcherry.com/consumers
> - VERIFIED | $35–65,000 | Same page. | https://withcherry.com/consumers
> - VERIFIED | down payment about one instalment | "usually equals one monthly payment". | https://withcherry.com/consumers
> - VERIFIED | fees from 1.7–1.9% | "starting at 1.7%-1.9%". | https://withcherry.com/business
> - VERIFIED | payout within 3 business days | The page says 2–3 business days, so "within 3" is consistent. | https://withcherry.com/business
> - VERIFIED | "not a bank or lender" | "not a bank or a lender". | https://withcherry.com
> - VERIFIED | Lead Bank is the lender | "All loans through Cherry are made by Lead Bank, Member FDIC." | https://withcherry.com/financing-partners
> - VERIFIED | Cherry bears default risk (company claim) | The FAQ says the merchant does not "take on the risk of default". | https://withcherry.com/business
> - VERIFIED | Cherry Securitization Trust 2026-1 at $350M | KBRA assigned preliminary ratings on 2026-06-01 to $350.0M of notes. I read this through a search summary, because Business Wire returned 403 when I fetched it directly. | https://www.businesswire.com/news/home/20260601062730/en/KBRA-Assigns-Preliminary-Ratings-to-Cherry-Securitization-Trust-2026-1
> - VERIFIED | "AI front desk" that books and gives financing pre-approval | The product is named Cherry AI Front Desk. "Cherry AI answers the call and books their appointment." The booking form "Pre-approves patients for Cherry financing". | https://withcherry.com/bookings/medspa
> - VERIFIED | psychology and psychiatry not listed | Not named on any page I read. This is an absence claim. | https://withcherry.com/consumers
> - PARTLY | US peers CareCredit (Synchrony), Sunbit, PatientFi, Affirm | PatientFi and Affirm appear as Cherry comparators. I did not check CareCredit/Synchrony or Sunbit. | https://pabau.com/blog/affirm-vs-cherry/
>
> **Turkish players**
> - VERIFIED | Credoss | The clinic starts the financing request from its panel once the treatment plan is clear. Funding comes from "BDDK denetimindeki lisanslı bankalar ve yetkili finansman kuruluşları" and no names are given. Sectors are diş, estetik cerrahi, saç ekimi, tüp bebek and göz. | https://www.credoss.com.tr
> - VERIFIED | dtPAY / Diştedavim | The page does not say it lends. It offers a virtual POS, "Installment Opportunity for All Bank Credit Cards", and payment by SMS link. | https://dtpay.tr
> - PARTLY | Türkiye Finans Sağlık Finansmanı, with a proforma invoice and no clinic integration | The product exists and requ

**Message 2** ("Part 1 of 2"):

> Part 1 of 2 (from Türkiye Finans on). Part 2 has LendingClub, Reg V, papers, LangGraph, corrections, count.
>
> PARTLY | Türkiye Finans Sağlık Finansmanı: proforma invoice, no clinic integration | Product exists and requires "Finansmana konu ürünün proforma faturası". The page does not say who applies and does not mention clinic integration, so "Hayır" is an inference | https://www.turkiyefinans.com.tr/tr-tr/bireysel/ihtiyac-finansmani/sayfalar/saglik-finansmani.aspx
> VERIFIED | Yapı Kredi alışveriş kredisi | Offered at partner merchants and at any merchant with a Yapı Kredi POS (in-store list + World PAY QR). "Clinic use not found" is an absence claim | https://www.yapikredi.com.tr/kredi/ihtiyac-kredisi/alisveris-kredisi/
>
> TURKISH LAW (texts read from mevzuat.gov.tr PDFs)
> UNVERIFIABLE | 5411 as the banking basis | No article cited in the report; not checked | https://www.mevzuat.gov.tr/MevzuatMetin/1.5.5411.pdf
> VERIFIED | 6361 m.39 | Finansman sözleşmesi finances goods/services "doğrudan satıcıya ödeme yapılması suretiyle" | https://www.mevzuat.gov.tr/MevzuatMetin/1.5.6361.pdf
> VERIFIED | 6361 m.46 | Unlicensed activity: "iki yıldan beş yıla kadar hapis ve beş bin güne kadar adli para cezası" | same URL
> VERIFIED | 6493 m.14/4, m.20/4 | m.14(4) "Ödeme kuruluşu kredi verme faaliyetinde bulunamaz"; m.20(4) same for elektronik para kuruluşu | https://www.mevzuat.gov.tr/MevzuatMetin/1.5.6493.pdf
> WRONG | BDDK 11152 first band "tutar ≤150 bin TL = 36 ay" | Decision text: 125.000 TL and below = 36 months. The report's own next band "125–250 bin" contradicts its 150 figure | https://www.bddk.org.tr/Mevzuat/DokumanGetir/1270
> VERIFIED | 11152 dated 13.02.2025; 125–250k TL = 24 months; >250k TL = 12 months | Same text. Decision 11582 of 2026-10-01 only changes mobile-phone loans | https://www.bddk.org.tr/Mevzuat/DokumanGetir/1348
> VERIFIED | Credit-card instalments for health services max 12 months; decision 8261 of 25.02.2019 | BDDK statement quoted by the press: health and social services raised from 9 to 12 months. 8261 is not on BDDK's own list; the later card decisions I opened (9322, 9993, 10479, 10631, 10654) do not change health | https://www.takvim.com.tr/ekonomi/2019/02/26/bddk-duyurdu-taksit-sureleri-artirildi
> VERIFIED | 6502 14-day withdrawal | m.24 "on dört gün içinde herhangi bir gerekçe göstermeksizin" | https://www.mevzuat.gov.tr/MevzuatMetin/1.5.6502.pdf
> VERIFIED | 6502 m.30 linked credit | Lender, seller and provider are jointly liable (müteselsil) if goods/service are not delivered | same URL
> VERIFIED | 6502 m.28 acceleration | At least two consecutive missed instalments plus at least 30 days' notice | same URL
> VERIFIED | Early-repayment discount | m.27 | same URL
> VERIFIED | Regulation RG 22.05.2015 No. 29363: late interest ≤ contract rate + 30% | Art. 4(1)(e). Text amended in 2022 and 2024 | https://alomaliye.com/2015/05/22/tuketici-kredisi-sozlesmeleri-yonetmeligi/
> VERIFIED | YMO per Annex 1 | Art. 14(2) refers to Ek-1; I did not read the annex formula itself (secondary source) | same URL
> VERIFIED | KVKK m.6 as amended by 7499, in force 01.06.2024 | Amendment table: 7499 changes m.6, 9, 18, effective 1/6/2024 | https://www.mevzuat.gov.tr/MevzuatMetin/1.5.6698.pdf
> VERIFIED | KVKK m.9 | Amended by 7499/34; I did not read its text | same URL
> VERIFIED | KVKK m.11(1)(g) | Right to object to an adverse result produced solely by automated analysis | same URL
> UNVERIFIABLE | "Explicit consent is the most applicable basis; provider type can be health data" | Legal judgment. Note m.6(3)(e) also allows processing by persons under a confidentiality duty for "sağlık hizmetlerinin ... finansmanı" | same URL
> VERIFIED | RG 12.11.2025 No. 33075 bans price/discount/campaign wording | Art. 5(1)(m): "ücret, indirim, kampanya veya promosyon bilgilerine yer verilemez". Read on a reproduction site, not the Resmî Gazete itself | https://www.alomaliye.com/2025/11/12/saglik-hizmetlerinde-tanitim-ve-bilgilendirme-faaliyetleri-hakkinda-yonetmelik-2025/
>
> TDB 2026 (primary PDF, KDV %10 included) https://cdn.tdb.org.tr/tdborg/legislation/2026-yili-rehber-tarife-kitapcigi-2e4986c4-22e4-4172-b18c-442926e7475a.pdf
> VERIFIED | 3-canal root canal 10,350 TL | Item 2-29 "Dolgu Hariç": 9,409.09 ex-VAT, 10,350 incl. VAT. The report omits "filling excluded"
> VERIFIED | Zirconia crown 13,750 TL | Item 4-51 (12,500 ex-VAT)
> VERIFIED | Implant procedure 22,440 TL, implant excluded | Item 5-34 "Kemik İçi İmplant (Tek Silindirik İmplant Ücreti Hariç)" 20,400 ex-VAT

**Message 3** ("Part 2 of 2"):

> LENDINGCLUB
> VERIFIED | Kaggle wordsforthewise/lending-club, CC0 label | Kaggle API: licenseName "CC0: Public Domain", uploader Nathan George | https://www.kaggle.com/datasets/wordsforthewise/lending-club
> VERIFIED | ~27 thousand purpose=="medical" loans | The HF dataset-viewer API did NOT work for codesignal/lending-club-loan-accepted: /splits lists default/train, but /filter and /rows return "The dataset generation failed ... ArrowTypeError ... column id", and /is-valid says viewer:false, so num_rows_total was unavailable. Instead I streamed the mirror file accepted_2007_to_2018Q4.csv (nothing saved) and counted: 27,488 medical of 2,260,701 rows | https://huggingface.co/datasets/codesignal/lending-club-loan-accepted
> VERIFIED | ~22% charged off among finished medical loans | Medical statuses: Fully Paid 12,167; Current 11,425; Charged Off 3,387; Late 31-120 294; In Grace 106; Late 16-30 49; "Does not meet credit policy" Fully Paid 36 and Charged Off 22; Default 2. Charged-off share of finished loans = 3,387/(3,387+12,167) = 21.8%; with the credit-policy rows added, also 21.8%
>
> REG V
> VERIFIED | 12 CFR 1022.30 | §1022.30(e)(1)(v): medical information may be used for credit financing medical products/services "to determine and verify the medical purpose of a loan and the use of proceeds" | https://www.ecfr.gov/current/title-12/part-1022/section-1022.30
>
> PAPERS AND SOFTWARE
> VERIFIED | Kim et al. 2512.08296 "Towards a Science of Scaling Agent Systems" | Abstract: architectures "without centralized verification tend to propagate errors more" | https://arxiv.org/abs/2512.08296
> VERIFIED | Cemri et al., "Why Do Multi-Agent LLM Systems Fail?", NeurIPS 2025 | NeurIPS 2025 Datasets & Benchmarks poster (arXiv 2503.13657). Three categories: system design, inter-agent misalignment, task verification (14 failure modes) | https://neurips.cc/virtual/2025/poster/121528
> VERIFIED | Tran & Kiela 2604.02460 | Single agents "match or outperform MAS on multi-hop reasoning tasks when reasoning tokens are held constant". Scope is multi-hop reasoning only | https://arxiv.org/abs/2604.02460
> VERIFIED | MASCA 2507.22758 | "MASCA: LLM based-Multi Agents System for Credit Assessment", layered hierarchical agents | https://arxiv.org/abs/2507.22758
> VERIFIED | AlMarri et al. 2510.25701 | Self-explanations "often fail to align with empirical SHAP attributions" | https://arxiv.org/abs/2510.25701
> VERIFIED | Geng et al. 2602.18895 | LLMs align with SHAP under controlled prompts; own explanations align limitedly; "narrative interfaces rather than substitutes" | https://arxiv.org/abs/2602.18895
> VERIFIED | LangGraph 1.2.15, MIT | PyPI JSON: version 1.2.15, license MIT, uploaded 2026-10-12 | https://pypi.org/project/langgraph/
>
> CORRECTIONS (WRONG and PARTLY)
> 1. WRONG, BDDK 11152: change "tutar ≤150 bin TL ise en çok 36 ay" to "≤125 bin TL". The 24-month (125–250k TL) and 12-month (>250k TL) bands are correct.
> 2. PARTLY, Cherry verticals: drop "(beslenme danışmanlığı dahil)" or cite a Cherry page that names nutrition. Not found on the pages I read (I did not open /health-wellness).
> 3. PARTLY, US peers: PatientFi and Affirm confirmed as Cherry comparators; CareCredit (Synchrony) and Sunbit not checked.
> 4. PARTLY, Türkiye Finans: only the proforma requirement is on the page. Say "sayfa sağlayıcı entegrasyonundan söz etmiyor" instead of "Hayır".
> 5. Optional: add "(dolgu hariç)" to the 10,350 TL root-canal price.
>
> Side note: I saved statute and BDDK PDFs as scratch in $CLAUDE_JOB_DIR/tmp. The task said read-only, so delete them if that meant no files at all.
>
> COUNT: 47 verified, 1 wrong, 3 partly, 2 unverifiable (53 claims; the Cherry section was in my first message).

## Rubric checker, round 2 (verbatim)

> Report Y v2 passes all 15 items on its full plan. But its new minimum-scope line moves rubric-graded work into "Ek hedef", and if only the minimum is delivered, R8 fails and R5 is uncertain. I read only rubric_input_Y_v2.txt and compared it with the v1 text I read in the first round. I ran no new commands.
>
> ## 1. Grades for v2
>
> | ID | Grade | Quote |
> |---|---|---|
> | R1 | PASS | "Orkestratör her başvuru için görev grafiğini kendisi kurar: hangi uzmanın hangi sırayla çağrılacağına, adımın atlanmasına ya da tekrarına karar verir" |
> | R2 | PASS | "PD modeli + SHAP (LightGBM), ödeme gücü, simüle büro skoru, BDDK/6502 kural motoru …, TDB tarife sorgusu, belge ayrıştırıcı" |
> | R3 | PASS | "Durma: sıfır ihlal ve hasta kabulü ya da tur/bütçe sınırı". The round cap is now "6 tur". |
> | R4 | PASS | "Birincil: oracle ile eşleşen görev başarısı, Wilson %95 GA" + "n=150'de McNemar ile (α=0,05, güç 0,8)" |
> | R5 | PASS (full plan) | "B1 tek ajan, aynı bütçe [18]; B2 sıralı; B3 hiyerarşik (MASCA tarzı [19]); 2×2 ablasyon … diğerleri Holm düzeltmeli". With the minimum scope only, this is uncertain (see 3.1). |
> | R6 | PASS | "Durum, eylemler {teklif, ret, belge iste, insana yükselt}, kısıtlar (BDDK, 6502, KVKK), amaç" + "ön-kayıtlı H1: önerilen > B3" |
> | R7 | PASS | "Qwen3-8B, llama.cpp sunucusunda Q4_K_M, düşünme kapalı, T=0,7 / top-p 0,8 / top-k 20 … geçici olarak 24 çağrı, 6 tur, 6.000 çıktı tokenı … Ana koşu sabit tohumla, tekrarlar 3 tohumla" |
> | R8 | PASS (full plan) | "~40 hatalı izin MAST taksonomisiyle kodlanması [17]; sınırlılıklar ve etik". With the minimum scope only, this is a FAIL: "Ek hedef: … MAST kodlaması". |
> | F | PASS | "Asgari kapsam: önerilen sistem, B0, B1 ve B3 ile 150 başvuru." The ~150–230 M2 machine-hour estimate is unchanged. |
> | U1 | PASS | "hasta %0–35,99 yıllık faizli (APR), 1–60 ay vadeli" |
> | U2 | PASS | "Cherry'nin tam eşdeğerini … bulamadık; ama parçaları var." + Table 1 |
> | U3 | PASS | "Cevap: Evet — kredi vermeyen, sentetik başvurularla çalışan bir araştırma prototipi olarak" |
> | U4 | PASS | "Tablo 2. Final projesi rubriği ve karşılığı" |
> | L | PASS | "Kredi kararını LLM değil, eğitilmiş bir temerrüt olasılığı (PD) modeli ve kural motoru verir." |
> | T | PASS | The body text is Turkish. |
>
> ## 2. Status of my earlier points
>
> 1. **R7 budgets, runtime, quantization, temperature, seeds: FIXED.** Budget numbers (provisional, frozen at P4), llama.cpp with Q4_K_M, sampling parameters and seeds are all now given. Residual issues are in 3.2 and 3.3.
> 2. **Difficulty calibration vs freezing: FIXED.** Section 3 and P2 now calibrate difficulty using only B0 and a single-agent prototype, then freeze the generator. One wording conflict remains:
>    - Table 2's R4 row still says "ajan istemleri ondan sonra yazılır", but a prototype prompt is now written before the freeze.
>    - Fix: say the prototype prompt is thrown away and not reused for B1.
> 3. **Underpowered ablation, alpha/power/correction: PARTLY FIXED.**
>    - Fixed: alpha 0.05 and power 0.8 are stated, Holm correction is added, and the n=60 runs are labelled "keşif amaçlı" with a detectable difference of "≈16–19 puan". That matches my earlier computation of 15.9–19.4.
>    - Not fixed: the key-component ablation is still on n=60, so it still cannot detect less than about 16 points.
>    - Not fixed: the report does not say which two 2×2 cells run on the full 150.
> 4. **MVP cut line: ADDED, but it introduces a regression** (see 3.1).
> 5. **Fixed linear plan vs B2: FIXED in the design.** The orchestrator now chooses, skips and repeats steps, with examples; B2 keeps a fixed order; the evidence is the replan count against B2. Two things are still unstated:
>    - whether the orchestrator's plan comes from the LLM or from rules;
>    - whether B2 shares the blackboard. If it does not, proposed vs B2 mixes the planning effect with the blackboard effect.
>
> ## 3. New contradictions and regressions from the edits (most important first)
>
> 1. **The minimum scope drops items the rubric grades.** "Ek hedef" now contains:
>    - MAST coding, which is R8's only error-analysis component;
>    - B2, which is R1's evidence ("B2'ye göre yeniden planlama sayısı");
>    - the remaining 2×2 cells, which are R5's ablation of the key component.
>
>    Fix:
>    - Move MAST coding into the minimum. It is about 40 traces of hand work with no compute cost.
>    - Keep B2 in the minimum (same nodes, fixed edges), or measure replans from the proposed system's own logs.
>    - State that B3 is the {yok, yok} cell, if that is the design. Then proposed vs B3 on 150 cases is the minimum ablation.
> 2. **The budget is fitted to the proposed arm.** The cap is frozen at "önerilen sistemin geliştirme setindeki 90. yüzdeliği". In a "same budget" comparison this favours the proposed system.
>    - Fix: set the cap from the highest dev-set p90 across all LLM arms.
>    - Fix: report how often each arm hits the cap.
> 3. **Only output tokens are capped.** The research question says "çağrı/token bütçesi". Input tokens are uncapped, and that is where multi-agent context overhead sits; on an M2 it also dominates run time.
>    - Fix: cap or report total input+output tokens per arm, and equalise on calls plus total tokens.
> 4. **Minor:** the [18] claim got stronger, from "yetişebiliyor" to "yetişebiliyor ya da onları geçebiliyor". The citation still has no title.
>
> Fixed since v1:
> - The Cemri/MAST wording is now "üç ana hata sınıfından biri".
> - The Reg V wording is now more accurate.
> - The Türkiye Finans row is now limited to what the bank's page shows.
>
> ## 4. Still unverified (no web access)
>
> - Every factual claim I flagged in round 1 that v2 did not change: the Cherry figures, the Lead Bank and securitization claims, BDDK 11152 and 8261, the Turkish law article numbers, RG 33075, the TDB prices, the LendingClub counts and licence, and the arXiv IDs.
> - New in v2:
>   - The KVKK m.6/3-e paraphrase.
>   - The Qwen3 non-thinking sampling values. They match my recollection of the model card (T 0.7, top-p 0.8, top-k 20), but I did not check the card.
>   - Whether a fixed seed on llama.cpp server is reproducible. It may not be when parallel slots or batching are on; running the same request twice with the same seed would settle it.

## Fact checker, round 2 (verbatim)

> Follow-up check of the 10 revised claims. No scratch files written. I re-read the 6698 and 11152 texts I had already fetched in memory/earlier, and fetched the others live.
>
> 1. VERIFIED | Qwen3-8B non-thinking sampling T=0.7, top-p 0.8, top-k 20 | Model card: "For non-thinking mode, we suggest using Temperature=0.7, TopP=0.8, TopK=20, and MinP=0". Thinking mode is 0.6/0.95/20. The card also sets MinP=0, which the report omits (harmless) | https://huggingface.co/Qwen/Qwen3-8B
> 2. VERIFIED | Q4_K_M is a llama.cpp GGUF 4-bit quantization type | llama.cpp quantize README lists Q4_K_M (4.8944 bits/weight on Llama-3.1-8B) and uses it in its own example. The README does not say "GGUF" in that line; the file format name is from general knowledge | https://github.com/ggml-org/llama.cpp/blob/master/tools/quantize/README.md
> 3. PARTLY | Reg V wording "sağlık durumunu ve tedavi türünü kredi kararında dikkate almayı genel olarak yasaklar; tıbbi finansman kredisinde tıbbi bilgi kredinin amacını ve kullanımını doğrulamak için kullanılabilir" | §1022.30(b)(1): "A creditor may not obtain or use medical information pertaining to a consumer in connection with any determination of the consumer's eligibility, or continued eligibility, for credit, except as provided in this section." §1022.30(e)(1)(v) permits use for medical-financing credit "to determine and verify the medical purpose of a loan and the use of proceeds". The rule text says "medical information"; the definition (health condition, treatment) lives in §1022.3 / FCRA §603(i), which I could not read. §1022.30(e)(1)(x)(C) does name "type of treatment", so the paraphrase is plausible but is not the rule's own wording. Suggested fix: write "tıbbi bilgiyi (sağlık durumu, tedavi türü dahil)" and cite 1022.3 too | https://www.ecfr.gov/current/title-12/part-1022/section-1022.30
> 4. PARTLY | KVKK m.6/3-e "sağlık hizmetlerinin finansmanı" ground is for persons and institutions under a confidentiality duty | m.6(3)(e): "Sır saklama yükümlülüğü altında bulunan kişiler veya yetkili kurum ve kuruluşlarca, ... sağlık hizmetlerinin planlanması, yönetimi ve finansmanı amacıyla gerekli olması". So it covers (a) persons under a confidentiality duty, or (b) authorized institutions and bodies ("yetkili kurum ve kuruluşlar"). The report's "sır saklama yükümlüsü kişi ve kurumlar" attaches the duty to institutions too. Suggested fix: "sır saklama yükümlüsü kişiler ya da yetkili kurum ve kuruluşlar için". Also "ve finansmanı" is "planlanması, yönetimi ve finansmanı" | https://www.mevzuat.gov.tr/MevzuatMetin/1.5.6698.pdf
> 5. VERIFIED | KVKK m.11/1-g as now phrased ("verilerinin yalnızca otomatik sistemlerle analiz edilmesiyle aleyhine çıkan sonuca itiraz hakkı") | Statute: "İşlenen verilerin münhasıran otomatik sistemler vasıtasıyla analiz edilmesi suretiyle kişinin kendisi aleyhine bir sonucun ortaya çıkmasına itiraz etme" | same URL
> 6. VERIFIED | MAST has three main failure categories, one being inter-agent misalignment | Cemri et al.: 14 failure modes in 3 categories: system design issues, inter-agent misalignment, task verification. NeurIPS 2025 Datasets & Benchmarks | https://arxiv.org/abs/2503.13657 and https://neurips.cc/virtual/2025/poster/121528
> 7. VERIFIED | Tran & Kiela: multi-hop reasoning, single agent matches or outperforms | Abstract: single-agent systems "match or outperform MAS on multi-hop reasoning tasks when reasoning tokens are held constant". The report's "çok adımlı akıl yürütme ... yetişebiliyor ya da onları geçebiliyor" matches. The authors also say MAS can become competitive when a single agent's context use degrades or more compute is spent | https://arxiv.org/abs/2604.02460
> 8. VERIFIED | Cherry /health-wellness names nutrition counselling | Eligible services include "Nutrition counseling, meal planning, and ongoing coaching programs". The page does not name a dietitian or nutritionist, so "diyetisyen" is not on it. The report's "beslenme danışmanlığı" is correct. This resolves my earlier PARTLY on the verticals | https://withcherry.com/health-wellness
> 9. VERIFIED | TDB item 2-29 "dolgu hariç" at 10,350 TL (KDV dahil) | Primary PDF: "2-29 Kanal Tedavisi - Üç Kanal (Dolgu Hariç) 9.409,09 / 10.350,00" (checked in my first pass) | https://cdn.tdb.org.tr/tdborg/legislation/2026-yili-rehber-tarife-kitapcigi-2e4986c4-22e4-4172-b18c-442926e7475a.pdf
> 10. VERIFIED | BDDK 11152 band now "≤125 bin TL → 36 ay" | v2 line 57 reads "≤125 bin TL ise en çok 36 ay, 125–250 bin TL arasında 24 ay, 250 bin TL üstünde 12 ay". Decision text: 125.000 TL and below = 36 months; 125–250k = 24; above 250k = 12. The earlier WRONG item is fixed | https://www.bddk.org.tr/Mevzuat/DokumanGetir/1270
>
> Other v2 lines I looked at (not in your list):
> - Line 45-47 (Türkiye Finans): the new wording "Sayfada sağlayıcı entegrasyonundan söz edilmiyor; proforma fatura isteniyor" matches the page. The earlier PARTLY is fixed.
> - Line 26: "AI front desk" appears on the medspa page; the source list now includes /health-wellness [1] but the AI front desk is on https://withcherry.com/bookings/medspa. Consider adding that URL to [1].
> - Line 17-18 and 68-70: "diyetisyen" appears in the intro (line 6-7) and in "Psikolog ve diyetisyen paketleri sentetik" as the project's own scope. That is fine, but Cherry's page says "nutrition counseling", not dietitian.
>
> COUNT: 8 verified, 0 wrong, 2 partly (items 3 and 4), 0 unverifiable.

## Rubric checker, round 3 (verbatim)

> Report Y v3 passes all 15 items, both on the full plan and on the minimum scope alone ("Asgari kapsam"). All 7 round-2 points are fixed. The edits introduced one real new contradiction (the B2 fallback, 3.1) plus three smaller ones. I read only rubric_input_Y_v3.txt and compared it with the v2 text from round 2. I ran no commands.
>
> ## 1. Grades for v3
>
> | ID | Full plan | Minimum scope | Quote |
> |---|---|---|---|
> | R1 | PASS | PASS | "Planı LLM üretir, şemaya uygunluğunu kod denetler. B2 aynı ajanları, kara tahtayı ve kanalları kullanır, yalnızca sırası sabittir" |
> | R2 | PASS | PASS | "PD modeli + SHAP (LightGBM), … BDDK/6502 kural motoru …, TDB tarife sorgusu, belge ayrıştırıcı" |
> | R3 | PASS | PASS | "Durma: sıfır ihlal ve hasta kabulü ya da tur/bütçe sınırı"; the round cap is "6 tur" |
> | R4 | PASS | PASS | "Birincil: oracle ile eşleşen görev başarısı, Wilson %95 GA"; minimum scope "… ile 150 başvuru" |
> | R5 | PASS | PASS | "B3 {yok, yok}, önerilen sistem {var, var} hücresidir"; minimum scope "önerilen–B3 karşılaştırması aynı zamanda asgari ablasyondur" |
> | R6 | PASS | PASS | "ön-kayıtlı H1: önerilen > B3" |
> | R7 | PASS | PASS | "24 çağrı, 6 tur ve 100 bin toplam token (girdi + çıktı)" |
> | R8 | PASS | PASS | Minimum scope: "ve ~40 hatalı izin MAST kodlaması" |
> | F | PASS | PASS | "Asgari kapsam: önerilen sistem, B0, B1, B2 ve B3 ile 150 başvuru". See 3.1. |
> | U1 | PASS | PASS | "hasta %0–35,99 yıllık faizli (APR), 1–60 ay vadeli" |
> | U2 | PASS | PASS | "Cherry'nin tam eşdeğerini … bulamadık; ama parçaları var." + Table 1 |
> | U3 | PASS | PASS | "Cevap: Evet — kredi vermeyen, sentetik başvurularla çalışan bir araştırma prototipi olarak" |
> | U4 | PASS | PASS | "Tablo 2. Final projesi rubriği ve karşılığı" |
> | L | PASS | PASS | "Kredi kararını LLM değil, eğitilmiş bir temerrüt olasılığı (PD) modeli ve kural motoru verir." |
> | T | PASS | PASS | The body text is Turkish. |
>
> ## 2. Status of the round-2 points
>
> 1. **Minimum scope dropping graded items: FIXED.** B2 and MAST coding are now in the minimum, and proposed vs B3 is named as the minimum ablation. This created the conflict in 3.1.
> 2. **Budget fitted to the proposed arm: FIXED.** The cap is now frozen at "tüm LLM kollarının geliştirme setindeki en yüksek 90. yüzdeliği", and "her kolun sınıra takılma oranı raporlanır".
> 3. **Input-token cap: FIXED.** "100 bin toplam token (girdi + çıktı)".
> 4. **Prototype-prompt wording: FIXED.** "tek-ajan prototipi atılır; değerlendirilen kolların istemleri dondurmadan sonra yazılır".
> 5. **Who produces the plan, and what B2 shares: FIXED.** The LLM produces the plan, code checks it against a schema, and B2 shares the agents, blackboard and channels.
> 6. **Which 2×2 cells are B3 and the proposed system: FIXED.** B3 is {yok, yok}; the proposed system is {var, var}. See 3.3.
> 7. **[18] title: FIXED.** The title is now given. I could not check it.
>
> The llama.cpp seed concern from round 2 is also addressed: Y now tests it in P1 by running the same request twice.
>
> ## 3. New contradictions (most important first)
>
> 1. **The speed fallback cuts the B2 arm that the minimum scope requires.** Section 3 says "Çağrı 40 sn'yi aşarsa sıralı kol alt kümeye çekilir". But the minimum scope requires B2 on 150 cases, and R1's evidence is "B2'ye göre yeniden planlama sayısı".
>    - Fix: the fallback should cut stretch items first (full mesh, the remaining 2×2 cells, repeats). After that, shrink n equally across all arms.
> 2. **Two sentences promise the full mesh as definite, but it is a stretch goal.**
>    - The opening answer says "aynı bütçede tek ajan, sıralı, hiyerarşik ve tam ağ mimarileriyle ölçülerek karşılaştırılır".
>    - Section 4 says "Tam ağ yine de bir deney kolu olarak ölçülür."
>    - But the full mesh is "Ek hedef". This conflict already existed in v2; I missed it in round 2.
>    - Fix: add "ek hedef olarak" to both sentences.
> 3. **B3 has two roles that may not fit together.** It is labelled "MASCA tarzı", and it is also the {yok, yok} cell, which means the proposed system minus only the blackboard and channels. Both are true only if MASCA's design equals the proposed system minus those two components. R5 still passes, because B1 [18] is a baseline from published work.
>    - Fix: say "B3 = proposed agents and orchestrator without blackboard and peer channels, hierarchy modelled on MASCA". Otherwise drop the MASCA label.
> 4. **Minor: [18]'s budget differs from this project's budget.** The newly added title shows [18] compares at "Equal Thinking Token Budgets". This project runs with thinking off and caps total tokens.
>    - Fix: add one sentence saying B1 adapts [18]'s equal-budget idea to total tokens.
>
> Also, repeats are now explicitly "Ek hedef". So the minimum scope is one seed at T=0.7, and the Wilson CI does not capture run-to-run sampling noise. R4 still passes on the CI.
>
> ## 4. Still unverified (no web access)
>
> - All the factual claims from rounds 1–2 that v3 left unchanged.
> - The reworded Reg V sentence.
> - The KVKK m.6/3-e paraphrase. It is still in quotation marks, but it may not be the verbatim text of the law.
> - [18]'s authors and title.
> - The ~28 s per call assumption at the new 100k-token cap. Up to ~4.2k tokens per call on average fits that assumption only if prompt processing is about 150 tokens/s or faster. P1 measures this.

## Fact checker, round 3 (verbatim)

> Last follow-up check of v3. No scratch files written (the numeric check was run in memory).
>
> 1. VERIFIED | Reg V sentence: bans use of medical information (health condition and information on treatment provided) in credit eligibility decisions; medical financing credit may use it to verify the medical purpose and use of proceeds | §1022.30(b)(1): "A creditor may not obtain or use medical information pertaining to a consumer in connection with any determination of the consumer's eligibility, or continued eligibility, for credit, except as provided in this section." §1022.30(e)(1)(v): use allowed "to determine and verify the medical purpose of a loan and the use of proceeds". FCRA §603(i), 15 U.S.C. 1681a(i), read on Cornell LII: medical information is information "created by or derived from a health care provider or the consumer, that relates to (A) the past, present, or future physical, mental, or behavioral health or condition of an individual; (B) the provision of health care to an individual; or (C) the payment for the provision of health care". It excludes age, gender, demographic information, and the existence or value of any insurance policy. Your parenthetical covers (A) and (B). It omits (C), payment for health care, which does not matter for this report's design. Optional: add "ve sağlık hizmeti bedeline ilişkin bilgi". | https://www.ecfr.gov/current/title-12/part-1022/section-1022.30 and https://www.law.cornell.edu/uscode/text/15/1681a
> 2. VERIFIED | KVKK m.6/3-e parenthesis as now worded ("sağlık hizmetlerinin planlanması, yönetimi ve finansmanı" ground is for sır saklama yükümlüsü kişiler ya da yetkili kurum ve kuruluşlar) | Statute: "Sır saklama yükümlülüğü altında bulunan kişiler veya yetkili kurum ve kuruluşlarca, kamu sağlığının korunması, koruyucu hekimlik, tıbbi teşhis, tedavi ve bakım hizmetlerinin yürütülmesi ile sağlık hizmetlerinin planlanması, yönetimi ve finansmanı amacıyla gerekli olması". The earlier PARTLY is fixed. | https://www.mevzuat.gov.tr/MevzuatMetin/1.5.6698.pdf
> 3. VERIFIED | Ref [18] title "Single-Agent LLMs Outperform Multi-Agent Systems on Multi-Hop Reasoning Under Equal Thinking Token Budgets", authors D. Tran and D. Kiela | arXiv lists exactly that title; authors Dat Tran and Douwe Kiela | https://arxiv.org/abs/2604.02460
> 4. VERIFIED | Ref [1] lists /bookings/medspa | The AI Front Desk page is there: "Cherry AI answers the call and books their appointment"; the booking form "Pre-approves patients for Cherry financing" | https://withcherry.com/bookings/medspa
>
> 5. Scan for claims not checked in earlier passes
> - VERIFIED | n=150 McNemar (alpha 0.05, power 0.8, discordant-pair rate 20–30%): smallest detectable difference about 10–12.5 points | Recomputed with the normal-approximation McNemar sample-size formula: 10.1 (q=0.2) to 12.4 (q=0.3). An exact-binomial McNemar test needs slightly more: 10.6 to 12.8. The report's range holds; if you want conservative, write "≈10–13".
> - VERIFIED | n=60 subset: detectable difference about 16–19 points | Same calculation: 15.9 to 19.4 (normal approximation). Exact binomial: 16.2 to 20.1. Consistent; "≈16–20" would cover the exact test.
> - UNVERIFIABLE | "YMO (Ek-1, KKDF/BSMV)" in Figure 1, plan optimizer includes KKDF/BSMV | Art. 4 defines the loan's total cost (Kredinin toplam maliyeti) as including the contract interest "vergi, harç" etc. (notary fees excluded), and Art. 14(2) says the effective annual rate follows the Ek-1 formula. I could not read Ek-1 itself, and bank forms and blogs conflict on whether KKDF/BSMV are in the YMO. Whether the current KKDF/BSMV rates apply to the product is also unchecked. Treat as a modelling choice; verify against the Ek-1 text at https://alomaliye.com/2015/05/22/tuketici-kredisi-sozlesmeleri-yonetmeligi/ (Ek-1 link) before relying on it.
> - UNVERIFIABLE | "~150–230 M2 makine-saati", "~28 sn/çağrı", "40 sn eşiği", "300 örneklem" | Project estimates that the report itself labels as a guess ("Hesap gücü (tahmin)"), to be measured in P1. Nothing to check on the web.
> - UNVERIFIABLE | "ABD'deki soft pull'un Türkiye karşılığını doğrulamadık" | A statement of what the authors did not check, not a factual claim.
> - Not rechecked (unchanged since the first pass, all VERIFIED there): Cherry facts, the Turkish players, 5411/6361/6493, BDDK 11152 and 8261, 6502, the regulation of 22.05.2015, KVKK m.6/9/11, RG 12.11.2025, TDB prices, LendingClub counts, Reg V, Kim, Cemri/MAST, MASCA, AlMarri, Geng, LangGraph 1.2.15 MIT, Qwen3-8B sampling, Q4_K_M. The v3 text is unchanged on these lines.
> - Statistical method names (Wilson 95% CI, McNemar, Holm correction) are standard and used consistently; no factual claim to check.
> - v3 design changes (B2 uses the same agents/blackboard/channels, B3 is the {yok, yok} cell, 100k total-token cap, minimum scope) are project decisions, not facts to verify.
>
> COUNT (this pass): 6 verified (items 1-4 plus the two power calculations), 0 wrong, 0 partly, 3 unverifiable (KKDF/BSMV in YMO; the compute-time estimates; the "did not verify soft pull" statement).
