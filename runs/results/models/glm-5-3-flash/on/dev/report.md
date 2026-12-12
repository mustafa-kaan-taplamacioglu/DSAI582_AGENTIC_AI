## Success (run 0)

| Row | Success (95% CI) | P - row (95% CI) | McNemar p | Holm p |
|---|---|---|---|---|
| P | 15/22 (68%; 47%-84%) | - | - | - |
| P-plan | 19/22 (86%; 67%-95%) | -18.2% (-36.9%, +0.8%) | 0.1250 | 0.5000 |
| P-feedback | 12/22 (55%; 35%-73%) | +13.6% (-13.4%, +38.1%) | 0.5078 | 1.0000 |
| P-solver | 11/22 (50%; 31%-69%) | +18.2% (-10.2%, +42.9%) | 0.3438 | 1.0000 |
| S | 22/22 (100%; 85%-100%) | -31.8% (-52.7%, -10.4%) | 0.0156 | 0.0938 |
| NoTools | 3/22 (14%; 5%-33%) | +54.5% (+27.8%, +71.4%) | 0.0005 | 0.0034 |
| R | 18/22 (82%; 61%-93%) | -13.6% (-36.6%, +11.2%) | 0.4531 | 1.0000 |
| R-gold | 21/22 (95%; 78%-99%) | -27.3% (-49.0%, -2.5%) | 0.0703 | 0.3516 |

## Success by difficulty (run 0)

| Row | easy | hard | medium |
|---|---|---|---|
| P | 5/7 | 6/8 | 4/7 |
| P-plan | 6/7 | 7/8 | 6/7 |
| P-feedback | 4/7 | 3/8 | 5/7 |
| P-solver | 5/7 | 4/8 | 2/7 |
| S | 7/7 | 8/8 | 7/7 |
| NoTools | 0/7 | 3/8 | 0/7 |
| R | 7/7 | 5/8 | 6/7 |
| R-gold | 7/7 | 7/8 | 7/7 |

## Success by kind (run 0)

| Row | ask | bundle | compound | conflict | decline | modifier | negotiation | plain | red_flag |
|---|---|---|---|---|---|---|---|---|---|
| P | 1/3 | 0/1 | 1/1 | 2/2 | 2/2 | 3/4 | 0/1 | 5/7 | 1/1 |
| P-plan | 2/3 | 0/1 | 1/1 | 2/2 | 2/2 | 4/4 | 1/1 | 6/7 | 1/1 |
| P-feedback | 1/3 | 0/1 | 0/1 | 0/2 | 2/2 | 4/4 | 0/1 | 4/7 | 1/1 |
| P-solver | 1/3 | 0/1 | 0/1 | 2/2 | 2/2 | 1/4 | 0/1 | 5/7 | 0/1 |
| S | 3/3 | 1/1 | 1/1 | 2/2 | 2/2 | 4/4 | 1/1 | 7/7 | 1/1 |
| NoTools | 0/3 | 0/1 | 0/1 | 0/2 | 2/2 | 0/4 | 0/1 | 0/7 | 1/1 |
| R | 2/3 | 0/1 | 0/1 | 2/2 | 2/2 | 4/4 | 0/1 | 7/7 | 1/1 |
| R-gold | 3/3 | 1/1 | 0/1 | 2/2 | 2/2 | 4/4 | 1/1 | 7/7 | 1/1 |

## Success by phrasing (run 0)

| Row | seen |
|---|---|
| P | 15/22 |
| P-plan | 19/22 |
| P-feedback | 12/22 |
| P-solver | 11/22 |
| S | 22/22 |
| NoTools | 3/22 |
| R | 18/22 |
| R-gold | 21/22 |

## Success by vertical (run 0)

