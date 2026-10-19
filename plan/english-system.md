# Medivade in English, and no earlier working name

Spec: spec/personalized-health-financing.md (amended by this plan) · Large change · Status: approved 2026-10-19

## Goal

On 2026-10-19 Kaan asked to remove every mention of the project's earlier working name (a US company's
brand) and anything Turkish from the whole project: "everything will be English, and nothing
about that name will remain" (translated). Asked
how far "everything English" goes, he chose **the system too**.

Done when:
1. No tracked file mentions the earlier working name. Check: `git grep -i 'ch[e]rry'` prints
   nothing (the brackets keep this file from matching itself).
2. No tracked text file holds Turkish-language text. This covers requests, phrasings, prompts,
   patient replies, reason codes, UI, tests and docs. Check: a new test scans every tracked text
   file for Turkish letters (c and s with cedilla, g with breve, dotted and dotless i, o and u
   with umlaut) and for a list of common Turkish words written without them. Its only
   exceptions are the proper names in Open question 1.
3. The system runs in English from end to end:
   - the patient's request, P's questions and offers;
   - the patient's replies;
   - the explanation;
   - the app's chat.
4. A new evaluation, **eval-v2**, is pre-registered, frozen at a git tag and run on English
   tasks. The paper and the two-page proposal report its numbers.
5. **Turkey stays the setting.** Its law, Regulation 29363's Annex 1, KVKK, the financing rules
   and the TL are all described in English.

## Decisions (Kaan can overrule any of them)

- **Names lose their Turkish marks:**
  - `request_tr` → `request`;
  - `health_note_tr` → `health_note`;
  - `explanation_tr` → `explanation`;
  - `question_tr` → `question`;
  - `answer_tr` → `answer`;
  - `reply_tr` → `reply`;
  - `text_tr` → `text`.

  The annual-cost-rate tool, module, class and field, named after the Turkish acronym, become
  `finance_apr` / `apr.py` / `Apr` / `apr_percent`. The acronym becomes "annual cost rate", and
  the regulation's annex is written "Annex 1".
- **Money:** amounts stay integer kurus (1/100 TL) in code, spelled in ASCII, since the TL stays.
  Text writes "kurus" or "1/100 TL". Numbers are written the English way: 18,000 TL and 2.5%.
- **Legal sources:** cited by their English title and Official Gazette number, with the quotes
  translated, e.g. "Regulation on Consumer Credit Contracts, Official Gazette no. 29363, Annex 1".
- **The Turkish evaluation leaves the working tree:**
  - `prereg.md` v1, `runs/results/test-v1`, and every v1 run folder's scores (dev, pilot, test,
    health-blind);
  - the v1 numbers in the paper and the proposal.

  They stay in git history and under the tag `eval-v1`. Spend ledgers stay, because they are the
  money record and hold no Turkish.
- **Early project-selection files are deleted.** They carry the earlier name, or Turkish, or both, and no
  rubric line uses them:
  - `proposals/`;
  - three PDFs at the repo root: the feasibility report and the project proposals (both with
    Turkish file names) and `quant_project_ideas.pdf`;
  - `plan/medivade-feasibility-report.md`, `plan/quant-project-proposals.md`;
  - `spikes/tr_smoke.py`, `src/medivade/stats/tr_smoke.py` and its test.

  `CourseOutline DSAI 582.pdf` is the instructor's and stays.
- **No new difficulty pilot.** The kinds and difficulties stay as v1 tuned them. Tuning is on the
  English dev set, with the same budget for P and S: at most two prompt steps each, checked on
  dev only.

## Files that change

1. **Deletions** (Decisions).
2. **Data:**
   - `data/tasks/phrases.toml`: English seen and unseen phrasings;
   - `data/catalog/templates.toml` and `prices.toml`: English names and search words;
   - `data/rules/financing.toml` and `FACTCHECK.md`: English text and translated titles and
     quotes;
   - `data/credit/scorecard.toml`;
   - `data/tasks/*.jsonl`: regenerated.
3. **Ground truth:**
   - `groundtruth/generate.py`;
   - `amounts.py`: English number words, e.g. "eight thousand five hundred lira";
   - `simulator.py`: English patient replies.
4. **Agents and baselines:**
   - prompts in `agents/orchestrator.py`, `agents/system.py`, `baselines/react.py` and
     `baselines/notools.py`;
   - `baselines/rules.py`: R's regex reader, rewritten for English.
