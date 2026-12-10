# Optimal policy-set search: grid_onediag.yaml, gamma 0.95

8820 scenarios (245 formulas x 9 locations x batteries [25, 50, 75, 100]); exact ranges over all optimal stationary randomized policies; 601 s on 22 workers. Notation: single value = fixed; [a, b] attained; (a = infimum not attained; ∞) = unbounded.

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

## P1 vs P2: success (% of comparative scenarios)

| family | battery | n | p1_success_all_lower | p1_success_some_lower | p1_success_never_lower | p1_tradeoff |
|---|---|---|---|---|---|---|
| all | all | 8193 | 22.57% | 0.01% | 77.42% | 22.57% |
| single | all | 288 | 13.89% | 0.0% | 86.11% | 13.89% |
| ordered | all | 2592 | 22.72% | 0.0% | 77.28% | 22.72% |
| unordered | all | 1296 | 18.29% | 0.0% | 81.71% | 18.29% |
| delivery | all | 2016 | 35.71% | 0.05% | 64.24% | 35.71% |
| restricted | all | 2001 | 13.14% | 0.0% | 86.86% | 13.14% |
| all | 25 | 2037 | 29.85% | 0.0% | 70.15% | 29.85% |
| all | 50 | 2052 | 19.79% | 0.0% | 80.21% | 19.79% |
| all | 75 | 2052 | 20.81% | 0.0% | 79.19% | 20.81% |
| all | 100 | 2052 | 19.88% | 0.05% | 80.07% | 19.88% |
| single | 25 | 72 | 22.22% | 0.0% | 77.78% | 22.22% |
| single | 50 | 72 | 11.11% | 0.0% | 88.89% | 11.11% |
| single | 75 | 72 | 11.11% | 0.0% | 88.89% | 11.11% |
| single | 100 | 72 | 11.11% | 0.0% | 88.89% | 11.11% |
| ordered | 25 | 648 | 30.56% | 0.0% | 69.44% | 30.56% |
| ordered | 50 | 648 | 19.44% | 0.0% | 80.56% | 19.44% |
| ordered | 75 | 648 | 21.45% | 0.0% | 78.55% | 21.45% |
| ordered | 100 | 648 | 19.44% | 0.0% | 80.56% | 19.44% |
| unordered | 25 | 324 | 25.93% | 0.0% | 74.07% | 25.93% |
| unordered | 50 | 324 | 16.67% | 0.0% | 83.33% | 16.67% |
| unordered | 75 | 324 | 15.74% | 0.0% | 84.26% | 15.74% |
| unordered | 100 | 324 | 14.81% | 0.0% | 85.19% | 14.81% |
| delivery | 25 | 504 | 42.26% | 0.0% | 57.74% | 42.26% |
| delivery | 50 | 504 | 31.94% | 0.0% | 68.06% | 31.94% |
| delivery | 75 | 504 | 34.52% | 0.0% | 65.48% | 34.52% |
| delivery | 100 | 504 | 34.13% | 0.2% | 65.67% | 34.13% |
| restricted | 25 | 489 | 19.84% | 0.0% | 80.16% | 19.84% |
| restricted | 50 | 504 | 11.31% | 0.0% | 88.69% | 11.31% |
| restricted | 75 | 504 | 10.91% | 0.0% | 89.09% | 10.91% |
| restricted | 100 | 504 | 10.71% | 0.0% | 89.29% | 10.71% |

## P1 / P4: energy (% of comparative scenarios)

