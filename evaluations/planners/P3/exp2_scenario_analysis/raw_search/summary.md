# Optimal policy-set search (P3, reward-based formulation): grid_onediag.yaml, gamma 0.95

8820 scenarios (245 formulas x 9 locations x batteries [25, 50, 75, 100]); exact ranges over all optimal stationary randomized policies; 523 s on 22 workers. Notation: single value = fixed; [a, b] attained; (a = infimum not attained; ∞) = unbounded.

## Status

| family | scenarios | comparative | initially_satisfied | initially_violated | infeasible | error |
|---|---|---|---|---|---|---|
| all | 8820 | 8193 | 324 | 288 | 15 | 0 |
| single | 324 | 288 | 36 | 0 | 0 | 0 |
| ordered | 2592 | 2592 | 0 | 0 | 0 | 0 |
| unordered | 1296 | 1296 | 0 | 0 | 0 | 0 |
| delivery | 2016 | 2016 | 0 | 0 | 0 | 0 |
| restricted | 2592 | 2001 | 288 | 288 | 15 | 0 |

Errors: 0 (every consistency check passed)
Mask separation (no possible false optimal action): 8191 of 8193 comparative scenarios.

## P3: variability within the optimal set (% of comparative scenarios)

| family | battery | n | p3_success_variable | p3_energy_variable | p3_actions_variable | p3_recharges_variable |
|---|---|---|---|---|---|---|
| all | all | 8193 | 0.0% | 0.0% | 80.45% | 80.45% |
| single | all | 288 | 0.0% | 0.0% | 60.07% | 60.07% |
| ordered | all | 2592 | 0.0% | 0.0% | 87.65% | 87.65% |
| unordered | all | 1296 | 0.0% | 0.0% | 82.64% | 82.64% |
| delivery | all | 2016 | 0.0% | 0.0% | 94.15% | 94.15% |
| restricted | all | 2001 | 0.0% | 0.0% | 58.82% | 58.82% |
| all | 25 | 2037 | 0.0% | 0.0% | 88.81% | 88.81% |
| all | 50 | 2052 | 0.0% | 0.0% | 83.53% | 83.53% |
| all | 75 | 2052 | 0.0% | 0.0% | 77.0% | 77.0% |
| all | 100 | 2052 | 0.0% | 0.0% | 72.51% | 72.51% |
| single | 25 | 72 | 0.0% | 0.0% | 72.22% | 72.22% |
| single | 50 | 72 | 0.0% | 0.0% | 62.5% | 62.5% |
| single | 75 | 72 | 0.0% | 0.0% | 52.78% | 52.78% |
| single | 100 | 72 | 0.0% | 0.0% | 52.78% | 52.78% |
| ordered | 25 | 648 | 0.0% | 0.0% | 95.52% | 95.52% |
| ordered | 50 | 648 | 0.0% | 0.0% | 90.9% | 90.9% |
| ordered | 75 | 648 | 0.0% | 0.0% | 84.88% | 84.88% |
| ordered | 100 | 648 | 0.0% | 0.0% | 79.32% | 79.32% |
| unordered | 25 | 324 | 0.0% | 0.0% | 91.98% | 91.98% |
| unordered | 50 | 324 | 0.0% | 0.0% | 87.04% | 87.04% |
| unordered | 75 | 324 | 0.0% | 0.0% | 79.01% | 79.01% |
| unordered | 100 | 324 | 0.0% | 0.0% | 72.53% | 72.53% |
| delivery | 25 | 504 | 0.0% | 0.0% | 99.6% | 99.6% |
| delivery | 50 | 504 | 0.0% | 0.0% | 97.42% | 97.42% |
| delivery | 75 | 504 | 0.0% | 0.0% | 92.26% | 92.26% |
| delivery | 100 | 504 | 0.0% | 0.0% | 87.3% | 87.3% |
| restricted | 25 | 489 | 0.0% | 0.0% | 69.12% | 69.12% |
| restricted | 50 | 504 | 0.0% | 0.0% | 60.91% | 60.91% |
| restricted | 75 | 504 | 0.0% | 0.0% | 53.77% | 53.77% |
| restricted | 100 | 504 | 0.0% | 0.0% | 51.79% | 51.79% |

## P3: unboundedness and cycles (% of comparative scenarios)

