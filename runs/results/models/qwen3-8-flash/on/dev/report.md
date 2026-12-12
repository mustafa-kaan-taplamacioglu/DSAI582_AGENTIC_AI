## Success (run 0)

| Row | Success (95% CI) | P - row (95% CI) | McNemar p | Holm p |
|---|---|---|---|---|
| P | 18/22 (82%; 61%-93%) | - | - | - |
| P-plan | 21/22 (95%; 78%-99%) | -13.6% (-34.7%, +7.7%) | 0.3750 | 1.0000 |
| P-feedback | 16/22 (73%; 52%-87%) | +9.1% (-14.4%, +31.6%) | 0.6875 | 1.0000 |
| P-solver | 4/22 (18%; 7%-39%) | +63.6% (+35.9%, +78.5%) | 0.0001 | 0.0009 |
| S | 20/22 (91%; 72%-97%) | -9.1% (-31.4%, +13.9%) | 0.6875 | 1.0000 |
| NoTools | 4/22 (18%; 7%-39%) | +63.6% (+35.9%, +78.5%) | 0.0001 | 0.0009 |
| R | 18/22 (82%; 61%-93%) | +0.0% (-23.1%, +23.1%) | 1.0000 | 1.0000 |
| R-gold | 21/22 (95%; 78%-99%) | -13.6% (-34.7%, +7.7%) | 0.3750 | 1.0000 |

## Success by difficulty (run 0)

| Row | easy | hard | medium |
|---|---|---|---|
| P | 6/7 | 7/8 | 5/7 |
| P-plan | 6/7 | 8/8 | 7/7 |
| P-feedback | 7/7 | 3/8 | 6/7 |
| P-solver | 1/7 | 3/8 | 0/7 |
| S | 7/7 | 7/8 | 6/7 |
| NoTools | 1/7 | 3/8 | 0/7 |
| R | 7/7 | 5/8 | 6/7 |
| R-gold | 7/7 | 7/8 | 7/7 |

## Success by kind (run 0)

| Row | ask | bundle | compound | conflict | decline | modifier | negotiation | plain | red_flag |
|---|---|---|---|---|---|---|---|---|---|
| P | 2/3 | 1/1 | 1/1 | 1/2 | 2/2 | 3/4 | 1/1 | 6/7 | 1/1 |
| P-plan | 3/3 | 1/1 | 1/1 | 2/2 | 2/2 | 4/4 | 1/1 | 6/7 | 1/1 |
| P-feedback | 2/3 | 0/1 | 0/1 | 0/2 | 2/2 | 4/4 | 0/1 | 7/7 | 1/1 |
| P-solver | 0/3 | 0/1 | 0/1 | 0/2 | 2/2 | 0/4 | 0/1 | 1/7 | 1/1 |
| S | 2/3 | 1/1 | 1/1 | 2/2 | 2/2 | 4/4 | 0/1 | 7/7 | 1/1 |
| NoTools | 0/3 | 0/1 | 0/1 | 0/2 | 2/2 | 0/4 | 0/1 | 1/7 | 1/1 |
| R | 2/3 | 0/1 | 0/1 | 2/2 | 2/2 | 4/4 | 0/1 | 7/7 | 1/1 |
| R-gold | 3/3 | 1/1 | 0/1 | 2/2 | 2/2 | 4/4 | 1/1 | 7/7 | 1/1 |

## Success by phrasing (run 0)

| Row | seen |
|---|---|
| P | 18/22 |
| P-plan | 21/22 |
| P-feedback | 16/22 |
| P-solver | 4/22 |
| S | 20/22 |
| NoTools | 4/22 |
| R | 18/22 |
| R-gold | 21/22 |

## Success by vertical (run 0)

