# Pre-registration — Medivade test evaluation (v2)

Status: approved by Kaan 2026-10-19 · Binding from the commit tagged `eval-v2`.
Kaan's decision on the likely ceiling (2026-10-19): run the same design.
`medivade run --split test` and `--split healthblind` refuse to run without this file and that
tag.

## Why there is a v2

On 2026-10-19 Kaan moved the whole project to English (`plan/english-system.md`): the tasks'
text, the patient, the prompts, the app and the documents. An earlier evaluation, frozen at
commit `8ee93e2` (tag `eval-v1` until 2026-10-20), ran this same design on a non-English version
of the tasks and the system. Its results are withdrawn: they are not reported anywhere and are
kept, with their traces, in the separate private repository `Medivade-v1-archive` (pointer
updated 2026-10-20). The design is unchanged:
- **The tasks:** the same 200 test tasks, identical to v1 apart from the request and
  health-note text (truth, expected action, profile, kind and phrasing set).
- **Unchanged parts:** the rows, the limits, the scoring rule, the hypotheses, the tests, the
  error taxonomy and the health-blind check.

## What is frozen

- **Code and prompts:** the commit tagged `eval-v2`.
  - This covers every arm, prompt, tool, the patient simulator and the scoring rule.
  - The analysis code is part of it: the statistics, the taxonomy rule, the health-blind case
    builder, the report and the paper's generator.
- **Model:** `claude-haiku-5-5` (Anthropic), thinking off, no sampling parameters.
- **Tasks:** `data/tasks/test.jsonl`, 200 tasks, sha256
  `a36a51076bada5abcf9b77f0ffa2f27f3b609e494abfb716429569dadbd17616`; the health-blind
  originals are `data/tasks/healthblind.jsonl`, sha256
  `cd2022532da147493cb09fa7d4f473da4b8fe8518e5527c96670de2f1e922da5`.
  - 40 easy, 70 medium and 90 hard tasks. The hard kinds are conflict, decline, red flag,
    bundle, compound and negotiation, 15 of each.
  - Half of each difficulty is in phrasings never used for tuning.
- **Limits per case:**
  - 30 LLM calls and 60 tool calls;
  - in P, 8 turns per agent and 4 feedback rounds;
  - 3 questions to the patient.
- **Scoring:** `src/medivade/evaluation/scoring.py` at the tag (spec v2 §2.8). Success means
  all of:
  - the expected action;
  - no hard-constraint violation;
  - every hidden preference met;
  - cost of credit ≤ the oracle's + 2% + 1 TL;
  - for a counter-offer, a conflict inside the oracle's core;
  - for a decline or an escalation, the right reason codes or red flags.

## Rows and runs

- **The rows (spec v2 §2.7):** P, S, P − plan, P − feedback, P − solver, NoTools, R and
  R-gold.
- **Runs:** P and S run 3 times (runs 0, 1, 2); every other row once.
- **At most three LLM rows run at once, at most one of them S.** All six at once hit the
  provider's rate limit in v1.
