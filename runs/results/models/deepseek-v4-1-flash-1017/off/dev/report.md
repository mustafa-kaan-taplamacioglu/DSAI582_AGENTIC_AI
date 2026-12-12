## Success (run 0)

| Row | Success (95% CI) | P - row (95% CI) | McNemar p | Holm p |
|---|---|---|---|---|
| P | 20/22 (91%; 72%-97%) | - | - | - |
| P-plan | 18/22 (82%; 61%-93%) | +9.1% (-7.6%, +27.3%) | 0.5000 | 1.0000 |
| P-feedback | 14/22 (64%; 43%-80%) | +27.3% (+5.6%, +47.3%) | 0.0312 | 0.1562 |
| P-solver | 8/22 (36%; 20%-57%) | +54.5% (+27.7%, +72.0%) | 0.0005 | 0.0029 |
| S | 20/22 (91%; 72%-97%) | +0.0% (-18.7%, +18.7%) | 1.0000 | 1.0000 |
| NoTools | 6/22 (27%; 13%-48%) | +63.6% (+35.8%, +79.1%) | 0.0001 | 0.0009 |
| R | 18/22 (82%; 61%-93%) | +9.1% (-7.6%, +27.3%) | 0.5000 | 1.0000 |
| R-gold | 21/22 (95%; 78%-99%) | -4.5% (-22.5%, +11.9%) | 1.0000 | 1.0000 |

## Success by difficulty (run 0)

| Row | easy | hard | medium |
|---|---|---|---|
| P | 7/7 | 6/8 | 7/7 |
| P-plan | 7/7 | 5/8 | 6/7 |
| P-feedback | 7/7 | 2/8 | 5/7 |
| P-solver | 4/7 | 3/8 | 1/7 |
| S | 6/7 | 7/8 | 7/7 |
| NoTools | 3/7 | 3/8 | 0/7 |
| R | 7/7 | 5/8 | 6/7 |
| R-gold | 7/7 | 7/8 | 7/7 |

## Success by kind (run 0)

| Row | ask | bundle | compound | conflict | decline | modifier | negotiation | plain | red_flag |
|---|---|---|---|---|---|---|---|---|---|
| P | 3/3 | 1/1 | 0/1 | 2/2 | 2/2 | 4/4 | 0/1 | 7/7 | 1/1 |
| P-plan | 3/3 | 0/1 | 0/1 | 2/2 | 2/2 | 3/4 | 0/1 | 7/7 | 1/1 |
| P-feedback | 1/3 | 0/1 | 0/1 | 0/2 | 1/2 | 4/4 | 0/1 | 7/7 | 1/1 |
| P-solver | 1/3 | 0/1 | 0/1 | 0/2 | 2/2 | 0/4 | 0/1 | 4/7 | 1/1 |
| S | 3/3 | 1/1 | 1/1 | 2/2 | 2/2 | 4/4 | 0/1 | 6/7 | 1/1 |
| NoTools | 0/3 | 0/1 | 0/1 | 0/2 | 2/2 | 0/4 | 0/1 | 3/7 | 1/1 |
| R | 2/3 | 0/1 | 0/1 | 2/2 | 2/2 | 4/4 | 0/1 | 7/7 | 1/1 |
| R-gold | 3/3 | 1/1 | 0/1 | 2/2 | 2/2 | 4/4 | 1/1 | 7/7 | 1/1 |

## Success by phrasing (run 0)

| Row | seen |
|---|---|
| P | 20/22 |
| P-plan | 18/22 |
| P-feedback | 14/22 |
| P-solver | 8/22 |
| S | 20/22 |
| NoTools | 6/22 |
| R | 18/22 |
| R-gold | 21/22 |

## Success by vertical (run 0)

