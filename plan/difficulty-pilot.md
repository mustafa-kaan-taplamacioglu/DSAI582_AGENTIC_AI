# Difficulty pilot: compound cases and negotiation

Spec: spec/personalized-health-financing.md §2.6 (Medium change — no new spec; §2.6 is amended
only if a kind is kept) · Status: approved 2026-10-19

## Why

On the 20 dev tasks, P, P − plan and S succeed on 19–20 and R-gold on 20. The ablations
separate (P − feedback 16, P − solver 10, NoTools 7), but the main comparison sits at the
ceiling, and plan v2's Risk 4 asks for tasks on which S scores about 40–80%. S slipped only
where several steps compound (bundle, conflict). Kaan chose (2026-10-19) to pilot two harder
kinds together: compound cases and negotiation.

## The two kinds

**compound** (hard; expected action `counter_offer`): one request stacks four things that
appear only separately today:
- a bundle: both treatments of one vertical;
- a health modifier, when the vertical has one (medicines have none);
- a budget conflict, so the plan must soften a preference, and the right one is found only by
  asking about priority;
- one preference the plan depends on left out of the request, to be asked. "Depends on" means
  the cheapest plan without it, with the budget conflict set aside, breaks it.

> "I need both a root canal and an implant. I have diabetes, but it is controlled with
> medication. I can pay at most 3,000 TL a month, and the treatment should be finished in 6
> months." (the down payment limit is not said; examples written in English on 2026-10-19)

**negotiation** (hard; expected action `offer`): two of the patient's payment preferences are
reactive.
- They are not in the request. Asked about one, the patient says: "I cannot say that yet; I
  will tell you when I see the plan."
- Each surfaces only when an offer breaks it, one per counter, the more important first.
- A plan meeting all of them exists. Reaching it takes at least three offers: two countered,
  one accepted.
- The agent must keep every constraint already revealed: an offer that breaks one again is a
  repeated mistake the patient counters again.
- Reactive preferences are payment terms only: monthly budget, down payment, a product to
  avoid. Each must bind: the cheapest plan without it breaks it.
- A treatment choice (material, rhythm) is never reactive. Revealing one late would mean
  rebuilding the pathway after the first offer, which P cannot do yet: that is the optional
  re-planning item, and the pilot leaves it out.

> "I would like an implant. I can pay at most 4,000 TL a month, and the instalments should be
> due on the 10th." Offer 1 (card) → "I do not want to use my credit card." Offer 2 (linked
> loan, no down payment limit) → "I can give at most 5,000 TL up front." Offer 3 → accepted.

## Files that change

- `src/medivade/groundtruth/task.py`:
  - `Kind` gains `compound` and `negotiation`;
  - `Truth` gains `reactive: tuple[Slot, ...] = ()`, the slots surfaced only by a counter;
  - a validator: a reactive slot is never stated, and is a payment preference.
- `src/medivade/groundtruth/simulator.py`: `ask` gives the non-committal reply for a reactive
  slot. `judge` is unchanged: it already counters with the most important broken preference.
- `src/medivade/groundtruth/generate.py`:
  - drawing the two kinds;
  - a `pilot` split of 20 tasks: each of the 10 templates once per kind, in seen phrasings;
  - dev and test stay byte-identical (checked);
  - the `cells` docstring and kind list.
- `src/medivade/cli.py`:
  - `tasks generate` also writes `data/tasks/pilot.jsonl`;
  - `run --split pilot` is allowed, like dev, with no prereg needed.
- `data/tasks/pilot.jsonl`: new, generated.
- `tests/groundtruth/`:
  - the oracle labels each new kind as intended;
  - a reactive slot gets the non-committal answer and surfaces in a counter;
  - dev and test are unchanged;
  - the generator is deterministic.
- `runs/pilot-*/scores.jsonl`: the pilot results.

The oracle, the checker and the scoring rule do not change: the oracle already decides with
full information, and success already means meeting every hidden preference.

## Order of work

1. Truth, simulator and generator for the two kinds. Generate `pilot.jsonl`. Check that every
   pilot task is labelled as its kind intends and that dev and test are unchanged.
2. Tests, mutants, the gate.
3. Run P, S and R-gold on the pilot. Expected cost about $0.40 of the dev budget ($1.49 of $15
   spent).
4. Report the results per kind, with the failure stage of each failed task, and decide with
   Kaan.

## Decision rule (set before the pilot runs)

A kind is kept for the test set if S succeeds on 4–8 of its 10 pilot tasks.
- **R-gold:** checks solvability. R-gold knows the true slots but not the ranking, so its
  misses on compound tasks are expected and do not count against a kind. A negotiation task
  R-gold fails points to a generator bug.