| family | battery | n | p3_energy_unbounded | p3_actions_unbounded | p3_recharges_unbounded | p3_bounded | p3_end_component | p3_free_self_loop_exists | p3_zero_energy_loop_exists | p3_energy_cycle_exists | p3_actions_unbounded_by_free_loop | p3_actions_unbounded_by_other |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | all | 8193 | 0.0% | 80.45% | 80.45% | 19.55% | 80.45% | 80.45% | 0.0% | 0.0% | 80.45% | 0.0% |
| single | all | 288 | 0.0% | 60.07% | 60.07% | 39.93% | 60.07% | 60.07% | 0.0% | 0.0% | 60.07% | 0.0% |
| ordered | all | 2592 | 0.0% | 87.65% | 87.65% | 12.35% | 87.65% | 87.65% | 0.0% | 0.0% | 87.65% | 0.0% |
| unordered | all | 1296 | 0.0% | 82.64% | 82.64% | 17.36% | 82.64% | 82.64% | 0.0% | 0.0% | 82.64% | 0.0% |
| delivery | all | 2016 | 0.0% | 94.15% | 94.15% | 5.85% | 94.15% | 94.15% | 0.0% | 0.0% | 94.15% | 0.0% |
| restricted | all | 2001 | 0.0% | 58.82% | 58.82% | 41.18% | 58.82% | 58.82% | 0.0% | 0.0% | 58.82% | 0.0% |
| all | 25 | 2037 | 0.0% | 88.81% | 88.81% | 11.19% | 88.81% | 88.81% | 0.0% | 0.0% | 88.81% | 0.0% |
| all | 50 | 2052 | 0.0% | 83.53% | 83.53% | 16.47% | 83.53% | 83.53% | 0.0% | 0.0% | 83.53% | 0.0% |
| all | 75 | 2052 | 0.0% | 77.0% | 77.0% | 23.0% | 77.0% | 77.0% | 0.0% | 0.0% | 77.0% | 0.0% |
| all | 100 | 2052 | 0.0% | 72.51% | 72.51% | 27.49% | 72.51% | 72.51% | 0.0% | 0.0% | 72.51% | 0.0% |
| single | 25 | 72 | 0.0% | 72.22% | 72.22% | 27.78% | 72.22% | 72.22% | 0.0% | 0.0% | 72.22% | 0.0% |
| single | 50 | 72 | 0.0% | 62.5% | 62.5% | 37.5% | 62.5% | 62.5% | 0.0% | 0.0% | 62.5% | 0.0% |
| single | 75 | 72 | 0.0% | 52.78% | 52.78% | 47.22% | 52.78% | 52.78% | 0.0% | 0.0% | 52.78% | 0.0% |
| single | 100 | 72 | 0.0% | 52.78% | 52.78% | 47.22% | 52.78% | 52.78% | 0.0% | 0.0% | 52.78% | 0.0% |
| ordered | 25 | 648 | 0.0% | 95.52% | 95.52% | 4.48% | 95.52% | 95.52% | 0.0% | 0.0% | 95.52% | 0.0% |
| ordered | 50 | 648 | 0.0% | 90.9% | 90.9% | 9.1% | 90.9% | 90.9% | 0.0% | 0.0% | 90.9% | 0.0% |
| ordered | 75 | 648 | 0.0% | 84.88% | 84.88% | 15.12% | 84.88% | 84.88% | 0.0% | 0.0% | 84.88% | 0.0% |
| ordered | 100 | 648 | 0.0% | 79.32% | 79.32% | 20.68% | 79.32% | 79.32% | 0.0% | 0.0% | 79.32% | 0.0% |
| unordered | 25 | 324 | 0.0% | 91.98% | 91.98% | 8.02% | 91.98% | 91.98% | 0.0% | 0.0% | 91.98% | 0.0% |
| unordered | 50 | 324 | 0.0% | 87.04% | 87.04% | 12.96% | 87.04% | 87.04% | 0.0% | 0.0% | 87.04% | 0.0% |
| unordered | 75 | 324 | 0.0% | 79.01% | 79.01% | 20.99% | 79.01% | 79.01% | 0.0% | 0.0% | 79.01% | 0.0% |
| unordered | 100 | 324 | 0.0% | 72.53% | 72.53% | 27.47% | 72.53% | 72.53% | 0.0% | 0.0% | 72.53% | 0.0% |
| delivery | 25 | 504 | 0.0% | 99.6% | 99.6% | 0.4% | 99.6% | 99.6% | 0.0% | 0.0% | 99.6% | 0.0% |
| delivery | 50 | 504 | 0.0% | 97.42% | 97.42% | 2.58% | 97.42% | 97.42% | 0.0% | 0.0% | 97.42% | 0.0% |
| delivery | 75 | 504 | 0.0% | 92.26% | 92.26% | 7.74% | 92.26% | 92.26% | 0.0% | 0.0% | 92.26% | 0.0% |
| delivery | 100 | 504 | 0.0% | 87.3% | 87.3% | 12.7% | 87.3% | 87.3% | 0.0% | 0.0% | 87.3% | 0.0% |
| restricted | 25 | 489 | 0.0% | 69.12% | 69.12% | 30.88% | 69.12% | 69.12% | 0.0% | 0.0% | 69.12% | 0.0% |
| restricted | 50 | 504 | 0.0% | 60.91% | 60.91% | 39.09% | 60.91% | 60.91% | 0.0% | 0.0% | 60.91% | 0.0% |
| restricted | 75 | 504 | 0.0% | 53.77% | 53.77% | 46.23% | 53.77% | 53.77% | 0.0% | 0.0% | 53.77% | 0.0% |
| restricted | 100 | 504 | 0.0% | 51.79% | 51.79% | 48.21% | 51.79% | 51.79% | 0.0% | 0.0% | 51.79% | 0.0% |

