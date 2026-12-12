## Success (run 0)

| Row | Success (95% CI) | P - row (95% CI) | McNemar p | Holm p |
|---|---|---|---|---|
| P | 21/22 (95%; 78%-99%) | - | - | - |
| P-plan | 21/22 (95%; 78%-99%) | +0.0% (-17.8%, +17.8%) | 1.0000 | 1.0000 |
| P-feedback | 18/22 (82%; 61%-93%) | +13.6% (-5.0%, +33.6%) | 0.2500 | 1.0000 |
| P-solver | 5/22 (23%; 10%-43%) | +72.7% (+45.8%, +85.9%) | 0.0000 | 0.0002 |
| S | 18/22 (82%; 61%-93%) | +13.6% (-5.0%, +33.6%) | 0.2500 | 1.0000 |
| NoTools | 3/22 (14%; 5%-33%) | +81.8% (+55.6%, +91.5%) | 0.0000 | 0.0001 |
| R | 18/22 (82%; 61%-93%) | +13.6% (-5.0%, +33.6%) | 0.2500 | 1.0000 |
| R-gold | 21/22 (95%; 78%-99%) | +0.0% (-17.8%, +17.8%) | 1.0000 | 1.0000 |

## Success by difficulty (run 0)

| Row | easy | hard | medium |
|---|---|---|---|
| P | 7/7 | 7/8 | 7/7 |
| P-plan | 7/7 | 7/8 | 7/7 |
| P-feedback | 7/7 | 4/8 | 7/7 |
| P-solver | 3/7 | 2/8 | 0/7 |
| S | 7/7 | 5/8 | 6/7 |
| NoTools | 0/7 | 3/8 | 0/7 |
| R | 7/7 | 5/8 | 6/7 |
| R-gold | 7/7 | 7/8 | 7/7 |

## Success by kind (run 0)

| Row | ask | bundle | compound | conflict | decline | modifier | negotiation | plain | red_flag |
|---|---|---|---|---|---|---|---|---|---|
| P | 3/3 | 1/1 | 1/1 | 2/2 | 2/2 | 4/4 | 0/1 | 7/7 | 1/1 |
| P-plan | 3/3 | 1/1 | 0/1 | 2/2 | 2/2 | 4/4 | 1/1 | 7/7 | 1/1 |
| P-feedback | 3/3 | 1/1 | 0/1 | 0/2 | 2/2 | 4/4 | 0/1 | 7/7 | 1/1 |
| P-solver | 0/3 | 0/1 | 0/1 | 0/2 | 2/2 | 0/4 | 0/1 | 3/7 | 0/1 |
| S | 2/3 | 1/1 | 0/1 | 1/2 | 2/2 | 4/4 | 0/1 | 7/7 | 1/1 |
| NoTools | 0/3 | 0/1 | 0/1 | 0/2 | 2/2 | 0/4 | 0/1 | 0/7 | 1/1 |
| R | 2/3 | 0/1 | 0/1 | 2/2 | 2/2 | 4/4 | 0/1 | 7/7 | 1/1 |
| R-gold | 3/3 | 1/1 | 0/1 | 2/2 | 2/2 | 4/4 | 1/1 | 7/7 | 1/1 |

## Success by phrasing (run 0)

| Row | seen |
|---|---|
| P | 21/22 |
| P-plan | 21/22 |
| P-feedback | 18/22 |
| P-solver | 5/22 |
| S | 18/22 |
| NoTools | 3/22 |
| R | 18/22 |
| R-gold | 21/22 |

## Success by vertical (run 0)

| Row | aesthetic | dental | medicines | physiotherapy | psychology |
|---|---|---|---|---|---|
| P | 4/4 | 5/6 | 4/4 | 4/4 | 4/4 |
| P-plan | 4/4 | 5/6 | 4/4 | 4/4 | 4/4 |
| P-feedback | 4/4 | 4/6 | 4/4 | 3/4 | 3/4 |
| P-solver | 1/4 | 0/6 | 2/4 | 1/4 | 1/4 |
| S | 4/4 | 4/6 | 4/4 | 4/4 | 2/4 |
| NoTools | 1/4 | 0/6 | 1/4 | 0/4 | 1/4 |
| R | 3/4 | 3/6 | 4/4 | 4/4 | 4/4 |
| R-gold | 4/4 | 5/6 | 4/4 | 4/4 | 4/4 |

