## Success (run 0)

| Row | Success (95% CI) | P - row (95% CI) | McNemar p | Holm p |
|---|---|---|---|---|
| P | 17/22 (77%; 57%-90%) | - | - | - |
| P-plan | 16/22 (73%; 52%-87%) | +4.5% (-8.9%, +18.4%) | 1.0000 | 1.0000 |
| P-feedback | 14/22 (64%; 43%-80%) | +13.6% (-7.4%, +33.4%) | 0.3750 | 1.0000 |
| P-solver | 6/22 (27%; 13%-48%) | +50.0% (+23.9%, +66.8%) | 0.0010 | 0.0059 |
| S | 21/22 (95%; 78%-99%) | -18.2% (-38.7%, +1.7%) | 0.1250 | 0.6250 |
| NoTools | 4/22 (18%; 7%-39%) | +59.1% (+31.8%, +74.8%) | 0.0002 | 0.0017 |
| R | 18/22 (82%; 61%-93%) | -4.5% (-19.3%, +9.6%) | 1.0000 | 1.0000 |
| R-gold | 21/22 (95%; 78%-99%) | -18.2% (-38.7%, +1.7%) | 0.1250 | 0.6250 |

## Success by difficulty (run 0)

| Row | easy | hard | medium |
|---|---|---|---|
| P | 6/7 | 5/8 | 6/7 |
| P-plan | 6/7 | 5/8 | 5/7 |
| P-feedback | 7/7 | 2/8 | 5/7 |
| P-solver | 2/7 | 3/8 | 1/7 |
| S | 7/7 | 7/8 | 7/7 |
| NoTools | 1/7 | 3/8 | 0/7 |
| R | 7/7 | 5/8 | 6/7 |
| R-gold | 7/7 | 7/8 | 7/7 |

## Success by kind (run 0)

| Row | ask | bundle | compound | conflict | decline | modifier | negotiation | plain | red_flag |
|---|---|---|---|---|---|---|---|---|---|
| P | 2/3 | 0/1 | 0/1 | 2/2 | 2/2 | 4/4 | 0/1 | 6/7 | 1/1 |
| P-plan | 2/3 | 0/1 | 0/1 | 2/2 | 2/2 | 3/4 | 0/1 | 6/7 | 1/1 |
| P-feedback | 1/3 | 0/1 | 0/1 | 0/2 | 1/2 | 4/4 | 0/1 | 7/7 | 1/1 |
| P-solver | 1/3 | 0/1 | 0/1 | 0/2 | 2/2 | 0/4 | 0/1 | 2/7 | 1/1 |
| S | 3/3 | 1/1 | 0/1 | 2/2 | 2/2 | 4/4 | 1/1 | 7/7 | 1/1 |
| NoTools | 0/3 | 0/1 | 0/1 | 0/2 | 2/2 | 0/4 | 0/1 | 1/7 | 1/1 |
| R | 2/3 | 0/1 | 0/1 | 2/2 | 2/2 | 4/4 | 0/1 | 7/7 | 1/1 |
| R-gold | 3/3 | 1/1 | 0/1 | 2/2 | 2/2 | 4/4 | 1/1 | 7/7 | 1/1 |

## Success by phrasing (run 0)

| Row | seen |
|---|---|
| P | 17/22 |
| P-plan | 16/22 |
| P-feedback | 14/22 |
| P-solver | 6/22 |
| S | 21/22 |
| NoTools | 4/22 |
| R | 18/22 |
| R-gold | 21/22 |

## Success by vertical (run 0)

| Row | aesthetic | dental | medicines | physiotherapy | psychology |
|---|---|---|---|---|---|
| P | 3/4 | 3/6 | 4/4 | 3/4 | 4/4 |
| P-plan | 2/4 | 3/6 | 4/4 | 3/4 | 4/4 |
| P-feedback | 3/4 | 3/6 | 3/4 | 3/4 | 2/4 |
| P-solver | 1/4 | 0/6 | 3/4 | 1/4 | 1/4 |
| S | 4/4 | 5/6 | 4/4 | 4/4 | 4/4 |
| NoTools | 1/4 | 0/6 | 2/4 | 0/4 | 1/4 |
| R | 3/4 | 3/6 | 4/4 | 4/4 | 4/4 |
| R-gold | 4/4 | 5/6 | 4/4 | 4/4 | 4/4 |