| family | battery | n | p1_energy_variable | p4_saving_material | p1_actions_variable | p1_recharges_variable | p1_recharges |
|---|---|---|---|---|---|---|---|
| all | all | 8193 | 44.2% | 41.14% | 5.72% | 5.71% | 44.26% |
| single | all | 288 | 30.56% | 30.56% | 1.74% | 1.74% | 18.75% |
| ordered | all | 2592 | 49.31% | 47.03% | 6.21% | 6.21% | 47.99% |
| unordered | all | 1296 | 44.44% | 43.21% | 4.17% | 4.09% | 38.89% |
| delivery | all | 2016 | 61.46% | 52.88% | 10.66% | 10.66% | 71.63% |
| restricted | all | 2001 | 21.99% | 21.89% | 1.7% | 1.7% | 18.99% |
| all | 25 | 2037 | 43.3% | 40.06% | 11.49% | 11.49% | 81.98% |
| all | 50 | 2052 | 42.11% | 38.65% | 6.92% | 6.97% | 57.31% |
| all | 75 | 2052 | 42.45% | 39.04% | 3.36% | 3.36% | 27.63% |
| all | 100 | 2052 | 48.93% | 46.83% | 1.17% | 1.07% | 10.38% |
| single | 25 | 72 | 22.22% | 22.22% | 6.94% | 6.94% | 55.56% |
| single | 50 | 72 | 25.0% | 25.0% | 0.0% | 0.0% | 19.44% |
| single | 75 | 72 | 36.11% | 36.11% | 0.0% | 0.0% | 0.0% |
| single | 100 | 72 | 38.89% | 38.89% | 0.0% | 0.0% | 0.0% |
| ordered | 25 | 648 | 51.7% | 50.0% | 14.35% | 14.35% | 91.2% |
| ordered | 50 | 648 | 46.76% | 44.14% | 7.72% | 7.72% | 65.59% |
| ordered | 75 | 648 | 43.36% | 40.43% | 2.16% | 2.16% | 27.93% |
| ordered | 100 | 648 | 55.4% | 53.55% | 0.62% | 0.62% | 7.25% |
| unordered | 25 | 324 | 43.52% | 41.98% | 9.88% | 9.88% | 85.49% |
| unordered | 50 | 324 | 40.12% | 38.27% | 5.56% | 5.86% | 54.01% |
| unordered | 75 | 324 | 42.28% | 41.05% | 0.62% | 0.62% | 14.2% |
| unordered | 100 | 324 | 51.85% | 51.54% | 0.62% | 0.0% | 1.85% |
| delivery | 25 | 504 | 61.11% | 51.39% | 14.68% | 14.68% | 99.4% |
| delivery | 50 | 504 | 64.48% | 54.96% | 14.09% | 14.09% | 90.08% |
| delivery | 75 | 504 | 59.72% | 50.6% | 10.32% | 10.32% | 65.28% |
| delivery | 100 | 504 | 60.52% | 54.56% | 3.57% | 3.57% | 31.75% |
| restricted | 25 | 489 | 16.77% | 16.56% | 6.13% | 6.13% | 53.37% |
| restricted | 50 | 504 | 17.46% | 17.46% | 0.6% | 0.6% | 21.43% |
| restricted | 75 | 504 | 25.0% | 24.8% | 0.2% | 0.2% | 2.18% |
| restricted | 100 | 504 | 28.57% | 28.57% | 0.0% | 0.0% | 0.0% |

## P2: unboundedness (% of comparative scenarios)

