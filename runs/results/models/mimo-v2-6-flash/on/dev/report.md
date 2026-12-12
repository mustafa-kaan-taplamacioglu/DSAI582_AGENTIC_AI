## Success (run 0)

| Row | Success (95% CI) | P - row (95% CI) | McNemar p | Holm p |
|---|---|---|---|---|
| P | 17/22 (77%; 57%-90%) | - | - | - |
| P-plan | 20/22 (91%; 72%-97%) | -13.6% (-32.7%, +4.3%) | 0.2500 | 1.0000 |
| P-feedback | 14/22 (64%; 43%-80%) | +13.6% (-3.4%, +30.1%) | 0.2500 | 1.0000 |
| P-solver | 4/22 (18%; 7%-39%) | +59.1% (+31.8%, +74.8%) | 0.0002 | 0.0015 |
| S | 19/22 (86%; 67%-95%) | -9.1% (-33.3%, +16.5%) | 0.7266 | 1.0000 |
| NoTools | 3/22 (14%; 5%-33%) | +63.6% (+35.9%, +78.6%) | 0.0001 | 0.0009 |
| R | 18/22 (82%; 61%-93%) | -4.5% (-23.1%, +14.0%) | 1.0000 | 1.0000 |
| R-gold | 21/22 (95%; 78%-99%) | -18.2% (-39.7%, +4.4%) | 0.2188 | 1.0000 |

## Success by difficulty (run 0)

| Row | easy | hard | medium |
|---|---|---|---|
| P | 7/7 | 5/8 | 5/7 |
| P-plan | 7/7 | 6/8 | 7/7 |
| P-feedback | 7/7 | 3/8 | 4/7 |
| P-solver | 2/7 | 2/8 | 0/7 |
| S | 6/7 | 7/8 | 6/7 |
| NoTools | 0/7 | 3/8 | 0/7 |
| R | 7/7 | 5/8 | 6/7 |
| R-gold | 7/7 | 7/8 | 7/7 |

## Success by kind (run 0)

| Row | ask | bundle | compound | conflict | decline | modifier | negotiation | plain | red_flag |
|---|---|---|---|---|---|---|---|---|---|
| P | 1/3 | 0/1 | 1/1 | 1/2 | 2/2 | 4/4 | 0/1 | 7/7 | 1/1 |
| P-plan | 3/3 | 0/1 | 1/1 | 2/2 | 2/2 | 4/4 | 0/1 | 7/7 | 1/1 |
| P-feedback | 0/3 | 0/1 | 0/1 | 0/2 | 2/2 | 4/4 | 0/1 | 7/7 | 1/1 |
| P-solver | 0/3 | 0/1 | 0/1 | 0/2 | 1/2 | 0/4 | 0/1 | 2/7 | 1/1 |
| S | 3/3 | 1/1 | 0/1 | 2/2 | 2/2 | 3/4 | 1/1 | 6/7 | 1/1 |
| NoTools | 0/3 | 0/1 | 0/1 | 0/2 | 2/2 | 0/4 | 0/1 | 0/7 | 1/1 |
| R | 2/3 | 0/1 | 0/1 | 2/2 | 2/2 | 4/4 | 0/1 | 7/7 | 1/1 |
| R-gold | 3/3 | 1/1 | 0/1 | 2/2 | 2/2 | 4/4 | 1/1 | 7/7 | 1/1 |

## Success by phrasing (run 0)

| Row | seen |
|---|---|
| P | 17/22 |
| P-plan | 20/22 |
| P-feedback | 14/22 |
| P-solver | 4/22 |
| S | 19/22 |
| NoTools | 3/22 |
| R | 18/22 |
| R-gold | 21/22 |

## Success by vertical (run 0)

