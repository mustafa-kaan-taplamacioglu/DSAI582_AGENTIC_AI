## Success (run 0)

| Row | Success (95% CI) | P - row (95% CI) | McNemar p | Holm p |
|---|---|---|---|---|
| P | 9/22 (41%; 23%-61%) | - | - | - |
| P-plan | 9/22 (41%; 23%-61%) | +0.0% (-30.9%, +30.9%) | 1.0000 | 1.0000 |
| P-feedback | 2/22 (9%; 3%-28%) | +31.8% (+9.1%, +51.8%) | 0.0156 | 0.0938 |
| P-solver | 3/22 (14%; 5%-33%) | +27.3% (+5.8%, +46.5%) | 0.0312 | 0.0938 |
| S | 9/22 (41%; 23%-61%) | +0.0% (-26.9%, +26.9%) | 1.0000 | 1.0000 |
| NoTools | 2/22 (9%; 3%-28%) | +31.8% (+9.1%, +51.8%) | 0.0156 | 0.0938 |
| R | 18/22 (82%; 61%-93%) | -40.9% (-62.4%, -10.9%) | 0.0225 | 0.0938 |
| R-gold | 21/22 (95%; 78%-99%) | -54.5% (-73.5%, -24.6%) | 0.0018 | 0.0128 |

## Success by difficulty (run 0)

| Row | easy | hard | medium |
|---|---|---|---|
| P | 2/7 | 6/8 | 1/7 |
| P-plan | 5/7 | 1/8 | 3/7 |
| P-feedback | 1/7 | 0/8 | 1/7 |
| P-solver | 0/7 | 3/8 | 0/7 |
| S | 3/7 | 3/8 | 3/7 |
| NoTools | 0/7 | 2/8 | 0/7 |
| R | 7/7 | 5/8 | 6/7 |
| R-gold | 7/7 | 7/8 | 7/7 |

## Success by kind (run 0)

| Row | ask | bundle | compound | conflict | decline | modifier | negotiation | plain | red_flag |
|---|---|---|---|---|---|---|---|---|---|
| P | 1/3 | 0/1 | 1/1 | 1/2 | 2/2 | 0/4 | 1/1 | 2/7 | 1/1 |
| P-plan | 1/3 | 0/1 | 0/1 | 0/2 | 1/2 | 2/4 | 0/1 | 5/7 | 0/1 |
| P-feedback | 1/3 | 0/1 | 0/1 | 0/2 | 0/2 | 0/4 | 0/1 | 1/7 | 0/1 |
| P-solver | 0/3 | 0/1 | 0/1 | 0/2 | 2/2 | 0/4 | 0/1 | 0/7 | 1/1 |
| S | 1/3 | 0/1 | 0/1 | 0/2 | 2/2 | 2/4 | 0/1 | 3/7 | 1/1 |
| NoTools | 0/3 | 0/1 | 0/1 | 0/2 | 2/2 | 0/4 | 0/1 | 0/7 | 0/1 |
| R | 2/3 | 0/1 | 0/1 | 2/2 | 2/2 | 4/4 | 0/1 | 7/7 | 1/1 |
| R-gold | 3/3 | 1/1 | 0/1 | 2/2 | 2/2 | 4/4 | 1/1 | 7/7 | 1/1 |

## Success by phrasing (run 0)

| Row | seen |
|---|---|
| P | 9/22 |
| P-plan | 9/22 |
| P-feedback | 2/22 |
| P-solver | 3/22 |
| S | 9/22 |
| NoTools | 2/22 |
| R | 18/22 |
| R-gold | 21/22 |

## Success by vertical (run 0)