| family | battery | n | p2_energy_unbounded | p2_actions_unbounded | p2_recharges_unbounded | p2_all_unbounded | p2_energy_unbounded_by_energy_cycle | p2_necessary_recharges |
|---|---|---|---|---|---|---|---|---|
| all | all | 8193 | 95.91% | 96.01% | 96.01% | 95.91% | 95.91% | 48.57% |
| single | all | 288 | 93.06% | 93.06% | 93.06% | 93.06% | 93.06% | 22.22% |
| ordered | all | 2592 | 98.96% | 98.96% | 98.96% | 98.96% | 98.96% | 52.85% |
| unordered | all | 1296 | 97.99% | 97.99% | 97.99% | 97.99% | 97.99% | 41.98% |
| delivery | all | 2016 | 99.9% | 99.9% | 99.9% | 99.9% | 99.9% | 76.98% |
| restricted | all | 2001 | 87.01% | 87.41% | 87.41% | 87.01% | 87.01% | 22.44% |
| all | 25 | 2037 | 90.57% | 90.67% | 90.67% | 90.57% | 90.57% | 85.42% |
| all | 50 | 2052 | 96.2% | 96.3% | 96.3% | 96.2% | 96.2% | 62.28% |
| all | 75 | 2052 | 98.0% | 98.1% | 98.1% | 98.0% | 98.0% | 32.85% |
| all | 100 | 2052 | 98.83% | 98.93% | 98.93% | 98.83% | 98.83% | 13.99% |
| single | 25 | 72 | 77.78% | 77.78% | 77.78% | 77.78% | 77.78% | 63.89% |
| single | 50 | 72 | 94.44% | 94.44% | 94.44% | 94.44% | 94.44% | 25.0% |
| single | 75 | 72 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 0.0% |
| single | 100 | 72 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 0.0% |
| ordered | 25 | 648 | 96.45% | 96.45% | 96.45% | 96.45% | 96.45% | 93.21% |
| ordered | 50 | 648 | 99.38% | 99.38% | 99.38% | 99.38% | 99.38% | 71.6% |
| ordered | 75 | 648 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 35.8% |
| ordered | 100 | 648 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 10.8% |
| unordered | 25 | 324 | 93.21% | 93.21% | 93.21% | 93.21% | 93.21% | 89.2% |
| unordered | 50 | 324 | 98.77% | 98.77% | 98.77% | 98.77% | 98.77% | 59.88% |
| unordered | 75 | 324 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 16.98% |
| unordered | 100 | 324 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 1.85% |
| delivery | 25 | 504 | 99.6% | 99.6% | 99.6% | 99.6% | 99.6% | 99.6% |
| delivery | 50 | 504 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 92.86% |
| delivery | 75 | 504 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 74.01% |
| delivery | 100 | 504 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 41.47% |
| restricted | 25 | 489 | 73.62% | 74.03% | 74.03% | 73.62% | 73.62% | 61.15% |
| restricted | 50 | 504 | 86.9% | 87.3% | 87.3% | 86.9% | 86.9% | 26.59% |
| restricted | 75 | 504 | 91.87% | 92.26% | 92.26% | 91.87% | 91.87% | 2.78% |
| restricted | 100 | 504 | 95.24% | 95.63% | 95.63% | 95.24% | 95.24% | 0.4% |

## P3 (% of comparative scenarios)