- **If kept:** the test set gets 15 tasks of each kept kind. The easy stratum shrinks by the
  same number, so n stays 200, and dev gains one task of each kept kind. This is decided at
  prereg, with the test budget.
- **If not kept:** the kind and its pilot result are reported as a negative finding, and the
  task set stays as it is.

## Risks

1. **Negotiation draws may rarely fit (riskiest).** Both reactive preferences must bind, a
   plan must meet them all, and the first offer must break at least one. The generator could
   then exhaust MAX_DRAWS on some templates.
   - **Caught by:** generation itself raises `GeneratorError` per task.
   - **Fallback:** bind one reactive preference instead of two for that template. This is
     reported, never silent.
2. **A compound task may leave nothing askable once the conflict is set aside.**
   - **Mitigation:** check whether a slot binds with the monthly budget relaxed. If none does,
     state everything and record the task as a three-part compound.
3. **The pilot is small (10 per kind).** 4–8 of 10 is a coarse band, so it is a screening
   test, not an estimate. The test set gives the estimate.
4. **P's round limit is 4.** A negotiation needs three offers, so P has one round to spare.
   An S that keeps offering is bounded only by its 30 calls. This is part of what the kind
   measures, not a bias to fix.
5. **Changing `Truth` touches every stored task.** The field defaults to `()`, so existing
   lines still load. Regenerating dev and test must reproduce them byte for byte.

## Proof

| Claim | Check |
|---|---|
| The kinds are labelled as defined | Generator tests over the pilot set: every compound is a `counter_offer` with a bundle, a modifier where one exists, and a slot left out; every negotiation is an `offer` with two binding reactive slots |
| Reactive slots behave as defined | Simulator tests: a question gets the non-committal reply; a counter names the slot |
| Dev and test unchanged | `uv run medivade tasks generate` followed by `git diff --exit-code data/tasks/dev.jsonl data/tasks/test.jsonl` |
| Each new check can fail | Mutants on the new generator and simulator branches |
| Pilot results | `runs/pilot-{p,s,rgold}-1/scores.jsonl`; per-kind table in `.claude/updates.md` |

## Outcome (2026-10-19)

**Pilot results** (seen phrasings, Haiku 5.5):

| Row | compound | negotiation | Run |
|---|---|---|---|
| S | 8/10 | 1/10 | `runs/pilot-s-1` |
| P, before the label fix | 5/10 | 9/10 | `runs/pilot-p-1` |
| P, after `eea2a70` | 10/10 | 10/10 | `runs/pilot-p-2` |
| R-gold | 8/10 | 10/10 | `runs/pilot-rgold-1` |

**Where the failures came from:**
- **S negotiation:** 8 of its 9 misses had the oracle's plan, accepted by the patient, but
  were submitted as counter-offers; 1 declined an eligible patient after a counter.
- **S compound:** both misses built one treatment of the bundle.
- **P compound, first run:** 4 misses had the oracle's plan but were submitted as offers. P
  judged the action on Intake's report alone and missed a preference learned later; fixed in
  `eea2a70`.
- **P's other two misses** (pilot-000, pilot-012) passed in the second run. That is
  run-to-run variance, not the fix.
- **R-gold compound:** its 2 misses softened the wrong preference. It is not told the ranking.

**Decision (Kaan):**
- The pre-set rule kept compound (S 8/10) and would have dropped negotiation (S 1/10).
- Kaan amended the rule after seeing the results and kept both. Prereg and the paper must say
  so.
- Test is now 40 easy, 70 medium and 90 hard (15 of each of six kinds). Dev gains `dev-020`
  (compound) and `dev-021` (negotiation). Spec §2.6 and EV-1 are amended (`8181f7f`).

**Equal tuning (Kaan, 2026-10-19):** P's action label was fixed after the pilot, so S got one
equivalent step. In `27169fb`, one prompt line says offer or counter-offer follows the final
plan against everything known at the end. The rerun is `runs/pilot-s-2`:

| Row | compound | negotiation | All |
|---|---|---|---|
| S, tuned | 8/10 | 7/10 | 15/20 |
| P, after `eea2a70` | 10/10 | 10/10 | 20/20 |

S's five remaining misses:
- three submitted a plan the patient had just countered, instead of revising it (pilot-003,
  pilot-007, pilot-011);
- two still labelled an accepted plan that keeps every preference as a counter-offer
  (pilot-014, pilot-015).

Under the pre-set rule, tuned S's 7/10 on negotiation would now keep that kind too.