## P3: recharges, risk, discounting and trade-offs (% of comparative scenarios)

| family | battery | n | p3_recharges | p3_necessary_recharges | p3_success_below_one | p3_disc_inf_zero | p3_disc_inf_unattained | p3_energy_actions_tradeoff |
|---|---|---|---|---|---|---|---|---|
| all | all | 8193 | 80.45% | 50.75% | 8.39% | 78.77% | 80.45% | 0.0% |
| single | all | 288 | 60.07% | 23.96% | 7.29% | 60.07% | 60.07% | 0.0% |
| ordered | all | 2592 | 87.65% | 55.86% | 8.22% | 85.73% | 87.65% | 0.0% |
| unordered | all | 1296 | 82.64% | 44.91% | 8.1% | 81.17% | 82.64% | 0.0% |
| delivery | all | 2016 | 94.15% | 78.62% | 8.33% | 90.97% | 94.15% | 0.0% |
| restricted | all | 2001 | 58.82% | 23.69% | 9.0% | 58.62% | 58.82% | 0.0% |
| all | 25 | 2037 | 88.81% | 85.42% | 32.79% | 88.81% | 88.81% | 0.0% |
| all | 50 | 2052 | 83.53% | 62.67% | 0.83% | 82.21% | 83.53% | 0.0% |
| all | 75 | 2052 | 77.0% | 37.38% | 0.1% | 73.88% | 77.0% | 0.0% |
| all | 100 | 2052 | 72.51% | 17.79% | 0.0% | 70.27% | 72.51% | 0.0% |
| single | 25 | 72 | 72.22% | 63.89% | 29.17% | 72.22% | 72.22% | 0.0% |
| single | 50 | 72 | 62.5% | 26.39% | 0.0% | 62.5% | 62.5% | 0.0% |
| single | 75 | 72 | 52.78% | 5.56% | 0.0% | 52.78% | 52.78% | 0.0% |
| single | 100 | 72 | 52.78% | 0.0% | 0.0% | 52.78% | 52.78% | 0.0% |
| ordered | 25 | 648 | 95.52% | 93.21% | 32.87% | 95.52% | 95.52% | 0.0% |
| ordered | 50 | 648 | 90.9% | 71.76% | 0.0% | 89.2% | 90.9% | 0.0% |
| ordered | 75 | 648 | 84.88% | 41.67% | 0.0% | 81.02% | 84.88% | 0.0% |
| ordered | 100 | 648 | 79.32% | 16.82% | 0.0% | 77.16% | 79.32% | 0.0% |
| unordered | 25 | 324 | 91.98% | 89.2% | 32.41% | 91.98% | 91.98% | 0.0% |
| unordered | 50 | 324 | 87.04% | 60.19% | 0.0% | 85.49% | 87.04% | 0.0% |
| unordered | 75 | 324 | 79.01% | 25.31% | 0.0% | 75.31% | 79.01% | 0.0% |
| unordered | 100 | 324 | 72.53% | 4.94% | 0.0% | 71.91% | 72.53% | 0.0% |
| delivery | 25 | 504 | 99.6% | 99.6% | 33.33% | 99.6% | 99.6% | 0.0% |
| delivery | 50 | 504 | 97.42% | 92.86% | 0.0% | 95.63% | 97.42% | 0.0% |
| delivery | 75 | 504 | 92.26% | 74.8% | 0.0% | 87.3% | 92.26% | 0.0% |
| delivery | 100 | 504 | 87.3% | 47.22% | 0.0% | 81.35% | 87.3% | 0.0% |
| restricted | 25 | 489 | 69.12% | 61.15% | 32.92% | 69.12% | 69.12% | 0.0% |
| restricted | 50 | 504 | 60.91% | 27.58% | 3.37% | 60.52% | 60.91% | 0.0% |
| restricted | 75 | 504 | 53.77% | 6.75% | 0.4% | 53.37% | 53.77% | 0.0% |
| restricted | 100 | 504 | 51.79% | 0.4% | 0.0% | 51.79% | 51.79% | 0.0% |