| family | battery | n | p3_removes_energy_variability | p3_keeps_unbounded | p3_actions_unbounded | p3_recharges_unbounded | p3_unbounded_only_free_self_loop | p3_fully_determined |
|---|---|---|---|---|---|---|---|---|
| all | all | 8193 | 96.88% | 80.35% | 80.45% | 80.45% | 80.45% | 19.55% |
| single | all | 288 | 94.1% | 60.07% | 60.07% | 60.07% | 60.07% | 39.93% |
| ordered | all | 2592 | 99.07% | 87.65% | 87.65% | 87.65% | 87.65% | 12.35% |
| unordered | all | 1296 | 98.23% | 82.64% | 82.64% | 82.64% | 82.64% | 17.36% |
| delivery | all | 2016 | 99.9% | 94.15% | 94.15% | 94.15% | 94.15% | 5.85% |
| restricted | all | 2001 | 90.5% | 58.42% | 58.82% | 58.82% | 58.82% | 41.18% |
| all | 25 | 2037 | 90.57% | 88.71% | 88.81% | 88.81% | 88.81% | 11.19% |
| all | 50 | 2052 | 98.0% | 83.43% | 83.53% | 83.53% | 83.53% | 16.47% |
| all | 75 | 2052 | 99.27% | 76.9% | 77.0% | 77.0% | 77.0% | 23.0% |
| all | 100 | 2052 | 99.61% | 72.42% | 72.51% | 72.51% | 72.51% | 27.49% |
| single | 25 | 72 | 77.78% | 72.22% | 72.22% | 72.22% | 72.22% | 27.78% |
| single | 50 | 72 | 98.61% | 62.5% | 62.5% | 62.5% | 62.5% | 37.5% |
| single | 75 | 72 | 100.0% | 52.78% | 52.78% | 52.78% | 52.78% | 47.22% |
| single | 100 | 72 | 100.0% | 52.78% | 52.78% | 52.78% | 52.78% | 47.22% |
| ordered | 25 | 648 | 96.45% | 95.52% | 95.52% | 95.52% | 95.52% | 4.48% |
| ordered | 50 | 648 | 99.85% | 90.9% | 90.9% | 90.9% | 90.9% | 9.1% |
| ordered | 75 | 648 | 100.0% | 84.88% | 84.88% | 84.88% | 84.88% | 15.12% |
| ordered | 100 | 648 | 100.0% | 79.32% | 79.32% | 79.32% | 79.32% | 20.68% |
| unordered | 25 | 324 | 93.21% | 91.98% | 91.98% | 91.98% | 91.98% | 8.02% |
| unordered | 50 | 324 | 99.69% | 87.04% | 87.04% | 87.04% | 87.04% | 12.96% |
| unordered | 75 | 324 | 100.0% | 79.01% | 79.01% | 79.01% | 79.01% | 20.99% |
| unordered | 100 | 324 | 100.0% | 72.53% | 72.53% | 72.53% | 72.53% | 27.47% |
| delivery | 25 | 504 | 99.6% | 99.6% | 99.6% | 99.6% | 99.6% | 0.4% |
| delivery | 50 | 504 | 100.0% | 97.42% | 97.42% | 97.42% | 97.42% | 2.58% |
| delivery | 75 | 504 | 100.0% | 92.26% | 92.26% | 92.26% | 92.26% | 7.74% |
| delivery | 100 | 504 | 100.0% | 87.3% | 87.3% | 87.3% | 87.3% | 12.7% |
| restricted | 25 | 489 | 73.62% | 68.71% | 69.12% | 69.12% | 69.12% | 30.88% |
| restricted | 50 | 504 | 92.46% | 60.52% | 60.91% | 60.91% | 60.91% | 39.09% |
| restricted | 75 | 504 | 97.02% | 53.37% | 53.77% | 53.77% | 53.77% | 46.23% |
| restricted | 100 | 504 | 98.41% | 51.39% | 51.79% | 51.79% | 51.79% | 48.21% |

## Discounted reachability (% of comparative scenarios)

| family | battery | n | p2_disc_inf_zero | p2_disc_inf_unattained | p3_disc_inf_unattained |
|---|---|---|---|---|---|
| all | all | 8193 | 95.89% | 96.01% | 80.45% |
| single | all | 288 | 92.71% | 93.06% | 60.07% |
| ordered | all | 2592 | 98.92% | 98.96% | 87.65% |
| unordered | all | 1296 | 97.92% | 97.99% | 82.64% |
| delivery | all | 2016 | 99.9% | 99.9% | 94.15% |
| restricted | all | 2001 | 87.06% | 87.41% | 58.82% |
| all | 25 | 2037 | 90.67% | 90.67% | 88.81% |
| all | 50 | 2052 | 96.3% | 96.3% | 83.53% |
| all | 75 | 2052 | 97.71% | 98.1% | 77.0% |
| all | 100 | 2052 | 98.83% | 98.93% | 72.51% |
| single | 25 | 72 | 77.78% | 77.78% | 72.22% |
| single | 50 | 72 | 94.44% | 94.44% | 62.5% |
| single | 75 | 72 | 98.61% | 100.0% | 52.78% |
| single | 100 | 72 | 100.0% | 100.0% | 52.78% |
| ordered | 25 | 648 | 96.45% | 96.45% | 95.52% |
| ordered | 50 | 648 | 99.38% | 99.38% | 90.9% |
| ordered | 75 | 648 | 99.85% | 100.0% | 84.88% |
| ordered | 100 | 648 | 100.0% | 100.0% | 79.32% |
| unordered | 25 | 324 | 93.21% | 93.21% | 91.98% |
| unordered | 50 | 324 | 98.77% | 98.77% | 87.04% |
| unordered | 75 | 324 | 99.69% | 100.0% | 79.01% |
| unordered | 100 | 324 | 100.0% | 100.0% | 72.53% |
| delivery | 25 | 504 | 99.6% | 99.6% | 99.6% |
| delivery | 50 | 504 | 100.0% | 100.0% | 97.42% |
| delivery | 75 | 504 | 100.0% | 100.0% | 92.26% |
| delivery | 100 | 504 | 100.0% | 100.0% | 87.3% |
| restricted | 25 | 489 | 74.03% | 74.03% | 69.12% |
| restricted | 50 | 504 | 87.3% | 87.3% | 60.91% |
| restricted | 75 | 504 | 91.27% | 92.26% | 53.77% |
| restricted | 100 | 504 | 95.24% | 95.63% | 51.79% |