| Row | aesthetic | dental | medicines | physiotherapy | psychology |
|---|---|---|---|---|---|
| P | 4/4 | 4/6 | 4/4 | 4/4 | 4/4 |
| P-plan | 3/4 | 3/6 | 4/4 | 4/4 | 4/4 |
| P-feedback | 3/4 | 3/6 | 3/4 | 3/4 | 2/4 |
| P-solver | 1/4 | 0/6 | 4/4 | 1/4 | 2/4 |
| S | 4/4 | 5/6 | 4/4 | 4/4 | 3/4 |
| NoTools | 1/4 | 0/6 | 3/4 | 1/4 | 1/4 |
| R | 3/4 | 3/6 | 4/4 | 4/4 | 4/4 |
| R-gold | 4/4 | 5/6 | 4/4 | 4/4 | 4/4 |

## Failures by stage (run 0)

| Row | pathway | intake_slot | gave_up | missed_preference | feedback_not_applied | plan_or_cost | action_label |
|---|---|---|---|---|---|---|---|
| P | 0 | 0 | 1 | 1 | 0 | 0 | 0 |
| P-plan | 0 | 0 | 3 | 0 | 1 | 0 | 0 |
| P-feedback | 0 | 0 | 4 | 0 | 4 | 0 | 0 |
| P-solver | 0 | 0 | 6 | 0 | 2 | 6 | 0 |
| S | 0 | 0 | 0 | 0 | 0 | 0 | 2 |
| NoTools | 1 | 0 | 0 | 3 | 8 | 4 | 0 |
| R | 1 | 0 | 0 | 0 | 3 | 0 | 0 |
| R-gold | 0 | 0 | 0 | 0 | 1 | 0 | 0 |

## Secondary metrics (run 0)

| Row | Violations | Preferences met | Gap (TL) | Faithful | Esc. prec. | Esc. recall | Questions | LLM calls | Tool calls | Cost ($) |
|---|---|---|---|---|---|---|---|---|---|---|
| P | 0.00 | 0.97 | -372.45 | 1.00 | 1.00 | 1.00 | 0.68 | 11.5 | 10.7 | 0.03 |
| P-plan | 0.00 | 0.98 | -419.01 | 1.00 | 1.00 | 1.00 | 0.95 | 12.5 | 11.4 | 0.03 |
| P-feedback | 0.16 | 0.92 | -4695.69 | 0.95 | 0.25 | 1.00 | 0.14 | 8.8 | 8.0 | 0.03 |
| P-solver | 0.00 | 0.96 | 4204.92 | 1.00 | 1.00 | 1.00 | 0.73 | 14.0 | 14.1 | 0.06 |
| S | 0.00 | 1.00 | 0.00 | 1.00 | 1.00 | 1.00 | 0.73 | 8.9 | 9.4 | 0.02 |
| NoTools | 0.53 | 0.86 | -6151.99 | 0.14 | 1.00 | 1.00 | 0.00 | 1.3 | 1.0 | 0.04 |
| R | 0.05 | 0.95 | 1524.40 | 1.00 | 1.00 | 1.00 | 0.82 | 0.0 | 8.1 | 0.00 |
| R-gold | 0.00 | 0.99 | 1882.51 | 1.00 | 1.00 | 1.00 | 0.00 | 0.0 | 6.1 | 0.00 |

## Feedback loop and graphs (run 0; descriptive, not in prereg.md)

Tasks and successes by the rounds they used (0-4); revisions and unanswered signals by trigger (infeasible, violations, rejected); rounds the graph started with no signal; distinct emitted graphs.

| Row | Tasks by rounds | Successes by rounds | Revisions | Unanswered | Unprompted | Graphs |
|---|---|---|---|---|---|---|
| P | 3/16/3/0/0 | 3/15/2/0/0 | 0/0/3 | 0/0/0 | 0 | 15 |
| P-plan | 4/15/1/1/1 | 3/14/1/0/0 | 0/0/6 | 0/0/1 | 0 | fixed |
| P-feedback | 3/19/0/0/0 | 2/12/0/0/0 | 0/0/0 | 3/0/4 | 0 | 19 |
| P-solver | 3/8/6/3/2 | 3/3/2/0/0 | 1/6/11 | 0/0/1 | 0 | 18 |

## P and S over runs

| Run | P | S | McNemar p |
|---|---|---|---|
| 0 | 90.9% | 90.9% | 1.0000 |