## P3 vs P2: energy saved (% of comparative scenarios)

| family | battery | n | p3_saves_vs_p2_returned | p3_saves_material_vs_p2_returned | p2_returned_energy_optimal | p2_set_energy_unbounded | p3_saves_vs_p2_worst | p3_success_differs_p2_returned |
|---|---|---|---|---|---|---|---|---|
| all | all | 8193 | 40.23% | 37.97% | 59.77% | 95.91% | 96.88% | 0.0% |
| single | all | 288 | 23.26% | 23.26% | 76.74% | 93.06% | 94.1% | 0.0% |
| ordered | all | 2592 | 44.91% | 42.98% | 55.09% | 98.96% | 99.07% | 0.0% |
| unordered | all | 1296 | 40.05% | 39.35% | 59.95% | 97.99% | 98.23% | 0.0% |
| delivery | all | 2016 | 59.67% | 54.12% | 40.33% | 99.9% | 99.9% | 0.0% |
| restricted | all | 2001 | 17.14% | 16.44% | 82.86% | 87.01% | 90.5% | 0.0% |
| all | 25 | 2037 | 35.44% | 33.53% | 64.56% | 90.57% | 90.57% | 0.0% |
| all | 50 | 2052 | 40.06% | 37.72% | 59.94% | 96.2% | 98.0% | 0.0% |
| all | 75 | 2052 | 44.59% | 42.3% | 55.41% | 98.0% | 99.27% | 0.0% |
| all | 100 | 2052 | 40.79% | 38.3% | 59.21% | 98.83% | 99.61% | 0.0% |
| single | 25 | 72 | 16.67% | 16.67% | 83.33% | 77.78% | 77.78% | 0.0% |
| single | 50 | 72 | 27.78% | 27.78% | 72.22% | 94.44% | 98.61% | 0.0% |
| single | 75 | 72 | 26.39% | 26.39% | 73.61% | 100.0% | 100.0% | 0.0% |
| single | 100 | 72 | 22.22% | 22.22% | 77.78% | 100.0% | 100.0% | 0.0% |
| ordered | 25 | 648 | 39.35% | 38.12% | 60.65% | 96.45% | 96.45% | 0.0% |
| ordered | 50 | 648 | 44.91% | 41.98% | 55.09% | 99.38% | 99.85% | 0.0% |
| ordered | 75 | 648 | 50.31% | 48.92% | 49.69% | 100.0% | 100.0% | 0.0% |
| ordered | 100 | 648 | 45.06% | 42.9% | 54.94% | 100.0% | 100.0% | 0.0% |
| unordered | 25 | 324 | 33.95% | 33.64% | 66.05% | 93.21% | 93.21% | 0.0% |
| unordered | 50 | 324 | 42.28% | 40.74% | 57.72% | 98.77% | 99.69% | 0.0% |
| unordered | 75 | 324 | 45.06% | 44.44% | 54.94% | 100.0% | 100.0% | 0.0% |
| unordered | 100 | 324 | 38.89% | 38.58% | 61.11% | 100.0% | 100.0% | 0.0% |
| delivery | 25 | 504 | 56.35% | 51.19% | 43.65% | 99.6% | 99.6% | 0.0% |
| delivery | 50 | 504 | 54.17% | 50.4% | 45.83% | 100.0% | 100.0% | 0.0% |
| delivery | 75 | 504 | 65.28% | 58.53% | 34.72% | 100.0% | 100.0% | 0.0% |
| delivery | 100 | 504 | 62.9% | 56.35% | 37.1% | 100.0% | 100.0% | 0.0% |
| restricted | 25 | 489 | 12.47% | 11.66% | 87.53% | 73.62% | 73.62% | 0.0% |
| restricted | 50 | 504 | 20.04% | 19.05% | 79.96% | 86.9% | 92.46% | 0.0% |
| restricted | 75 | 504 | 18.85% | 18.45% | 81.15% | 91.87% | 97.02% | 0.0% |
| restricted | 100 | 504 | 17.06% | 16.47% | 82.94% | 95.24% | 98.41% | 0.0% |