## Combined (% of comparative scenarios)

| family | battery | n | all_differences |
|---|---|---|---|
| all | all | 8193 | 10.46% |
| single | all | 288 | 3.12% |
| ordered | all | 2592 | 10.57% |
| unordered | all | 1296 | 7.48% |
| delivery | all | 2016 | 21.18% |
| restricted | all | 2001 | 2.5% |
| all | 25 | 2037 | 16.05% |
| all | 50 | 2052 | 9.45% |
| all | 75 | 2052 | 7.89% |
| all | 100 | 2052 | 8.48% |
| single | 25 | 72 | 6.94% |
| single | 50 | 72 | 0.0% |
| single | 75 | 72 | 2.78% |
| single | 100 | 72 | 2.78% |
| ordered | 25 | 648 | 18.52% |
| ordered | 50 | 648 | 8.8% |
| ordered | 75 | 648 | 6.48% |
| ordered | 100 | 648 | 8.49% |
| unordered | 25 | 324 | 12.35% |
| unordered | 50 | 324 | 6.17% |
| unordered | 75 | 324 | 5.25% |
| unordered | 100 | 324 | 6.17% |
| delivery | 25 | 504 | 26.19% |
| delivery | 50 | 504 | 22.62% |
| delivery | 75 | 504 | 18.25% |
| delivery | 100 | 504 | 17.66% |
| restricted | 25 | 489 | 6.13% |
| restricted | 50 | 504 | 0.6% |
| restricted | 75 | 504 | 1.79% |
| restricted | 100 | 504 | 1.59% |

## Distributions