| Row | aesthetic | dental | medicines | physiotherapy | psychology |
|---|---|---|---|---|---|
| P | 3/4 | 4/6 | 3/4 | 4/4 | 3/4 |
| P-plan | 4/4 | 4/6 | 4/4 | 4/4 | 4/4 |
| P-feedback | 3/4 | 3/6 | 3/4 | 3/4 | 2/4 |
| P-solver | 1/4 | 0/6 | 2/4 | 1/4 | 0/4 |
| S | 4/4 | 5/6 | 4/4 | 3/4 | 3/4 |
| NoTools | 1/4 | 0/6 | 1/4 | 0/4 | 1/4 |
| R | 3/4 | 3/6 | 4/4 | 4/4 | 4/4 |
| R-gold | 4/4 | 5/6 | 4/4 | 4/4 | 4/4 |

## Failures by stage (run 0)

| Row | pathway | intake_slot | gave_up | missed_preference | feedback_not_applied | plan_or_cost | action_label |
|---|---|---|---|---|---|---|---|
| P | 0 | 0 | 2 | 1 | 2 | 0 | 0 |
| P-plan | 0 | 0 | 1 | 0 | 1 | 0 | 0 |
| P-feedback | 0 | 1 | 3 | 2 | 2 | 0 | 0 |
| P-solver | 0 | 0 | 12 | 0 | 4 | 2 | 0 |
| S | 1 | 0 | 1 | 0 | 0 | 0 | 1 |
| NoTools | 12 | 0 | 0 | 0 | 3 | 4 | 0 |
| R | 1 | 0 | 0 | 0 | 3 | 0 | 0 |
| R-gold | 0 | 0 | 0 | 0 | 1 | 0 | 0 |

## Secondary metrics (run 0)

| Row | Violations | Preferences met | Gap (TL) | Faithful | Esc. prec. | Esc. recall | Questions | LLM calls | Tool calls | Cost ($) |
|---|---|---|---|---|---|---|---|---|---|---|
| P | 0.11 | 0.94 | -400.25 | 0.95 | 0.33 | 1.00 | 0.64 | 13.1 | 12.2 | 0.02 |
| P-plan | 0.00 | 0.99 | -372.45 | 0.95 | 1.00 | 1.00 | 1.00 | 12.9 | 11.5 | 0.02 |
| P-feedback | 0.16 | 0.90 | -4733.51 | 0.95 | 0.25 | 1.00 | 0.32 | 10.0 | 8.5 | 0.01 |
| P-solver | 0.26 | 0.81 | -6058.52 | 1.00 | 0.20 | 1.00 | 1.32 | 16.0 | 15.7 | 0.03 |
| S | 0.05 | 1.00 | -530.31 | 0.81 | 1.00 | 1.00 | 0.50 | 8.7 | 10.5 | 0.01 |
| NoTools | 1.00 | 0.81 | 897524.56 | 0.18 | 0.50 | 1.00 | 0.00 | 1.9 | 1.0 | 0.03 |
| R | 0.05 | 0.95 | 1524.40 | 1.00 | 1.00 | 1.00 | 0.82 | 0.0 | 8.1 | 0.00 |
| R-gold | 0.00 | 0.99 | 1882.51 | 1.00 | 1.00 | 1.00 | 0.00 | 0.0 | 6.1 | 0.00 |

## Feedback loop and graphs (run 0; descriptive, not in prereg.md)

Tasks and successes by the rounds they used (0-4); revisions and unanswered signals by trigger (infeasible, violations, rejected); rounds the graph started with no signal; distinct emitted graphs.

| Row | Tasks by rounds | Successes by rounds | Revisions | Unanswered | Unprompted | Graphs |
|---|---|---|---|---|---|---|
| P | 3/13/2/0/4 | 3/12/2/0/0 | 2/0/12 | 2/0/2 | 0 | 19 |
| P-plan | 4/14/2/0/2 | 3/14/2/0/1 | 3/0/5 | 0/0/1 | 0 | fixed |
| P-feedback | 4/18/0/0/0 | 3/11/0/0/0 | 0/0/0 | 2/0/3 | 0 | 22 |
| P-solver | 4/3/9/1/5 | 2/0/1/0/1 | 0/12/14 | 0/4/3 | 0 | 19 |

## P and S over runs

| Run | P | S | McNemar p |
|---|---|---|---|
| 0 | 77.3% | 86.4% | 0.7266 |