## Distributions

| family | quantity | condition | n | min | median | p90 | max |
|---|---|---|---|---|---|---|---|
| all | p3_saving_vs_p2_returned | p3_saves_vs_p2_returned | 3296 | 0.03 | 11 | 21 | 48.88 |
| all | p3_saving_vs_p2_returned_rel | p3_saves_vs_p2_returned | 3296 | 0.0002553 | 0.143 | 0.3357 | 0.5676 |
| all | p3_saving_vs_p2_worst_bounded | all | 335 | 0 | 0 | 34.5 | 83.12 |
| all | p3_indep_lp_gap | all | 8193 | 0 | 2.5e-08 | 4.97e-07 | 1.205e-06 |
| all | V2 | all | 8193 | 0.2 | 1 | 1 | 1 |
| all | P3_energy_lo | all | 8193 | 8 | 46 | 85 | 154 |
| all | P3_actions_lo | all | 8193 | 1 | 4 | 7.25 | 13.03 |
| all | P3_recharges_lo | p3_necessary_recharges | 4158 | 0.01562 | 1 | 1.188 | 2.675 |
| single | p3_saving_vs_p2_returned | p3_saves_vs_p2_returned | 67 | 1 | 17 | 21 | 25.5 |
| single | p3_saving_vs_p2_returned_rel | p3_saves_vs_p2_returned | 67 | 0.02273 | 0.3043 | 0.5152 | 0.5676 |
| single | p3_saving_vs_p2_worst_bounded | all | 20 | 0 | 0 | 13 | 34.5 |
| single | p3_indep_lp_gap | all | 288 | 0 | 8e-09 | 4.15e-07 | 5.16e-07 |
| single | V2 | all | 288 | 0.5 | 1 | 1 | 1 |
| single | P3_energy_lo | all | 288 | 8 | 27 | 45 | 60 |
| single | P3_actions_lo | all | 288 | 1 | 2 | 4 | 6 |
| single | P3_recharges_lo | p3_necessary_recharges | 69 | 0.1 | 1 | 1 | 1 |
| ordered | p3_saving_vs_p2_returned | p3_saves_vs_p2_returned | 1164 | 0.25 | 12.23 | 21.67 | 48.88 |
| ordered | p3_saving_vs_p2_returned_rel | p3_saves_vs_p2_returned | 1164 | 0.002967 | 0.1707 | 0.3333 | 0.5676 |
| ordered | p3_saving_vs_p2_worst_bounded | all | 27 | 0 | 0 | 13 | 34.5 |
| ordered | p3_indep_lp_gap | all | 2592 | 0 | 2.7e-08 | 4.86e-07 | 1.205e-06 |
| ordered | V2 | all | 2592 | 0.5 | 1 | 1 | 1 |
| ordered | P3_energy_lo | all | 2592 | 8 | 52 | 79 | 117 |
| ordered | P3_actions_lo | all | 2592 | 1 | 4 | 7 | 10.27 |
| ordered | P3_recharges_lo | p3_necessary_recharges | 1448 | 0.01562 | 1 | 1 | 2 |
| unordered | p3_saving_vs_p2_returned | p3_saves_vs_p2_returned | 519 | 1 | 11 | 21 | 35.34 |
| unordered | p3_saving_vs_p2_returned_rel | p3_saves_vs_p2_returned | 519 | 0.009615 | 0.1858 | 0.35 | 0.5676 |
| unordered | p3_saving_vs_p2_worst_bounded | all | 26 | 0 | 0 | 13 | 34.5 |
| unordered | p3_indep_lp_gap | all | 1296 | 0 | 1.635e-08 | 4.38e-07 | 5.23e-07 |
| unordered | V2 | all | 1296 | 0.5 | 1 | 1 | 1 |
| unordered | P3_energy_lo | all | 1296 | 8 | 44 | 65 | 103 |
| unordered | P3_actions_lo | all | 1296 | 1 | 3.875 | 6 | 10 |
| unordered | P3_recharges_lo | p3_necessary_recharges | 582 | 0.03125 | 1 | 1 | 2 |
| delivery | p3_saving_vs_p2_returned | p3_saves_vs_p2_returned | 1203 | 0.03 | 9.25 | 21 | 43.75 |
| delivery | p3_saving_vs_p2_returned_rel | p3_saves_vs_p2_returned | 1203 | 0.0002553 | 0.1043 | 0.236 | 0.5152 |
| delivery | p3_saving_vs_p2_worst_bounded | all | 2 | 0 | 0 | 0 | 0 |
| delivery | p3_indep_lp_gap | all | 2016 | 0 | 6.731e-08 | 5.14e-07 | 8.49e-07 |
| delivery | V2 | all | 2016 | 0.5 | 1 | 1 | 1 |
| delivery | P3_energy_lo | all | 2016 | 16 | 76 | 106 | 154 |
| delivery | P3_actions_lo | all | 2016 | 2 | 6.25 | 9.022 | 13.03 |
| delivery | P3_recharges_lo | p3_necessary_recharges | 1585 | 0.03125 | 1 | 1.36 | 2.675 |
| restricted | p3_saving_vs_p2_returned | p3_saves_vs_p2_returned | 343 | 0.5 | 11.5 | 21 | 39 |
| restricted | p3_saving_vs_p2_returned_rel | p3_saves_vs_p2_returned | 343 | 0.009804 | 0.2333 | 0.4667 | 0.5676 |
| restricted | p3_saving_vs_p2_worst_bounded | all | 260 | 0 | 0 | 37.5 | 83.12 |
| restricted | p3_indep_lp_gap | all | 2001 | 0 | 1.4e-08 | 4.15e-07 | 7.73e-07 |
| restricted | V2 | all | 2001 | 0.2 | 1 | 1 | 1 |
| restricted | P3_energy_lo | all | 2001 | 8 | 27 | 46 | 81 |
| restricted | P3_actions_lo | all | 2001 | 1 | 2 | 4 | 8 |
| restricted | P3_recharges_lo | p3_necessary_recharges | 474 | 0.1 | 1 | 1 | 1.25 |