| family | quantity | condition | n | min | median | p90 | max |
|---|---|---|---|---|---|---|---|
| all | p1_success_gap_guaranteed | p1_success_all_lower | 1849 | 0.0004688 | 0.03 | 0.0591 | 0.2 |
| all | p1_success_gap_worst | p1_success_some_lower | 1 | 0.03 | 0.03 | 0.03 | 0.03 |
| all | p4_saving | p1_energy_variable | 3621 | 0.03075 | 7 | 21 | 59.28 |
| all | p4_saving_rel | p1_energy_variable | 3621 | 0.0004198 | 0.1346 | 0.3864 | 0.5676 |
| all | P2_actions_lo | all | 8193 | 1 | 4 | 7 | 13 |
| all | P1_actions_hi | all | 8193 | 1 | 3.852 | 6.97 | 12 |
| all | P2_recharges_lo | all | 8193 | 0 | 0 | 1 | 2 |
| all | P2_energy_lo | all | 8193 | 8 | 46 | 85 | 154 |
| all | P1_energy_hi | all | 8193 | 8 | 50 | 90 | 171 |
| single | p1_success_gap_guaranteed | p1_success_all_lower | 40 | 0.015 | 0.03 | 0.03 | 0.03 |
| single | p4_saving | p1_energy_variable | 88 | 1.5 | 7 | 21 | 24 |
| single | p4_saving_rel | p1_energy_variable | 88 | 0.03333 | 0.2333 | 0.5676 | 0.5676 |
| single | P2_actions_lo | all | 288 | 1 | 2 | 4 | 6 |
| single | P1_actions_hi | all | 288 | 1 | 2 | 3.5 | 5 |
| single | P2_recharges_lo | all | 288 | 0 | 0 | 1 | 1 |
| single | P2_energy_lo | all | 288 | 8 | 27 | 45 | 60 |
| single | P1_energy_hi | all | 288 | 8 | 30 | 50 | 74 |
| ordered | p1_success_gap_guaranteed | p1_success_all_lower | 589 | 0.0009375 | 0.03 | 0.0591 | 0.125 |
| ordered | p4_saving | p1_energy_variable | 1278 | 0.12 | 7 | 21.57 | 44.66 |
| ordered | p4_saving_rel | p1_energy_variable | 1278 | 0.00171 | 0.1346 | 0.3721 | 0.5676 |
| ordered | P2_actions_lo | all | 2592 | 1 | 4 | 7 | 10.27 |
| ordered | P1_actions_hi | all | 2592 | 1 | 4 | 6 | 9.28 |
| ordered | P2_recharges_lo | all | 2592 | 0 | 0.2 | 1 | 1.469 |
| ordered | P2_energy_lo | all | 2592 | 8 | 52 | 79 | 117 |
| ordered | P1_energy_hi | all | 2592 | 8 | 53.36 | 85.94 | 135.1 |
| unordered | p1_success_gap_guaranteed | p1_success_all_lower | 237 | 0.006 | 0.03 | 0.03 | 0.0591 |
| unordered | p4_saving | p1_energy_variable | 576 | 0.375 | 10 | 21 | 31.5 |
| unordered | p4_saving_rel | p1_energy_variable | 576 | 0.004167 | 0.185 | 0.3866 | 0.5676 |
| unordered | P2_actions_lo | all | 1296 | 1 | 3.5 | 6 | 9 |
| unordered | P1_actions_hi | all | 1296 | 1 | 3 | 5 | 9 |
| unordered | P2_recharges_lo | all | 1296 | 0 | 0 | 1 | 1 |
| unordered | P2_energy_lo | all | 1296 | 8 | 44 | 65 | 103 |
| unordered | P1_energy_hi | all | 1296 | 8 | 45 | 74 | 121.8 |
| delivery | p1_success_gap_guaranteed | p1_success_all_lower | 720 | 0.0004688 | 0.03 | 0.0591 | 0.125 |
| delivery | p1_success_gap_worst | p1_success_some_lower | 1 | 0.03 | 0.03 | 0.03 | 0.03 |
| delivery | p4_saving | p1_energy_variable | 1239 | 0.03075 | 7 | 24.5 | 59.28 |
| delivery | p4_saving_rel | p1_energy_variable | 1239 | 0.0004198 | 0.1022 | 0.313 | 0.5122 |
| delivery | P2_actions_lo | all | 2016 | 2 | 6 | 9 | 13 |
| delivery | P1_actions_hi | all | 2016 | 2 | 5.998 | 8.111 | 12 |
| delivery | P2_recharges_lo | all | 2016 | 0 | 1 | 1.15 | 2 |
| delivery | P2_energy_lo | all | 2016 | 16 | 76 | 106 | 154 |
| delivery | P1_energy_hi | all | 2016 | 16 | 79.06 | 111.8 | 171 |
| restricted | p1_success_gap_guaranteed | p1_success_all_lower | 263 | 0.0075 | 0.03 | 0.03 | 0.2 |
| restricted | p4_saving | p1_energy_variable | 440 | 0.75 | 7 | 21 | 24 |
| restricted | p4_saving_rel | p1_energy_variable | 440 | 0.01484 | 0.2333 | 0.5676 | 0.5676 |
| restricted | P2_actions_lo | all | 2001 | 1 | 2 | 4 | 7 |
| restricted | P1_actions_hi | all | 2001 | 1 | 2 | 3.75 | 6 |
| restricted | P2_recharges_lo | all | 2001 | 0 | 0 | 1 | 1.125 |
| restricted | P2_energy_lo | all | 2001 | 8 | 27 | 46 | 81 |
| restricted | P1_energy_hi | all | 2001 | 8 | 30 | 50 | 82 |