| Row | aesthetic | dental | medicines | physiotherapy | psychology |
|---|---|---|---|---|---|
| P | 3/4 | 5/6 | 3/4 | 4/4 | 3/4 |
| P-plan | 4/4 | 6/6 | 4/4 | 3/4 | 4/4 |
| P-feedback | 3/4 | 3/6 | 4/4 | 3/4 | 3/4 |
| P-solver | 1/4 | 0/6 | 2/4 | 0/4 | 1/4 |
| S | 4/4 | 5/6 | 4/4 | 4/4 | 3/4 |
| NoTools | 1/4 | 0/6 | 2/4 | 0/4 | 1/4 |
| R | 3/4 | 3/6 | 4/4 | 4/4 | 4/4 |
| R-gold | 4/4 | 5/6 | 4/4 | 4/4 | 4/4 |

## Failures by stage (run 0)

| Row | pathway | intake_slot | gave_up | missed_preference | feedback_not_applied | plan_or_cost | action_label |
|---|---|---|---|---|---|---|---|
| P | 0 | 0 | 2 | 1 | 0 | 0 | 1 |
| P-plan | 0 | 0 | 0 | 0 | 0 | 1 | 0 |
| P-feedback | 0 | 0 | 4 | 0 | 2 | 0 | 0 |
| P-solver | 0 | 0 | 18 | 0 | 0 | 0 | 0 |
| S | 0 | 0 | 0 | 0 | 0 | 1 | 1 |
| NoTools | 4 | 0 | 0 | 2 | 5 | 7 | 0 |
| R | 1 | 0 | 0 | 0 | 3 | 0 | 0 |
| R-gold | 0 | 0 | 0 | 0 | 1 | 0 | 0 |

## Secondary metrics (run 0)

| Row | Violations | Preferences met | Gap (TL) | Faithful | Esc. prec. | Esc. recall | Questions | LLM calls | Tool calls | Cost ($) |
|---|---|---|---|---|---|---|---|---|---|---|
| P | 0.00 | 0.99 | -5.89 | 1.00 | 1.00 | 1.00 | 0.82 | 13.0 | 11.2 | 0.09 |
| P-plan | 0.00 | 1.00 | 187.63 | 1.00 | 1.00 | 1.00 | 0.91 | 14.3 | 13.1 | 0.10 |
| P-feedback | 0.21 | 0.95 | -4308.45 | 0.95 | 0.20 | 1.00 | 0.36 | 10.5 | 8.0 | 0.07 |
| P-solver | 0.00 | 1.00 | 0.00 | 1.00 | 1.00 | 1.00 | 0.86 | 11.5 | 9.8 | 0.09 |
| S | 0.00 | 1.00 | 507.04 | 0.77 | 1.00 | 1.00 | 0.36 | 10.1 | 11.5 | 0.09 |
| NoTools | 0.89 | 0.83 | 1273.51 | 0.05 | 1.00 | 1.00 | 0.00 | 2.0 | 1.0 | 0.07 |
| R | 0.05 | 0.95 | 1524.40 | 1.00 | 1.00 | 1.00 | 0.82 | 0.0 | 8.1 | 0.00 |
| R-gold | 0.00 | 0.99 | 1882.51 | 1.00 | 1.00 | 1.00 | 0.00 | 0.0 | 6.1 | 0.00 |

## Feedback loop and graphs (run 0; descriptive, not in prereg.md)

Tasks and successes by the rounds they used (0-4); revisions and unanswered signals by trigger (infeasible, violations, rejected); rounds the graph started with no signal; distinct emitted graphs.

| Row | Tasks by rounds | Successes by rounds | Revisions | Unanswered | Unprompted | Graphs |
|---|---|---|---|---|---|---|
| P | 4/17/0/0/1 | 3/14/0/0/1 | 0/0/3 | 0/0/0 | 0 | 16 |
| P-plan | 3/15/2/1/1 | 3/14/2/1/1 | 0/0/7 | 0/0/0 | 0 | fixed |
| P-feedback | 3/19/0/0/0 | 3/13/0/0/0 | 0/0/0 | 4/0/2 | 0 | 20 |
| P-solver | 5/17/0/0/0 | 3/1/0/0/0 | 0/0/0 | 0/0/0 | 0 | 19 |

## P and S over runs

| Run | P | S | McNemar p |
|---|---|---|---|
| 0 | 81.8% | 90.9% | 0.6875 |