## Representative scenarios

### saving_vs_p2_returned #1: `F(at_B & F at_E)` from (E, 100) — flag at 4/4 batteries

| set | success | discounted | energy | actions | recharges |
|---|---|---|---|---|---|
| P3 | 1 | (0, 0.8574] | 32 | [4, ∞) | [0, ∞) |

### saving_vs_p2_returned #2: `!at_CH U at_A` from (CH2, 75) — flag at 4/4 batteries

| set | success | discounted | energy | actions | recharges |
|---|---|---|---|---|---|
| P3 | 1 | (0, 0.8145] | 50 | [5, ∞) | [1, ∞) |

### actions_unbounded_by_free_loop #1: `F(at_C & F(at_F & F at_CH))` from (F, 50) — flag at 4/4 batteries

| set | success | discounted | energy | actions | recharges |
|---|---|---|---|---|---|
| P3 | 1 | (0, 0.5688] | 154 | [12, ∞) | [2, ∞) |

### actions_unbounded_by_free_loop #2: `F(at_C & F(at_F & F at_CH))` from (G, 100) — flag at 4/4 batteries

| set | success | discounted | energy | actions | recharges |
|---|---|---|---|---|---|
| P3 | 1 | (0, 0.6302] | 139 | [10, ∞) | [1, ∞) |

### necessary_recharges #1: `F(at_A & F(at_F & F at_CH))` from (CH2, 25) — flag at 4/4 batteries

| set | success | discounted | energy | actions | recharges |
|---|---|---|---|---|---|
| P3 | 1 | (0, 0.5705] | 127.4 | [12.03, ∞) | [2.675, ∞) |

### necessary_recharges #2: `F(at_A & F(at_F & F at_CH))` from (G, 25) — flag at 4/4 batteries

| set | success | discounted | energy | actions | recharges |
|---|---|---|---|---|---|
| P3 | 1 | (0, 0.542] | 135.4 | [13.03, ∞) | [2.675, ∞) |

