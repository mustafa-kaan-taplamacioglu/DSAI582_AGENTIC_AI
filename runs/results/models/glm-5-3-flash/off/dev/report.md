## Success (run 0)

| Row | Success (95% CI) | P - row (95% CI) | McNemar p | Holm p |
|---|---|---|---|---|
| P | 22/22 (100%; 85%-100%) | - | - | - |
| P-plan | 21/22 (95%; 78%-99%) | +4.5% (-10.8%, +21.8%) | 1.0000 | 1.0000 |
| P-feedback | 14/22 (64%; 43%-80%) | +36.4% (+14.1%, +57.0%) | 0.0078 | 0.0391 |
| P-solver | 11/22 (50%; 31%-69%) | +50.0% (+25.7%, +69.3%) | 0.0010 | 0.0059 |
| S | 19/22 (86%; 67%-95%) | +13.6% (-3.7%, +33.3%) | 0.2500 | 0.7500 |
| NoTools | 3/22 (14%; 5%-33%) | +86.4% (+61.7%, +95.3%) | 0.0000 | 0.0000 |
| R | 18/22 (82%; 61%-93%) | +18.2% (-0.2%, +38.5%) | 0.1250 | 0.5000 |
| R-gold | 21/22 (95%; 78%-99%) | +4.5% (-10.8%, +21.8%) | 1.0000 | 1.0000 |

## Success by difficulty (run 0)

| Row | easy | hard | medium |
|---|---|---|---|
| P | 7/7 | 8/8 | 7/7 |
| P-plan | 7/7 | 8/8 | 6/7 |
| P-feedback | 6/7 | 3/8 | 5/7 |
| P-solver | 3/7 | 5/8 | 3/7 |
| S | 6/7 | 6/8 | 7/7 |
| NoTools | 0/7 | 3/8 | 0/7 |
| R | 7/7 | 5/8 | 6/7 |
| R-gold | 7/7 | 7/8 | 7/7 |

## Success by kind (run 0)

| Row | ask | bundle | compound | conflict | decline | modifier | negotiation | plain | red_flag |
|---|---|---|---|---|---|---|---|---|---|
| P | 3/3 | 1/1 | 1/1 | 2/2 | 2/2 | 4/4 | 1/1 | 7/7 | 1/1 |
| P-plan | 2/3 | 1/1 | 1/1 | 2/2 | 2/2 | 4/4 | 1/1 | 7/7 | 1/1 |
| P-feedback | 2/3 | 1/1 | 0/1 | 0/2 | 1/2 | 3/4 | 0/1 | 6/7 | 1/1 |
| P-solver | 1/3 | 0/1 | 0/1 | 2/2 | 2/2 | 2/4 | 0/1 | 3/7 | 1/1 |
| S | 3/3 | 1/1 | 1/1 | 1/2 | 2/2 | 4/4 | 0/1 | 6/7 | 1/1 |
| NoTools | 0/3 | 0/1 | 0/1 | 0/2 | 2/2 | 0/4 | 0/1 | 0/7 | 1/1 |
| R | 2/3 | 0/1 | 0/1 | 2/2 | 2/2 | 4/4 | 0/1 | 7/7 | 1/1 |
| R-gold | 3/3 | 1/1 | 0/1 | 2/2 | 2/2 | 4/4 | 1/1 | 7/7 | 1/1 |

## Success by phrasing (run 0)

| Row | seen |
|---|---|
| P | 22/22 |
| P-plan | 21/22 |
| P-feedback | 14/22 |
| P-solver | 11/22 |
| S | 19/22 |
| NoTools | 3/22 |
| R | 18/22 |
| R-gold | 21/22 |

## Success by vertical (run 0)

