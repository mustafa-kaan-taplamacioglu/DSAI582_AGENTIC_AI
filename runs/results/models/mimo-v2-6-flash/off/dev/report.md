## Success (run 0)

| Row | Success (95% CI) | P - row (95% CI) | McNemar p | Holm p |
|---|---|---|---|---|
| P | 16/22 (73%; 52%-87%) | - | - | - |
| P-plan | 21/22 (95%; 78%-99%) | -22.7% (-43.5%, -1.7%) | 0.0625 | 0.3125 |
| P-feedback | 14/22 (64%; 43%-80%) | +9.1% (-10.2%, +27.5%) | 0.6250 | 1.0000 |
| P-solver | 5/22 (23%; 10%-43%) | +50.0% (+18.4%, +70.3%) | 0.0074 | 0.0443 |
| S | 20/22 (91%; 72%-97%) | -18.2% (-40.1%, +5.3%) | 0.2188 | 0.6562 |
| NoTools | 3/22 (14%; 5%-33%) | +59.1% (+29.6%, +76.2%) | 0.0010 | 0.0068 |
| R | 18/22 (82%; 61%-93%) | -9.1% (-25.4%, +6.6%) | 0.5000 | 1.0000 |
| R-gold | 21/22 (95%; 78%-99%) | -22.7% (-43.5%, -1.7%) | 0.0625 | 0.3125 |

## Success by difficulty (run 0)

| Row | easy | hard | medium |
|---|---|---|---|
| P | 7/7 | 4/8 | 5/7 |
| P-plan | 7/7 | 7/8 | 7/7 |
| P-feedback | 7/7 | 3/8 | 4/7 |
| P-solver | 1/7 | 3/8 | 1/7 |
| S | 6/7 | 7/8 | 7/7 |
| NoTools | 0/7 | 3/8 | 0/7 |
| R | 7/7 | 5/8 | 6/7 |
| R-gold | 7/7 | 7/8 | 7/7 |

## Success by kind (run 0)

| Row | ask | bundle | compound | conflict | decline | modifier | negotiation | plain | red_flag |
|---|---|---|---|---|---|---|---|---|---|
| P | 1/3 | 0/1 | 0/1 | 2/2 | 1/2 | 4/4 | 0/1 | 7/7 | 1/1 |
| P-plan | 3/3 | 1/1 | 1/1 | 2/2 | 2/2 | 4/4 | 0/1 | 7/7 | 1/1 |
| P-feedback | 0/3 | 0/1 | 0/1 | 0/2 | 2/2 | 4/4 | 0/1 | 7/7 | 1/1 |
| P-solver | 1/3 | 0/1 | 0/1 | 0/2 | 2/2 | 0/4 | 0/1 | 1/7 | 1/1 |
| S | 3/3 | 1/1 | 1/1 | 2/2 | 2/2 | 4/4 | 0/1 | 6/7 | 1/1 |
| NoTools | 0/3 | 0/1 | 0/1 | 0/2 | 2/2 | 0/4 | 0/1 | 0/7 | 1/1 |
| R | 2/3 | 0/1 | 0/1 | 2/2 | 2/2 | 4/4 | 0/1 | 7/7 | 1/1 |
| R-gold | 3/3 | 1/1 | 0/1 | 2/2 | 2/2 | 4/4 | 1/1 | 7/7 | 1/1 |

## Success by phrasing (run 0)

| Row | seen |
|---|---|
| P | 16/22 |
| P-plan | 21/22 |
| P-feedback | 14/22 |
| P-solver | 5/22 |
| S | 20/22 |
| NoTools | 3/22 |
| R | 18/22 |
| R-gold | 21/22 |

## Success by vertical (run 0)