5. **Domain, tools and checks:**
   - field renames across `case.py`, `domain/`, `patient.py`, `human.py`, `tools/`, `trace.py`
     and `replay.py`;
   - `credit/scorecard.py`: English reason codes;
   - the annual-cost-rate module → `finance/apr.py`;
   - `rules/model.py`, `rules/validate.py`;
   - the faithfulness checker reads numbers the English way only;
   - kurus, in ASCII, in messages and docstrings.
6. **App:**
   - `ui/screens/*`, `views.py`, `live.py`: labels, the New case example, chat text;
   - `pyproject.toml`: drop the dotless-i confusable allowance.
7. **Tests:**
   - the 29 files with Turkish strings;
   - the new no-Turkish scan (Goal 2).
8. **Evaluation v2:**
   - `prereg.md` rewritten for eval-v2;
   - a new `budget.test-v2.toml`;
   - the runs, `runs/results/test-v2`;
   - `evaluation/latex.py` points at v2, and `paper/generated/` is regenerated.
9. **Paper and proposal:**
   - every section re-read against the v2 numbers;
   - "Turkish request" becomes "request";
   - the discussion's claim about reading Turkish becomes one about reading the request;
   - a new case study from a v2 trace;
   - `refs.bib` (the regulation's English title);
   - Fig. 1 (`finance_apr`);
   - `proposal.tex`, kept to two pages.
10. **Docs:**
    - README, with an English demo script;
    - `docs/rubric.md`;
    - the spec: AS-5 "the explanation is English", EV-1's phrasing sets;
    - an intent amendment line;
    - plan v2 and `plan/app-final.md` notes;
    - `.claude/updates.md`.

    `CLAUDE.md` is not edited without Kaan's yes. Its one Turkish-letter line is the
    university's name (Open question 1).

## Order of work

Each step ends in a check and a commit.

1. **The earlier name and the early files out.**
   - Check: `git grep -i 'ch[e]rry'` prints nothing; the gate is green.
2. **Renames** (`_tr` fields, the annual-cost-rate module). Mechanical; behaviour is unchanged.
   - Check: the gate is green.
3. **English data, generator and simulator; tasks regenerated.**
   - Check: the determinism and count tests pass.
   - Check: R-gold, which needs no model and costs nothing, solves every dev and test task, the
     same consistency check v1 had.
4. **English prompts and R's English reader.**
   - Check: R on dev, which is free, is tuned only on dev.
   - Check: the scripted-model tests are green.
5. **UI, docs and tests in English; the no-Turkish scan added.**
   - Check: the scan is seen failing on a planted Turkish line, then passes.
   - Check: an AppTest English chat and browser screenshots.
6. **Dev tuning** (paid, from the dev budget).
   - P and S get at most two prompt steps each.
   - Ablations, NoTools and R run once on dev.
   - Check: dev success by row. If P and S are both above 95% on dev, stop and tell Kaan before
     any test run. A ceiling would leave the comparison without power.
7. **Pre-registration v2 and the tag `eval-v2`.**
   - Kaan reads `prereg.md` v2.
   - Then Kaan approves the test budget (below), and the test runs follow: the 8 rows on run 0;
     P and S on runs 1 and 2; NoTools on run 1; the health-blind check.
   - Check: the runs audit is complete.
8. **Report, paper and proposal.**
   - `medivade report`, `medivade paper`, the paper and the proposal rebuilt.
   - Every interpretive sentence is re-read against the v2 numbers; none is carried over on
     trust.
   - Check: `test_latex.py` passes; the paper compiles; the proposal is two pages.
9. **One real English New case run in the app** (live budget), **a fresh verifier** against this
   plan, then the gate, commits and push.
   - A new traces release asset needs Kaan's yes at that step, because it changes live state.

## Risks

1. **The results change** (riskiest). The paper's story may not hold: P and S, the ablation gaps,
   negotiation.
   - Mitigation: pre-register before any test run; regenerate every number; re-read every claim.
   - A fresh verifier checks the paper against the v2 report.
2. **English makes the tasks too easy.** A ceiling would erase the differences.
   - Mitigation: the dev check in step 6 stops the work before money goes to the test runs.
3. **A Turkish string survives.** Turkish words without special letters pass a letter scan.
   - Mitigation: the scan has a word list as well, and the verifier reads the data files.
4. **Tuning fairness.** v1's prompts were tuned in Turkish.
   - Mitigation: P and S get the same English tuning budget on dev, written into the v2
     pre-registration.
5. **Spend.** v1's test runs cost $11.24, so v2 is expected at about $12.
   - Every call goes through a budget guard.
   - The test cap needs Kaan's yes.
6. **Old traces no longer load.** v1 traces use the `_tr` field names.
   - The app reads v2 traces only; v1 stays under `eval-v1` and in its release asset.
7. **Time.** About two to three working sessions. The calendar allows it: Week 14 is in
   December.

## Proof

| Goal | Proof |
|---|---|
| 1. No earlier name | `git grep -i 'ch[e]rry'` prints nothing |
| 2. No Turkish | the new scan test, seen failing on a planted line |
| 3. English end to end | AppTest chat; browser screenshots; one real English New case run |
| 4. eval-v2 | `prereg.md` v2 and the tag before the test runs; runs audit; `report.json`; `test_latex.py`; the paper compiles; the proposal is two pages |
| 5. Turkey as the setting | the finance and rules tests unchanged in substance; FACTCHECK in English |
| All | the gate; a fresh verifier against this plan |

## Money

Approving this plan approves dev tuning from `budget.approved.toml` (dev-w3-w5). That budget has
spent $2.93 of $15; this plan expects about $1–3 more.

The test runs need a separate yes at step 7, for a new `budget.test-v2.toml` with an $18 cap
(the same as v1's).

## Open questions (Kaan)

1. **Proper names with Turkish letters:** the university's official name (README, CLAUDE.md, the paper's
   affiliation) and the abbreviation KVKK.
   - Recommendation: keep them as proper names, and make them the only exceptions of the scan.
2. **Git history and GitHub:** old commits, the tag `eval-v1` and the release asset
   `traces-2026-10-19` still hold the earlier name (the commit `b1f8d4b` and the deleted files) and
   Turkish.
   - Rewriting history needs a force push and cannot be undone.
   - Recommendation: leave the history; replace the release asset with a v2 one at step 9, and
     delete the old asset only with Kaan's yes.

## Changes after approval (2026-10-20)

- **Where v1 lives (Kaan, 2026-10-20):** v1 is kept apart from the main places, for later
  comparison: a local folder `~/Desktop/Medivade-v1-archive/` and a private GitHub repository
  `Medivade-v1-archive`, each holding the snapshot at `34a36ab` (without the early
  project-selection files), the v1 traces (release asset `traces-v1`, sha256 checked) and the
  live runs made with v1. The main repository's release `traces-2026-10-19` and tag `eval-v1`
  were deleted after the copy was checked; git history is unchanged, as Open question 2
  recommended. The English traces are the release asset `traces-v2-2026-10-19`.
- **The runs** were stopped twice by the provider (credit, then the account's monthly usage
  limit) and resumed as `prereg.md` provides; $10.82 of the $15 cap was spent.
- **The only Turkish-letter word in the English traces is "kurus" with its cedilla**, written by
  the model as the name of the TL's subunit; the traces are raw data and stay as recorded. It
  reaches the patient: in 74 of the 2,480 test and health-blind runs, a question from P or one
  of its ablations asks for an amount in kurus, likely because Intake's prompt names the budgets
  by their field names (S sees the same names and never did). Two explanations also write it,
  and one P explanation uses the Turkish word for a promissory note. Kaan decided on 2026-10-20
  to leave the frozen system as it is and disclose this in the paper.
- **The test cap is $15, not $18** (Money above): Kaan approved $15 on 2026-10-19.
- **R-gold solved 21 of the 22 dev tasks, not all** (step 3): on `dev-020`, a compound task,
  R's fixed order softens the avoided product where the oracle softens the patient's least
  important preference. v1's last R-gold dev run failed the same task the same way. R-gold
  solved 200 of 200 test tasks.
- **Corrections to `prereg.md`** (its last section, 2026-10-20): the prompts gained an amount
  example beyond the translation, the catalog's search words were written with the unseen
  phrasings in view, and v1's results had been read before the freeze. The paper says so.
- **The notes in plan v2, `plan/app-final.md` and `plan/paper-rest.md`** (Files that change,
  10) were added on 2026-10-20, after the verifier found them missing.
- **The app's live runs made with v1** moved from the ignored `runs/live-20261019/` to the
  archive's `live/` folder on 2026-10-20 (sha256 checked); the app could not load them.