## Representative scenarios

### success_sacrifice #1: `F(at_D & F(at_CH2 & F at_CH))` from (CH2, 100) — flag at 4/4 batteries

| set | success | discounted | energy | actions | recharges |
|---|---|---|---|---|---|
| P1 | 0.9127 | 0.7062 | 89.96 | 4.851 | 0 |
| P2 | 1 | (0, 0.6462] | [106.8, ∞) | [8.52, ∞) | [0.52, ∞) |
| P3 | 1 | (0, 0.6462] | 106.8 | [8.52, ∞) | [0.52, ∞) |
| P4 | 0.9127 | 0.7062 | 89.96 | 4.851 | 0 |

### success_sacrifice #2: `F(at_A & F(at_CH2 & F at_CH))` from (G, 25) — flag at 4/4 batteries

| set | success | discounted | energy | actions | recharges |
|---|---|---|---|---|---|
| P1 | 0.9127 | 0.5752 | [85.38, 104.5] | [8.761, 8.791] | [0.97, 1] |
| P2 | 1 | (0, 0.5133] | [130, ∞) | [13, ∞) | [2, ∞) |
| P3 | 1 | (0, 0.5133] | 130 | [13, ∞) | [2, ∞) |
| P4 | 0.9127 | 0.5752 | 85.38 | 8.761 | 0.97 |

### p4_energy_saving #1: `F(at_A & F at_CH)` from (B, 25) — flag at 4/4 batteries

| set | success | discounted | energy | actions | recharges |
|---|---|---|---|---|---|
| P1 | 1 | 0.7351 | [40, 82] | 6 | 1 |
| P2 | 1 | (0, 0.7351] | [40, ∞) | [6, ∞) | [1, ∞) |
| P3 | 1 | (0, 0.7351] | 40 | [6, ∞) | [1, ∞) |
| P4 | 1 | 0.7351 | 40 | 6 | 1 |

### p4_energy_saving #2: `F(at_B & F(at_A & F at_CH))` from (B, 25) — flag at 4/4 batteries

| set | success | discounted | energy | actions | recharges |
|---|---|---|---|---|---|
| P1 | 1 | 0.7351 | [40, 82] | 6 | 1 |
| P2 | 1 | (0, 0.7351] | [40, ∞) | [6, ∞) | [1, ∞) |
| P3 | 1 | (0, 0.7351] | 40 | [6, ∞) | [1, ∞) |
| P4 | 1 | 0.7351 | 40 | 6 | 1 |

### p3_resolves_p2 #1: `F at_A` from (B, 100) — flag at 4/4 batteries

| set | success | discounted | energy | actions | recharges |
|---|---|---|---|---|---|
| P1 | 1 | 0.95 | 8 | 1 | 0 |
| P2 | 1 | (0, 0.95] | [8, ∞) | [1, ∞) | [0, ∞) |
| P3 | 1 | 0.95 | 8 | 1 | 0 |
| P4 | 1 | 0.95 | 8 | 1 | 0 |

### p3_resolves_p2 #2: `F at_A` from (D, 100) — flag at 4/4 batteries

| set | success | discounted | energy | actions | recharges |
|---|---|---|---|---|---|
| P1 | 1 | 0.95 | 15 | 1 | 0 |
| P2 | 1 | (0, 0.95] | [15, ∞) | [1, ∞) | [0, ∞) |
| P3 | 1 | 0.95 | 15 | 1 | 0 |
| P4 | 1 | 0.95 | 15 | 1 | 0 |