## Failures by stage (run 0)

| Row | pathway | intake_slot | gave_up | missed_preference | feedback_not_applied | plan_or_cost | action_label |
|---|---|---|---|---|---|---|---|
| P | 0 | 0 | 5 | 0 | 0 | 0 | 0 |
| P-plan | 0 | 0 | 6 | 0 | 0 | 0 | 0 |
| P-feedback | 0 | 0 | 5 | 2 | 1 | 0 | 0 |
| P-solver | 0 | 0 | 14 | 0 | 2 | 0 | 0 |
| S | 0 | 0 | 0 | 0 | 0 | 0 | 1 |
| NoTools | 4 | 0 | 0 | 2 | 5 | 7 | 0 |
| R | 1 | 0 | 0 | 0 | 3 | 0 | 0 |
| R-gold | 0 | 0 | 0 | 0 | 1 | 0 | 0 |

## Secondary metrics (run 0)

| Row | Violations | Preferences met | Gap (TL) | Faithful | Esc. prec. | Esc. recall | Questions | LLM calls | Tool calls | Cost ($) |
|---|---|---|---|---|---|---|---|---|---|---|
| P | 0.00 | 1.00 | 0.00 | 1.00 | 1.00 | 1.00 | 0.68 | 12.9 | 10.4 | 0.09 |
| P-plan | 0.00 | 1.00 | 0.00 | 1.00 | 1.00 | 1.00 | 0.64 | 13.0 | 11.1 | 0.09 |
| P-feedback | 0.21 | 0.93 | -4308.45 | 1.00 | 0.20 | 1.00 | 0.32 | 12.0 | 8.3 | 0.08 |
| P-solver | 0.00 | 0.90 | -11256.21 | 1.00 | 1.00 | 1.00 | 0.91 | 13.5 | 11.7 | 0.11 |
| S | 0.00 | 1.00 | 0.00 | 0.91 | 1.00 | 1.00 | 0.36 | 9.7 | 10.5 | 0.09 |
| NoTools | 0.89 | 0.83 | 1273.51 | 0.05 | 1.00 | 1.00 | 0.00 | 2.0 | 1.0 | 0.07 |
| R | 0.05 | 0.95 | 1524.40 | 1.00 | 1.00 | 1.00 | 0.82 | 0.0 | 8.1 | 0.00 |
| R-gold | 0.00 | 0.99 | 1882.51 | 1.00 | 1.00 | 1.00 | 0.00 | 0.0 | 6.1 | 0.00 |

## Feedback loop and graphs (run 0; descriptive, not in prereg.md)

Tasks and successes by the rounds they used (0-4); revisions and unanswered signals by trigger (infeasible, violations, rejected); rounds the graph started with no signal; distinct emitted graphs.

| Row | Tasks by rounds | Successes by rounds | Revisions | Unanswered | Unprompted | Graphs |
|---|---|---|---|---|---|---|
| P | 3/17/2/0/0 | 3/14/0/0/0 | 0/0/2 | 0/0/0 | 0 | 20 |
| P-plan | 3/16/3/0/0 | 3/13/0/0/0 | 0/0/3 | 0/0/0 | 0 | fixed |
| P-feedback | 3/19/0/0/0 | 2/12/0/0/0 | 0/0/0 | 4/0/1 | 0 | 21 |
| P-solver | 3/15/2/2/0 | 3/1/1/1/0 | 0/2/4 | 0/0/0 | 0 | 17 |

## P and S over runs

| Run | P | S | McNemar p |
|---|---|---|---|
| 0 | 77.3% | 95.5% | 0.1250 |
