# Pre-registration — Medivade test evaluation

Status: approved by Kaan 2026-10-19 · Binding from the commit tagged `eval-v1`.
`medivade run --split test` refuses to run without this file and that tag.

## What is frozen

- **Code and prompts:** the commit tagged `eval-v1`.
  - This covers every arm, prompt, tool, the patient simulator and the scoring rule.
  - The analysis code comes after the tag: the statistics, the taxonomy rule and the
    health-blind case builder. It is written and tested on dev and pilot results before any
    test result is read, and it implements exactly what this page fixes.
- **Model:** `claude-haiku-5-5` (Anthropic), thinking off, no sampling parameters.
- **Tasks:** `data/tasks/test.jsonl`, 200 tasks, sha256
  `b65114080c57e2b6d0c4a6336046c0747370ac043f46e2fe283ed61af5079175`.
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
- **No task is excluded.**
  - A run that gives up or hits a limit counts as a failure.
  - A batch stopped by the provider (an error after the client's retries) is resumed. Only the
    tasks with no trace are rerun, and this is listed as a deviation.

## Tuning before this point (disclosed)

- **Where tuning happened:** prompts and the harness were tuned on dev (22 tasks) and on the
  difficulty pilot (20 tasks). Neither shares a task or an unseen phrasing with test.
- **The difficulty pilot** (`plan/difficulty-pilot.md`):
  - It screened the compound and negotiation kinds with the rule "keep a kind if S succeeds
    on 4–8 of its 10".
  - Kaan amended the rule after seeing the results and kept negotiation, on which S then
    scored 1/10.
  - After the tuning step below, S scores 7/10, which the original rule would keep.
- **One tuning step per row after the pilot, each on the action label:**
  - P: `eea2a70`, judging the label against preferences learned after Intake;
  - S: `27169fb`, one prompt line.
- **Dev results at the frozen code** (single runs, 22 tasks):

  | Row | Success |
  |---|---|
  | P − plan | 21 |
  | R-gold | 21 |
  | S | 20 |
  | P | 19 |
  | R | 18 |
  | P − feedback | 15 |
  | P − solver | 10 |
  | NoTools | 6 |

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

- **The rule:** every failed task gets one stage, from its trace, by a rule written and
  checked on dev and pilot traces before any test trace is read.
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

- **Cap:** $18 for all test runs, on a separate ledger (`runs/spend/test-v1.jsonl`), approved
  by Kaan.
- **The estimate it rests on:** $11.86 from dev and pilot costs per task and difficulty, plus
  about 50% for unseen phrasings and the hard kinds that rows other than P and S have not
  been costed on.
- **When the cap is reached:** the runs stop and the results are reported on the tasks done,
  as a deviation.
- **Run order:**
  1. run 0 of every row;
  2. runs 1–2 of P and S;
  3. the health-blind check.

## Deviations

Any change after the tag is listed here with its date and reason before results are read.

- **2026-10-19, row R, run 0:** R crashed at test-009 and its batch stopped; no result had been
  read. Its lexicon put a rhythm and a technique into a medicine request, and R read
  pathway_build's refusal as a pathway.
  - **The fix (`4ad1e41`):** a tool error R cannot handle now ends the case as gave_up, a
    failure as this page already counts it.
  - **The rerun:** R's run 0 runs again in full from that commit. R is deterministic and
    calls no model.
  - **Unchanged:** no other row, prompt or rule.
- **2026-10-19, run 0 of P, P − plan and P − feedback:** the provider's rate limit stopped
  their batches after 8–11 tasks (HTTP 429: 500,000 input tokens a minute, with all six LLM
  rows in parallel). No result had been read.
  - **The resume:** as this page provides, the batches resume and only tasks with no trace run
    again. At most three rows run at once, at most one of them S.
  - **Unchanged:** no code, prompt or rule.
- **2026-10-19, the health-blind runs:** they ran from commit `43a2da1`, where
  `--split healthblind` exists (analysis tooling added after the tag, as this page allows).
  - A diff of every arm, tool, solver, rule and scoring path against `eval-v1` shows only R's
    fix, and R is not part of this check.
  - This entry was written after the results were read; the setup was fixed at 03:20, before
    any result was read.