### p3_free_recharge_only #1: `F at_A` from (CH, 100) — flag at 4/4 batteries

| set | success | discounted | energy | actions | recharges |
|---|---|---|---|---|---|
| P1 | 1 | 0.9025 | [16, 37] | 2 | 0 |
| P2 | 1 | (0, 0.9025] | [16, ∞) | [2, ∞) | [0, ∞) |
| P3 | 1 | (0, 0.9025] | 16 | [2, ∞) | [0, ∞) |
| P4 | 1 | 0.9025 | 16 | 2 | 0 |

### p3_free_recharge_only #2: `F at_A` from (CH2, 100) — flag at 4/4 batteries

| set | success | discounted | energy | actions | recharges |
|---|---|---|---|---|---|
| P1 | 0.97 | 0.8317 | [33.07, 53.44] | 2.94 | 0 |
| P2 | 1 | (0, 0.8145] | [46, ∞) | [4, ∞) | [0, ∞) |
| P3 | 1 | (0, 0.8145] | 46 | [4, ∞) | [0, ∞) |
| P4 | 0.97 | 0.8317 | 33.07 | 2.94 | 0 |

### necessary_recharges #1: `F(at_B & F(at_F & F at_CH))` from (G, 25) — flag at 4/4 batteries

| set | success | discounted | energy | actions | recharges |
|---|---|---|---|---|---|
| P1 | 0.9655 | 0.6012 | 110.7 | 9.033 | 1.061 |
| P2 | 1 | (0, 0.5688] | [125, ∞) | [11, ∞) | [2, ∞) |
| P3 | 1 | (0, 0.5566] | 125 | [11.45, ∞) | [2.15, ∞) |
| P4 | 0.9655 | 0.6012 | 110.7 | 9.033 | 1.061 |

### necessary_recharges #2: `F(at_A & F(at_CH2 & F at_CH))` from (CH2, 25) — flag at 4/4 batteries

| set | success | discounted | energy | actions | recharges |
|---|---|---|---|---|---|
| P1 | 0.9127 | 0.6055 | [77.62, 96.78] | [7.761, 7.791] | [0.97, 1] |
| P2 | 1 | (0, 0.5404] | [122, ∞) | [12, ∞) | [2, ∞) |
| P3 | 1 | (0, 0.5404] | 122 | [12, ∞) | [2, ∞) |
| P4 | 0.9127 | 0.6055 | 77.62 | 7.761 | 0.97 |

### all_differences #1: `F(at_CH2 & F(at_A & F at_CH))` from (A, 75) — flag at 4/4 batteries

| set | success | discounted | energy | actions | recharges |
|---|---|---|---|---|---|
| P1 | 0.9409 | 0.593 | [77.82, 137.1] | [8.674, 8.734] | [0.9409, 1] |
| P2 | 1 | (0, 0.5688] | [108, ∞) | [11, ∞) | [1, ∞) |
| P3 | 1 | (0, 0.5688] | 108 | [11, ∞) | [1, ∞) |
| P4 | 0.9409 | 0.593 | 77.82 | 8.674 | 0.9409 |

### all_differences #2: `F(at_CH2 & F(at_A & F at_CH))` from (B, 50) — flag at 4/4 batteries

| set | success | discounted | energy | actions | recharges |
|---|---|---|---|---|---|
| P1 | 0.9409 | 0.6242 | [68.82, 108.3] | [7.674, 7.734] | [0.9409, 1] |
| P2 | 1 | (0, 0.5987] | [100, ∞) | [10, ∞) | [1, ∞) |
| P3 | 1 | (0, 0.5987] | 100 | [10, ∞) | [1, ∞) |
| P4 | 0.9409 | 0.6242 | 68.82 | 7.674 | 0.9409 |