| Row | aesthetic | dental | medicines | physiotherapy | psychology |
|---|---|---|---|---|---|
| P | 3/4 | 3/6 | 3/4 | 4/4 | 3/4 |
| P-plan | 4/4 | 5/6 | 4/4 | 4/4 | 4/4 |
| P-feedback | 3/4 | 3/6 | 3/4 | 3/4 | 2/4 |
| P-solver | 1/4 | 0/6 | 3/4 | 0/4 | 1/4 |
| S | 4/4 | 5/6 | 4/4 | 4/4 | 3/4 |
| NoTools | 1/4 | 0/6 | 1/4 | 0/4 | 1/4 |
| R | 3/4 | 3/6 | 4/4 | 4/4 | 4/4 |
| R-gold | 4/4 | 5/6 | 4/4 | 4/4 | 4/4 |

## Failures by stage (run 0)

| Row | pathway | intake_slot | gave_up | missed_preference | feedback_not_applied | plan_or_cost | action_label |
|---|---|---|---|---|---|---|---|
| P | 0 | 1 | 3 | 1 | 1 | 0 | 0 |
| P-plan | 0 | 0 | 1 | 0 | 0 | 0 | 0 |
| P-feedback | 0 | 0 | 4 | 2 | 2 | 0 | 0 |
| P-solver | 0 | 0 | 8 | 0 | 7 | 2 | 0 |
| S | 0 | 0 | 0 | 0 | 0 | 0 | 2 |
| NoTools | 12 | 0 | 0 | 0 | 3 | 4 | 0 |
| R | 1 | 0 | 0 | 0 | 3 | 0 | 0 |
| R-gold | 0 | 0 | 0 | 0 | 1 | 0 | 0 |

## Secondary metrics (run 0)

| Row | Violations | Preferences met | Gap (TL) | Faithful | Esc. prec. | Esc. recall | Questions | LLM calls | Tool calls | Cost ($) |
|---|---|---|---|---|---|---|---|---|---|---|
| P | 0.00 | 0.94 | -4446.61 | 1.00 | 1.00 | 1.00 | 0.68 | 11.8 | 10.6 | 0.02 |
| P-plan | 0.00 | 1.00 | 0.00 | 1.00 | 1.00 | 1.00 | 1.09 | 12.8 | 11.7 | 0.03 |
| P-feedback | 0.21 | 0.92 | -4983.79 | 0.95 | 0.20 | 1.00 | 0.45 | 10.2 | 8.9 | 0.02 |
| P-solver | 0.42 | 0.80 | -5279.49 | 1.00 | 0.14 | 1.00 | 1.14 | 16.2 | 15.1 | 0.04 |
| S | 0.00 | 1.00 | 0.00 | 0.86 | 1.00 | 1.00 | 0.50 | 8.5 | 10.1 | 0.02 |
| NoTools | 1.00 | 0.81 | 897524.56 | 0.18 | 0.50 | 1.00 | 0.00 | 1.9 | 1.0 | 0.03 |
| R | 0.05 | 0.95 | 1524.40 | 1.00 | 1.00 | 1.00 | 0.82 | 0.0 | 8.1 | 0.00 |
| R-gold | 0.00 | 0.99 | 1882.51 | 1.00 | 1.00 | 1.00 | 0.00 | 0.0 | 6.1 | 0.00 |

## Feedback loop and graphs (run 0; descriptive, not in prereg.md)

Tasks and successes by the rounds they used (0-4); revisions and unanswered signals by trigger (infeasible, violations, rejected); rounds the graph started with no signal; distinct emitted graphs.

| Row | Tasks by rounds | Successes by rounds | Revisions | Unanswered | Unprompted | Graphs |
|---|---|---|---|---|---|---|
| P | 4/16/1/0/1 | 2/13/1/0/0 | 0/0/4 | 0/0/0 | 0 | 20 |
| P-plan | 3/16/2/1/0 | 3/16/1/1/0 | 0/0/4 | 0/0/0 | 0 | fixed |
| P-feedback | 3/19/0/0/0 | 3/11/0/0/0 | 0/0/0 | 4/0/2 | 0 | 18 |
| P-solver | 3/7/3/3/6 | 3/0/1/1/0 | 0/11/16 | 0/7/3 | 0 | 20 |

## P and S over runs

| Run | P | S | McNemar p |
|---|---|---|---|
| 0 | 72.7% | 90.9% | 0.2188 |