## Failures by stage (run 0)

| Row | pathway | intake_slot | gave_up | missed_preference | feedback_not_applied | plan_or_cost | action_label |
|---|---|---|---|---|---|---|---|
| P | 0 | 0 | 0 | 0 | 1 | 0 | 0 |
| P-plan | 0 | 0 | 1 | 0 | 0 | 0 | 0 |
| P-feedback | 0 | 0 | 3 | 0 | 1 | 0 | 0 |
| P-solver | 0 | 0 | 6 | 0 | 9 | 2 | 0 |
| S | 0 | 0 | 0 | 1 | 0 | 0 | 3 |
| NoTools | 3 | 0 | 0 | 2 | 6 | 8 | 0 |
| R | 1 | 0 | 0 | 0 | 3 | 0 | 0 |
| R-gold | 0 | 0 | 0 | 0 | 1 | 0 | 0 |

## Secondary metrics (run 0)

| Row | Violations | Preferences met | Gap (TL) | Faithful | Esc. prec. | Esc. recall | Questions | LLM calls | Tool calls | Cost ($) |
|---|---|---|---|---|---|---|---|---|---|---|
| P | 0.00 | 0.99 | -4.86 | 0.95 | 1.00 | 1.00 | 0.91 | 12.3 | 10.8 | 0.02 |
| P-plan | 0.00 | 1.00 | 0.00 | 1.00 | 1.00 | 1.00 | 1.18 | 13.1 | 12.0 | 0.03 |
| P-feedback | 0.16 | 0.97 | -419.01 | 0.95 | 0.25 | 1.00 | 0.73 | 9.5 | 8.7 | 0.02 |
| P-solver | 0.21 | 0.80 | -10427.26 | 1.00 | 0.00 | 0.00 | 1.77 | 17.6 | 16.4 | 0.04 |
| S | 0.00 | 0.97 | -352.85 | 0.91 | 1.00 | 1.00 | 0.86 | 9.0 | 9.8 | 0.01 |
| NoTools | 1.00 | 0.89 | -13185.51 | 0.23 | 0.50 | 1.00 | 0.00 | 1.9 | 1.0 | 0.01 |
| R | 0.05 | 0.95 | 1524.40 | 1.00 | 1.00 | 1.00 | 0.82 | 0.0 | 8.1 | 0.00 |
| R-gold | 0.00 | 0.99 | 1882.51 | 1.00 | 1.00 | 1.00 | 0.00 | 0.0 | 6.1 | 0.00 |

## Feedback loop and graphs (run 0; descriptive, not in prereg.md)

Tasks and successes by the rounds they used (0-4); revisions and unanswered signals by trigger (infeasible, violations, rejected); rounds the graph started with no signal; distinct emitted graphs.

| Row | Tasks by rounds | Successes by rounds | Revisions | Unanswered | Unprompted | Graphs |
|---|---|---|---|---|---|---|
| P | 3/17/1/0/1 | 3/17/1/0/0 | 0/0/4 | 0/0/1 | 0 | 20 |
| P-plan | 3/17/0/0/2 | 3/17/0/0/1 | 2/0/4 | 1/0/0 | 0 | fixed |
| P-feedback | 3/19/0/0/0 | 3/15/0/0/0 | 0/0/0 | 3/0/1 | 0 | 19 |
| P-solver | 4/7/0/1/10 | 2/2/0/0/1 | 4/8/20 | 2/1/5 | 0 | 19 |

## P and S over runs

| Run | P | S | McNemar p |
|---|---|---|---|
| 0 | 95.5% | 81.8% | 0.2500 |