| Row | aesthetic | dental | medicines | physiotherapy | psychology |
|---|---|---|---|---|---|
| P | 2/4 | 2/6 | 2/4 | 1/4 | 2/4 |
| P-plan | 2/4 | 1/6 | 2/4 | 2/4 | 2/4 |
| P-feedback | 1/4 | 0/6 | 1/4 | 0/4 | 0/4 |
| P-solver | 1/4 | 0/6 | 1/4 | 0/4 | 1/4 |
| S | 3/4 | 1/6 | 2/4 | 1/4 | 2/4 |
| NoTools | 1/4 | 0/6 | 0/4 | 0/4 | 1/4 |
| R | 3/4 | 3/6 | 4/4 | 4/4 | 4/4 |
| R-gold | 4/4 | 5/6 | 4/4 | 4/4 | 4/4 |

## Failures by stage (run 0)

| Row | pathway | intake_slot | gave_up | missed_preference | feedback_not_applied | plan_or_cost | action_label |
|---|---|---|---|---|---|---|---|
| P | 0 | 1 | 12 | 0 | 0 | 0 | 0 |
| P-plan | 0 | 0 | 13 | 0 | 0 | 0 | 0 |
| P-feedback | 1 | 3 | 15 | 0 | 1 | 0 | 0 |
| P-solver | 0 | 0 | 18 | 0 | 0 | 1 | 0 |
| S | 3 | 2 | 6 | 1 | 1 | 0 | 0 |
| NoTools | 0 | 0 | 20 | 0 | 0 | 0 | 0 |
| R | 1 | 0 | 0 | 0 | 3 | 0 | 0 |
| R-gold | 0 | 0 | 0 | 0 | 1 | 0 | 0 |

## Secondary metrics (run 0)

| Row | Violations | Preferences met | Gap (TL) | Faithful | Esc. prec. | Esc. recall | Questions | LLM calls | Tool calls | Cost ($) |
|---|---|---|---|---|---|---|---|---|---|---|
| P | 0.00 | 0.97 | 0.00 | 1.00 | 1.00 | 1.00 | 0.50 | 12.1 | 9.4 | 0.00 |
| P-plan | 0.00 | 1.00 | 0.00 | 1.00 | - | 0.00 | 0.86 | 14.7 | 10.8 | 0.00 |
| P-feedback | 0.21 | 0.76 | -17124.58 | 1.00 | 0.00 | 0.00 | 0.23 | 9.0 | 4.8 | 0.00 |
| P-solver | 0.32 | 0.75 | 4675.21 | 1.00 | 0.14 | 1.00 | 0.36 | 13.6 | 9.6 | 0.00 |
| S | 0.37 | 0.90 | -11453.19 | 0.80 | 0.25 | 1.00 | 0.59 | 13.1 | 13.1 | 0.00 |
| NoTools | 0.16 | - | - | 0.60 | - | 0.00 | 0.00 | 1.6 | 1.0 | 0.00 |
| R | 0.05 | 0.95 | 1524.40 | 1.00 | 1.00 | 1.00 | 0.82 | 0.0 | 8.1 | 0.00 |
| R-gold | 0.00 | 0.99 | 1882.51 | 1.00 | 1.00 | 1.00 | 0.00 | 0.0 | 6.1 | 0.00 |

## Feedback loop and graphs (run 0; descriptive, not in prereg.md)

Tasks and successes by the rounds they used (0-4); revisions and unanswered signals by trigger (infeasible, violations, rejected); rounds the graph started with no signal; distinct emitted graphs.

| Row | Tasks by rounds | Successes by rounds | Revisions | Unanswered | Unprompted | Graphs |
|---|---|---|---|---|---|---|
| P | 10/4/5/2/1 | 3/1/2/2/1 | 0/0/12 | 0/0/1 | 0 | 11 |
| P-plan | 8/6/5/2/1 | 1/6/1/1/0 | 0/0/12 | 0/0/0 | 0 | fixed |
| P-feedback | 11/11/0/0/0 | 0/2/0/0/0 | 0/0/0 | 3/0/5 | 0 | 11 |
| P-solver | 12/1/2/0/7 | 3/0/0/0/0 | 0/17/6 | 0/6/0 | 0 | 12 |

## P and S over runs

| Run | P | S | McNemar p |
|---|---|---|---|
| 0 | 40.9% | 40.9% | 1.0000 |