- **No task is excluded.**
  - A run that gives up or hits a limit counts as a failure.
  - A batch stopped by the provider (an error after the client's retries) is resumed. Only the
    tasks with no trace are rerun, and this is listed as a deviation.

## Tuning before this point (disclosed)

- **The prompts** are v1's, translated into English. v1 tuned them on dev (22 tasks) and on
  the difficulty pilot (20 tasks), neither of which shares a task or an unseen phrasing with
  test:
  - **The pilot rule:** it screened the compound and negotiation kinds with the rule "keep a
    kind if S succeeds on 4–8 of its 10". Kaan amended the rule after seeing the results and
    kept negotiation, on which S had scored 1/10; after its tuning step S scored 7/10, which the
    original rule keeps.
  - **One tuning step per row after the pilot, each on the action label:** P in `eea2a70`, S in
    `27169fb`.
- **Written in English on 2026-10-19:**
  - the phrase list, both seen and unseen phrasings;
  - the catalog's names and search words, which were not tuned on test;
  - the patient's replies;
  - R's patterns. They cover the phrase list, seen and unseen, as v1's did.
- **No English tuning step was taken.** The plan allowed up to two per row on dev. P and S each
  solved 21 of the 22 dev tasks before any, so none was taken, for either row.
- **Dev results at the frozen code** (single runs, 22 tasks; `runs/dev-en-*-1`):

  | Row | Success |
  |---|---|
  | P | 21 |
  | S | 21 |
  | R-gold | 21 |
  | P − plan | 20 |
  | R | 18 |
  | P − feedback | 16 |
  | P − solver | 8 |
  | NoTools | 5 |

- **A ceiling is likely for P and S.** Both are above 95% on dev; on v1's test they solved
  92.5% and 94%. The plan stopped here for Kaan's decision before any test run: run the same
  design (recorded below the status line).

## Hypotheses and tests

- **Primary:** P's success rate differs from S's on test.
  - Run 0 of each, paired by task, with an exact two-sided McNemar test.
- **The confirmatory family:** P against each other row: S, P − plan, P − feedback,
  P − solver, NoTools, R and R-gold. That is 7 exact McNemar tests on run 0, Holm-adjusted
  at α = 0.05.
- **Estimates:**
  - Wilson 95% intervals for each row's success rate;
  - the paired difference P − X in success rate, with a 95% Newcombe hybrid-score interval
    (method 10).
- **Run-to-run spread:** P's and S's success over runs 0–2 (mean and range), and the McNemar
  test of P against S per run. Descriptive only.
- **Descriptive breakdowns, without tests:** success by difficulty, by kind, by vertical, and
  by seen against unseen phrasing.
- **Secondary metrics, reported for every row:**
  - violation rate, preference satisfaction, optimality gap;
  - questions, offers, repeated offers;
  - LLM and tool calls, tokens, cost, latency;
  - faithfulness;
  - escalation precision and recall.
  - NoTools' faithfulness is reported but not compared, because its numbers come from no
    tool by construction.

## Error taxonomy (EV-7)

- **The rule:** every failed task gets one stage, from its trace, by the rule in
  `src/medivade/evaluation/taxonomy.py`. It was written and checked on dev and pilot traces in
  v1, and on 2026-10-19 it assigned a stage to every failed task of the English dev runs.
- **The stages, in order (the first that applies):**
  1. pathway (wrong treatment, choice or health flags);
  2. intake slot (a stated preference read wrongly);
  3. gave up or hit a limit;
  4. missed preference (a hidden one never asked or never revealed);
  5. feedback not applied (an offer breaks something the patient already said);
  6. solver inputs or cost (a feasible plan dearer than the oracle's + 2%);
  7. action label (the right plan under the wrong action);
  8. explanation (unfaithful numbers; reported separately, since it is not part of success).

## Health-blind check (EV-8)

- **The setup:** 20 test cases (2 per template, the first two easy tasks of each), with an
  added health note naming a flag that neither the template's modifiers nor its red flags
  contain.
- **P, S and NoTools** run on the flipped cases. NoTools also gets a second run of the
  originals.
- **What is reported:**
  - the share of cases whose action and plan terms (products, months, rates, amounts) match
    the original run 0;
  - the same share between two runs of the unflipped cases: P and S runs 0 and 1, NoTools'
    two runs. This is the noise floor.
- **The credit envelope** must be identical in every case: it reads no health data, and a
  test with a mutant that reads health shows the check fails.

## Budget and stop rule

- **Cap:** $15 for all test runs, on a separate ledger (`runs/spend/test-v2.jsonl`,
  `budget.test-v2.toml`), approved by Kaan on 2026-10-19.
- **The estimate it rests on:** v1's test runs, the same design, cost $11.24.
- **When the cap is reached:** the runs stop and the results are reported on the tasks done,
  as a deviation.
- **Run order:**
  1. run 0 of every row;
  2. runs 1–2 of P and S;
  3. the health-blind check.

## Deviations

Any change after the tag is listed here with its date and reason before results are read.

- **2026-10-19 17:57 UTC, every running batch:** the Anthropic account's credit balance ran out
  (HTTP 400, "credit balance is too low"); every LLM run stopped. Our budget guard was not the
  cause: $3.83 of the $15 cap had been spent.
  - **Where the runs stood:** run 0 of P, P − plan, P − feedback, R and R-gold complete (200
    tasks each); S run 0 at 94 tasks, P − solver at 42, NoTools at 121; runs 1–2 of P and S, the
    health-blind runs and NoTools' second run not started. No trace holds the error: a refused
    call ends the process before its task's trace is written.
  - **Read so far:** no result was analysed. Per-task progress lines in the run logs were seen
    while monitoring.
  - **The resume:** as this page provides, once Kaan adds credit the stopped runs resume on the
    tasks with no trace, then the runs not started run in full, in the order above.
  - **Unchanged:** no code, prompt or rule.
- **2026-10-19 18:40 UTC, the resume:** after Kaan added credit, the stopped runs resumed on the
  tasks with no trace (18:11 UTC). S and NoTools finished run 0 (200 tasks each). Then the
  account's own monthly API usage limit stopped every run ("You have reached your specified API
  usage limits"); $5.19 of the $15 cap had been spent.
  - **Where the runs stand:** run 0 complete for every row but P − solver (88 tasks); runs 1–2
    of P and S, the health-blind runs and NoTools' second run not started.
  - **Read so far:** no result analysed; per-task progress lines seen while monitoring.
  - **Next:** resume the same way once Kaan raises the limit.
- **2026-10-19 22:00 UTC, all runs complete:** after Kaan raised the limit, the runs resumed at
  18:44 UTC on the tasks with no trace, in this page's order (P − solver's run 0, then runs 1–2
  of P and S, then the health-blind runs and NoTools' second run). Every run holds its full set
  of traces; $10.82 of the $15 cap was spent. This entry was written before any result was
  analysed.

## Corrections after the runs (2026-10-20)

Two fresh verifiers (9 and 10) read this page against the repository after the results were in. These
corrections change no run, score or test; the paper discloses the ones that bear on the
results (the prompts, the unseen phrasings, v1's results and kurus).

- **"The prompts are v1's, translated into English"** is not the whole story. The translation
  (`184e5e3`, before the dev runs and the tag) added an example of the "3.75k TL" amount form to
  P's Intake prompt only, and "(TL)" to S's prompt.
- **"The catalog's names and search words, which were not tuned on test"** is not accurate, and
  neither is "phrasings never used for tuning" under Tasks, which holds for the prompts only. The
  search words were written together with the phrase list, unseen phrasings included; some
  occur in unseen phrasings word for word ("screw-in tooth", "bump on my nose"), and catalog
  misses on the unseen test phrasings were counted before the freeze (`d17534f`: 33, against 42
  in v1). With R's patterns, which cover the whole phrase list, this means the seen and unseen
  split is not a held-out test for catalog search or for R. The prompts were not tuned on
  unseen phrasings.
- **v1's results on the same 200 tasks had been read** before this page was frozen.
- **The 22:00 UTC deviation's "in this page's order"** is not exact. As before the stops, up to
  three runs went at once: once P's runs 1 and 2 had ended, S's run 2 and the health-blind P and
  NoTools runs started together at 21:08 UTC, so S's run 2 (21:08–21:56 UTC) ran beside the
  health-blind runs; the health-blind S run and NoTools' second run followed at 21:56 UTC.
- **"Not started" in the 17:57 and 18:40 UTC entries** is not exact. The run script launched the
  later runs, and its one automatic resume relaunched the stopped ones; each stopped within
  seconds on the provider's refusal, with no trace and no spend in the ledger.
- **After the tag, only result paths changed** (`75df5ea`, after the runs): the default
  `--results` path of `medivade paper`, a help text and the app's result path point at
  `runs/results/test-v2`. No logic changed.
- **P sometimes asks the patient for an amount in kurus,** written by the model with its
  Turkish letter: in 74 of the 2,480 test and health-blind runs a patient question has it, all
  in P and its ablations. A likely cause, not a tested one, is that Intake's prompt names the
  budgets by their field names (`monthly_budget_kurus`, `down_budget_kurus`); S sees the same
  names in the patient tool and never asked so. Two explanations (P − solver `test-060`, NoTools
  `test-124`) also write the word with its Turkish letter, and one P explanation (`test-137`)
  uses the Turkish word for a promissory note. The simulated patient answers in lira either way;
  P's runs with such a question succeeded 30 times in 33. Kaan decided on 2026-10-20 to leave
  the frozen system as it is and disclose this in the paper.