| Row | aesthetic | dental | medicines | physiotherapy | psychology |
|---|---|---|---|---|---|
| P | 4/4 | 6/6 | 4/4 | 4/4 | 4/4 |
| P-plan | 4/4 | 6/6 | 4/4 | 4/4 | 3/4 |
| P-feedback | 3/4 | 4/6 | 4/4 | 1/4 | 2/4 |
| P-solver | 1/4 | 2/6 | 4/4 | 2/4 | 2/4 |
| S | 4/4 | 5/6 | 4/4 | 3/4 | 3/4 |
| NoTools | 1/4 | 0/6 | 1/4 | 0/4 | 1/4 |
| R | 3/4 | 3/6 | 4/4 | 4/4 | 4/4 |
| R-gold | 4/4 | 5/6 | 4/4 | 4/4 | 4/4 |

## Failures by stage (run 0)

| Row | pathway | intake_slot | gave_up | missed_preference | feedback_not_applied | plan_or_cost | action_label |
|---|---|---|---|---|---|---|---|
| P | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| P-plan | 0 | 0 | 1 | 0 | 0 | 0 | 0 |
| P-feedback | 0 | 3 | 2 | 1 | 2 | 0 | 0 |
| P-solver | 1 | 0 | 2 | 0 | 1 | 7 | 0 |
| S | 0 | 0 | 1 | 0 | 0 | 0 | 2 |
| NoTools | 9 | 0 | 0 | 2 | 6 | 2 | 0 |
| R | 1 | 0 | 0 | 0 | 3 | 0 | 0 |
| R-gold | 0 | 0 | 0 | 0 | 1 | 0 | 0 |

## Secondary metrics (run 0)

| Row | Violations | Preferences met | Gap (TL) | Faithful | Esc. prec. | Esc. recall | Questions | LLM calls | Tool calls | Cost ($) |
|---|---|---|---|---|---|---|---|---|---|---|
| P | 0.00 | 1.00 | 0.00 | 1.00 | 1.00 | 1.00 | 0.55 | 11.2 | 10.9 | 0.06 |
| P-plan | 0.00 | 1.00 | 0.00 | 1.00 | 1.00 | 1.00 | 0.41 | 11.1 | 10.3 | 0.06 |
| P-feedback | 0.05 | 0.90 | -6680.35 | 1.00 | 0.50 | 1.00 | 0.18 | 9.7 | 9.2 | 0.05 |
| P-solver | 0.05 | 0.99 | 1087.60 | 1.00 | 1.00 | 1.00 | 0.50 | 11.5 | 11.0 | 0.10 |
| S | 0.05 | 1.00 | 0.00 | 0.95 | 1.00 | 1.00 | 0.45 | 9.3 | 10.1 | 0.10 |
| NoTools | 1.00 | 0.73 | 701790.12 | 0.14 | 1.00 | 1.00 | 0.00 | 1.6 | 1.0 | 0.06 |
| R | 0.05 | 0.95 | 1524.40 | 1.00 | 1.00 | 1.00 | 0.82 | 0.0 | 8.1 | 0.00 |
| R-gold | 0.00 | 0.99 | 1882.51 | 1.00 | 1.00 | 1.00 | 0.00 | 0.0 | 6.1 | 0.00 |

## Feedback loop and graphs (run 0; descriptive, not in prereg.md)

Tasks and successes by the rounds they used (0-4); revisions and unanswered signals by trigger (infeasible, violations, rejected); rounds the graph started with no signal; distinct emitted graphs.

| Row | Tasks by rounds | Successes by rounds | Revisions | Unanswered | Unprompted | Graphs |
|---|---|---|---|---|---|---|
| P | 3/13/5/1/0 | 3/13/5/1/0 | 0/0/7 | 0/0/0 | 0 | 19 |
| P-plan | 4/16/1/1/0 | 3/16/1/1/0 | 0/0/3 | 0/0/0 | 0 | fixed |
| P-feedback | 3/19/0/0/0 | 2/12/0/0/0 | 0/0/0 | 1/0/5 | 0 | 15 |
| P-solver | 4/13/2/1/2 | 3/7/0/1/0 | 0/1/9 | 0/0/1 | 0 | 18 |

## P and S over runs

| Run | P | S | McNemar p |
|---|---|---|---|
| 0 | 100.0% | 86.4% | 0.2500 |