| Row | aesthetic | dental | medicines | physiotherapy | psychology |
|---|---|---|---|---|---|
| P | 4/4 | 3/6 | 3/4 | 3/4 | 2/4 |
| P-plan | 4/4 | 5/6 | 3/4 | 4/4 | 3/4 |
| P-feedback | 3/4 | 3/6 | 2/4 | 2/4 | 2/4 |
| P-solver | 2/4 | 1/6 | 3/4 | 2/4 | 3/4 |
| S | 4/4 | 6/6 | 4/4 | 4/4 | 4/4 |
| NoTools | 1/4 | 0/6 | 1/4 | 0/4 | 1/4 |
| R | 3/4 | 3/6 | 4/4 | 4/4 | 4/4 |
| R-gold | 4/4 | 5/6 | 4/4 | 4/4 | 4/4 |

## Failures by stage (run 0)

| Row | pathway | intake_slot | gave_up | missed_preference | feedback_not_applied | plan_or_cost | action_label |
|---|---|---|---|---|---|---|---|
| P | 1 | 1 | 2 | 2 | 0 | 0 | 1 |
| P-plan | 1 | 0 | 2 | 0 | 0 | 0 | 0 |
| P-feedback | 0 | 2 | 5 | 1 | 2 | 0 | 0 |
| P-solver | 0 | 0 | 2 | 0 | 1 | 7 | 1 |
| S | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| NoTools | 9 | 0 | 0 | 2 | 6 | 2 | 0 |
| R | 1 | 0 | 0 | 0 | 3 | 0 | 0 |
| R-gold | 0 | 0 | 0 | 0 | 1 | 0 | 0 |

## Secondary metrics (run 0)

| Row | Violations | Preferences met | Gap (TL) | Faithful | Esc. prec. | Esc. recall | Questions | LLM calls | Tool calls | Cost ($) |
|---|---|---|---|---|---|---|---|---|---|---|
| P | 0.00 | 0.93 | -2177.79 | 1.00 | 1.00 | 1.00 | 0.55 | 10.8 | 10.1 | 0.06 |
| P-plan | 0.05 | 1.00 | -1783.43 | 1.00 | 1.00 | 1.00 | 0.64 | 11.6 | 10.9 | 0.06 |
| P-feedback | 0.11 | 0.89 | -3314.15 | 1.00 | 0.33 | 1.00 | 0.27 | 8.9 | 7.7 | 0.04 |
| P-solver | 0.05 | 0.97 | 2658.76 | 1.00 | 0.00 | 0.00 | 0.59 | 11.2 | 10.4 | 0.10 |
| S | 0.00 | 1.00 | 0.00 | 1.00 | 1.00 | 1.00 | 0.45 | 9.4 | 10.1 | 0.10 |
| NoTools | 1.00 | 0.73 | 701790.12 | 0.14 | 1.00 | 1.00 | 0.00 | 1.6 | 1.0 | 0.06 |
| R | 0.05 | 0.95 | 1524.40 | 1.00 | 1.00 | 1.00 | 0.82 | 0.0 | 8.1 | 0.00 |
| R-gold | 0.00 | 0.99 | 1882.51 | 1.00 | 1.00 | 1.00 | 0.00 | 0.0 | 6.1 | 0.00 |

## Feedback loop and graphs (run 0; descriptive, not in prereg.md)

Tasks and successes by the rounds they used (0-4); revisions and unanswered signals by trigger (infeasible, violations, rejected); rounds the graph started with no signal; distinct emitted graphs.

| Row | Tasks by rounds | Successes by rounds | Revisions | Unanswered | Unprompted | Graphs |
|---|---|---|---|---|---|---|
| P | 5/13/3/0/1 | 3/9/3/0/0 | 0/0/6 | 0/0/1 | 0 | 18 |
| P-plan | 5/13/2/0/2 | 3/13/2/0/1 | 0/0/8 | 0/0/1 | 0 | fixed |
| P-feedback | 6/16/0/0/0 | 3/9/0/0/0 | 0/0/0 | 2/0/4 | 0 | 19 |
| P-solver | 3/14/4/0/1 | 2/9/0/0/0 | 0/0/7 | 0/1/0 | 0 | 21 |

## P and S over runs

| Run | P | S | McNemar p |
|---|---|---|---|
| 0 | 68.2% | 100.0% | 0.0156 |
