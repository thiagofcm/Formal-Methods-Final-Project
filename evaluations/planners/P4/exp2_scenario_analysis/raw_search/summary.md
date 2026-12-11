# Optimal policy-set search (P4, reward-based formulation): grid_onediag.yaml, gamma 0.95

8820 scenarios (245 formulas x 9 locations x batteries [25, 50, 75, 100]); exact ranges over all optimal stationary randomized policies; 401 s on 22 workers. Notation: single value = fixed; [a, b] attained; (a = infimum not attained; ∞) = unbounded.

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
Mask separation (no possible false optimal action): 8193 of 8193 comparative scenarios.

## P4: variability within the optimal set (% of comparative scenarios)

| family | battery | n | p4_success_variable | p4_energy_variable | p4_actions_variable | p4_recharges_variable |
|---|---|---|---|---|---|---|
| all | all | 8193 | 0.0% | 0.0% | 0.0% | 0.0% |
| single | all | 288 | 0.0% | 0.0% | 0.0% | 0.0% |
| ordered | all | 2592 | 0.0% | 0.0% | 0.0% | 0.0% |
| unordered | all | 1296 | 0.0% | 0.0% | 0.0% | 0.0% |
| delivery | all | 2016 | 0.0% | 0.0% | 0.0% | 0.0% |
| restricted | all | 2001 | 0.0% | 0.0% | 0.0% | 0.0% |
| all | 25 | 2037 | 0.0% | 0.0% | 0.0% | 0.0% |
| all | 50 | 2052 | 0.0% | 0.0% | 0.0% | 0.0% |
| all | 75 | 2052 | 0.0% | 0.0% | 0.0% | 0.0% |
| all | 100 | 2052 | 0.0% | 0.0% | 0.0% | 0.0% |
| single | 25 | 72 | 0.0% | 0.0% | 0.0% | 0.0% |
| single | 50 | 72 | 0.0% | 0.0% | 0.0% | 0.0% |
| single | 75 | 72 | 0.0% | 0.0% | 0.0% | 0.0% |
| single | 100 | 72 | 0.0% | 0.0% | 0.0% | 0.0% |
| ordered | 25 | 648 | 0.0% | 0.0% | 0.0% | 0.0% |
| ordered | 50 | 648 | 0.0% | 0.0% | 0.0% | 0.0% |
| ordered | 75 | 648 | 0.0% | 0.0% | 0.0% | 0.0% |
| ordered | 100 | 648 | 0.0% | 0.0% | 0.0% | 0.0% |
| unordered | 25 | 324 | 0.0% | 0.0% | 0.0% | 0.0% |
| unordered | 50 | 324 | 0.0% | 0.0% | 0.0% | 0.0% |
| unordered | 75 | 324 | 0.0% | 0.0% | 0.0% | 0.0% |
| unordered | 100 | 324 | 0.0% | 0.0% | 0.0% | 0.0% |
| delivery | 25 | 504 | 0.0% | 0.0% | 0.0% | 0.0% |
| delivery | 50 | 504 | 0.0% | 0.0% | 0.0% | 0.0% |
| delivery | 75 | 504 | 0.0% | 0.0% | 0.0% | 0.0% |
| delivery | 100 | 504 | 0.0% | 0.0% | 0.0% | 0.0% |
| restricted | 25 | 489 | 0.0% | 0.0% | 0.0% | 0.0% |
| restricted | 50 | 504 | 0.0% | 0.0% | 0.0% | 0.0% |
| restricted | 75 | 504 | 0.0% | 0.0% | 0.0% | 0.0% |
| restricted | 100 | 504 | 0.0% | 0.0% | 0.0% | 0.0% |

## P4: lexicographic trade-offs (% of comparative scenarios)

| family | battery | n | p4_energy_actions_tradeoff | p4_energy_success_tradeoff |
|---|---|---|---|---|
| all | all | 8193 | 0.0% | 0.0% |
| single | all | 288 | 0.0% | 0.0% |
| ordered | all | 2592 | 0.0% | 0.0% |
| unordered | all | 1296 | 0.0% | 0.0% |
| delivery | all | 2016 | 0.0% | 0.0% |
| restricted | all | 2001 | 0.0% | 0.0% |
| all | 25 | 2037 | 0.0% | 0.0% |
| all | 50 | 2052 | 0.0% | 0.0% |
| all | 75 | 2052 | 0.0% | 0.0% |
| all | 100 | 2052 | 0.0% | 0.0% |
| single | 25 | 72 | 0.0% | 0.0% |
| single | 50 | 72 | 0.0% | 0.0% |
| single | 75 | 72 | 0.0% | 0.0% |
| single | 100 | 72 | 0.0% | 0.0% |
| ordered | 25 | 648 | 0.0% | 0.0% |
| ordered | 50 | 648 | 0.0% | 0.0% |
| ordered | 75 | 648 | 0.0% | 0.0% |
| ordered | 100 | 648 | 0.0% | 0.0% |
| unordered | 25 | 324 | 0.0% | 0.0% |
| unordered | 50 | 324 | 0.0% | 0.0% |
| unordered | 75 | 324 | 0.0% | 0.0% |
| unordered | 100 | 324 | 0.0% | 0.0% |
| delivery | 25 | 504 | 0.0% | 0.0% |
| delivery | 50 | 504 | 0.0% | 0.0% |
| delivery | 75 | 504 | 0.0% | 0.0% |
| delivery | 100 | 504 | 0.0% | 0.0% |
| restricted | 25 | 489 | 0.0% | 0.0% |
| restricted | 50 | 504 | 0.0% | 0.0% |
| restricted | 75 | 504 | 0.0% | 0.0% |
| restricted | 100 | 504 | 0.0% | 0.0% |

## P4: recharges, risk and boundedness (% of comparative scenarios)

| family | battery | n | p4_recharges | p4_necessary_recharges | p4_success_below_one | p4_bounded |
|---|---|---|---|---|---|---|
| all | all | 8193 | 44.25% | 44.25% | 28.5% | 100.0% |
| single | all | 288 | 18.75% | 18.75% | 19.79% | 100.0% |
| ordered | all | 2592 | 47.99% | 47.99% | 28.28% | 100.0% |
| unordered | all | 1296 | 38.81% | 38.81% | 24.15% | 100.0% |
| delivery | all | 2016 | 71.63% | 71.63% | 40.38% | 100.0% |
| restricted | all | 2001 | 18.99% | 18.99% | 20.89% | 100.0% |
| all | 25 | 2037 | 81.98% | 81.98% | 52.82% | 100.0% |
| all | 50 | 2052 | 57.26% | 57.26% | 20.57% | 100.0% |
| all | 75 | 2052 | 27.63% | 27.63% | 20.91% | 100.0% |
| all | 100 | 2052 | 10.38% | 10.38% | 19.88% | 100.0% |
| single | 25 | 72 | 55.56% | 55.56% | 45.83% | 100.0% |
| single | 50 | 72 | 19.44% | 19.44% | 11.11% | 100.0% |
| single | 75 | 72 | 0.0% | 0.0% | 11.11% | 100.0% |
| single | 100 | 72 | 0.0% | 0.0% | 11.11% | 100.0% |
| ordered | 25 | 648 | 91.2% | 91.2% | 52.78% | 100.0% |
| ordered | 50 | 648 | 65.59% | 65.59% | 19.44% | 100.0% |
| ordered | 75 | 648 | 27.93% | 27.93% | 21.45% | 100.0% |
| ordered | 100 | 648 | 7.25% | 7.25% | 19.44% | 100.0% |
| unordered | 25 | 324 | 85.49% | 85.49% | 49.38% | 100.0% |
| unordered | 50 | 324 | 53.7% | 53.7% | 16.67% | 100.0% |
| unordered | 75 | 324 | 14.2% | 14.2% | 15.74% | 100.0% |
| unordered | 100 | 324 | 1.85% | 1.85% | 14.81% | 100.0% |
| delivery | 25 | 504 | 99.4% | 99.4% | 60.91% | 100.0% |
| delivery | 50 | 504 | 90.08% | 90.08% | 31.94% | 100.0% |
| delivery | 75 | 504 | 65.28% | 65.28% | 34.52% | 100.0% |
| delivery | 100 | 504 | 31.75% | 31.75% | 34.13% | 100.0% |
| restricted | 25 | 489 | 53.37% | 53.37% | 47.85% | 100.0% |
| restricted | 50 | 504 | 21.43% | 21.43% | 14.48% | 100.0% |
| restricted | 75 | 504 | 2.18% | 2.18% | 11.31% | 100.0% |
| restricted | 100 | 504 | 0.0% | 0.0% | 10.71% | 100.0% |

## P4 vs P1: energy saved (% of comparative scenarios)

| family | battery | n | p4_saves_vs_p1_returned | p4_saves_material_vs_p1_returned | p1_returned_energy_optimal | p4_saves_vs_p1_worst | p4_saves_material_vs_p1_worst | p4_success_differs_p1_returned |
|---|---|---|---|---|---|---|---|---|
| all | all | 8193 | 20.73% | 19.74% | 79.27% | 44.2% | 41.14% | 0.01% |
| single | all | 288 | 11.81% | 11.81% | 88.19% | 30.56% | 30.56% | 0.0% |
| ordered | all | 2592 | 23.42% | 22.22% | 76.58% | 49.31% | 47.03% | 0.0% |
| unordered | all | 1296 | 19.68% | 18.83% | 80.32% | 44.44% | 43.21% | 0.0% |
| delivery | all | 2016 | 30.9% | 28.97% | 69.1% | 61.46% | 52.88% | 0.05% |
| restricted | all | 2001 | 8.95% | 8.95% | 91.05% | 21.99% | 21.89% | 0.0% |
| all | 25 | 2037 | 16.84% | 15.95% | 83.16% | 43.3% | 40.06% | 0.0% |
| all | 50 | 2052 | 20.27% | 19.01% | 79.73% | 42.11% | 38.65% | 0.0% |
| all | 75 | 2052 | 22.17% | 21.49% | 77.83% | 42.45% | 39.04% | 0.0% |
| all | 100 | 2052 | 23.59% | 22.47% | 76.41% | 48.93% | 46.83% | 0.05% |
| single | 25 | 72 | 5.56% | 5.56% | 94.44% | 22.22% | 22.22% | 0.0% |
| single | 50 | 72 | 12.5% | 12.5% | 87.5% | 25.0% | 25.0% | 0.0% |
| single | 75 | 72 | 15.28% | 15.28% | 84.72% | 36.11% | 36.11% | 0.0% |
| single | 100 | 72 | 13.89% | 13.89% | 86.11% | 38.89% | 38.89% | 0.0% |
| ordered | 25 | 648 | 19.75% | 18.52% | 80.25% | 51.7% | 50.0% | 0.0% |
| ordered | 50 | 648 | 23.46% | 22.07% | 76.54% | 46.76% | 44.14% | 0.0% |
| ordered | 75 | 648 | 24.07% | 23.46% | 75.93% | 43.36% | 40.43% | 0.0% |
| ordered | 100 | 648 | 26.39% | 24.85% | 73.61% | 55.4% | 53.55% | 0.0% |
| unordered | 25 | 324 | 14.51% | 12.96% | 85.49% | 43.52% | 41.98% | 0.0% |
| unordered | 50 | 324 | 17.28% | 16.36% | 82.72% | 40.12% | 38.27% | 0.0% |
| unordered | 75 | 324 | 21.6% | 21.3% | 78.4% | 42.28% | 41.05% | 0.0% |
| unordered | 100 | 324 | 25.31% | 24.69% | 74.69% | 51.85% | 51.54% | 0.0% |
| delivery | 25 | 504 | 27.78% | 26.79% | 72.22% | 61.11% | 51.39% | 0.0% |
| delivery | 50 | 504 | 31.15% | 28.37% | 68.85% | 64.48% | 54.96% | 0.0% |
| delivery | 75 | 504 | 32.34% | 30.56% | 67.66% | 59.72% | 50.6% | 0.0% |
| delivery | 100 | 504 | 32.34% | 30.16% | 67.66% | 60.52% | 54.56% | 0.2% |
| restricted | 25 | 489 | 4.91% | 4.91% | 95.09% | 16.77% | 16.56% | 0.0% |
| restricted | 50 | 504 | 8.33% | 8.33% | 91.67% | 17.46% | 17.46% | 0.0% |
| restricted | 75 | 504 | 10.91% | 10.91% | 89.09% | 25.0% | 24.8% | 0.0% |
| restricted | 100 | 504 | 11.51% | 11.51% | 88.49% | 28.57% | 28.57% | 0.0% |

## Distributions

| family | quantity | condition | n | min | median | p90 | max |
|---|---|---|---|---|---|---|---|
| all | p4_saving_vs_p1_returned | p4_saves_vs_p1_returned | 1698 | 0.12 | 7 | 21 | 42 |
| all | p4_saving_vs_p1_returned_rel | p4_saves_vs_p1_returned | 1698 | 0.00171 | 0.1167 | 0.3864 | 0.5676 |
| all | p4_saving_vs_p1_worst | p4_saves_vs_p1_worst | 3621 | 0.03075 | 7 | 21 | 59.28 |
| all | p4_saving_vs_p1_worst_rel | p4_saves_vs_p1_worst | 3621 | 0.0004198 | 0.1346 | 0.3864 | 0.5676 |
| all | V_star | all | 8193 | 0.1548 | 0.8574 | 1 | 1 |
| all | P4_energy_lo | all | 8193 | 8 | 45 | 82.54 | 155.1 |
| all | P4_actions_lo | all | 8193 | 1 | 3.852 | 6.97 | 12 |
| all | P4_recharges_lo | p4_necessary_recharges | 3625 | 0.02 | 1 | 1 | 2 |
| single | p4_saving_vs_p1_returned | p4_saves_vs_p1_returned | 34 | 3.5 | 7 | 21 | 21 |
| single | p4_saving_vs_p1_returned_rel | p4_saves_vs_p1_returned | 34 | 0.07216 | 0.2333 | 0.5676 | 0.5676 |
| single | p4_saving_vs_p1_worst | p4_saves_vs_p1_worst | 88 | 1.5 | 7 | 21 | 24 |
| single | p4_saving_vs_p1_worst_rel | p4_saves_vs_p1_worst | 88 | 0.03333 | 0.2333 | 0.5676 | 0.5676 |
| single | V_star | all | 288 | 0.4287 | 0.95 | 1 | 1 |
| single | P4_energy_lo | all | 288 | 8 | 23.06 | 44 | 60 |
| single | P4_actions_lo | all | 288 | 1 | 2 | 3.5 | 5 |
| single | P4_recharges_lo | p4_necessary_recharges | 54 | 0.25 | 0.97 | 1 | 1 |
| ordered | p4_saving_vs_p1_returned | p4_saves_vs_p1_returned | 607 | 0.12 | 7 | 21 | 42 |
| ordered | p4_saving_vs_p1_returned_rel | p4_saves_vs_p1_returned | 607 | 0.00171 | 0.1176 | 0.35 | 0.5676 |
| ordered | p4_saving_vs_p1_worst | p4_saves_vs_p1_worst | 1278 | 0.12 | 7 | 21.57 | 44.66 |
| ordered | p4_saving_vs_p1_worst_rel | p4_saves_vs_p1_worst | 1278 | 0.00171 | 0.1346 | 0.3721 | 0.5676 |
| ordered | V_star | all | 2592 | 0.3443 | 0.8574 | 0.95 | 1 |
| ordered | P4_energy_lo | all | 2592 | 8 | 47.61 | 75 | 120 |
| ordered | P4_actions_lo | all | 2592 | 1 | 4 | 6 | 9.28 |
| ordered | P4_recharges_lo | p4_necessary_recharges | 1244 | 0.025 | 1 | 1 | 1.625 |
| unordered | p4_saving_vs_p1_returned | p4_saves_vs_p1_returned | 255 | 0.48 | 7 | 21 | 28.5 |
| unordered | p4_saving_vs_p1_returned_rel | p4_saves_vs_p1_returned | 255 | 0.009736 | 0.1522 | 0.3864 | 0.5676 |
| unordered | p4_saving_vs_p1_worst | p4_saves_vs_p1_worst | 576 | 0.375 | 10 | 21 | 31.5 |
| unordered | p4_saving_vs_p1_worst_rel | p4_saves_vs_p1_worst | 576 | 0.004167 | 0.185 | 0.3866 | 0.5676 |
| unordered | V_star | all | 1296 | 0.3492 | 0.8754 | 0.95 | 1 |
| unordered | P4_energy_lo | all | 1296 | 8 | 40.08 | 64 | 105 |
| unordered | P4_actions_lo | all | 1296 | 1 | 3 | 5 | 9 |
| unordered | P4_recharges_lo | p4_necessary_recharges | 503 | 0.0625 | 1 | 1 | 1 |
| delivery | p4_saving_vs_p1_returned | p4_saves_vs_p1_returned | 623 | 0.225 | 7 | 21 | 42 |
| delivery | p4_saving_vs_p1_returned_rel | p4_saves_vs_p1_returned | 623 | 0.002735 | 0.08537 | 0.2561 | 0.5122 |
| delivery | p4_saving_vs_p1_worst | p4_saves_vs_p1_worst | 1239 | 0.03075 | 7 | 24.5 | 59.28 |
| delivery | p4_saving_vs_p1_worst_rel | p4_saves_vs_p1_worst | 1239 | 0.0004198 | 0.1022 | 0.313 | 0.5122 |
| delivery | V_star | all | 2016 | 0.2994 | 0.7641 | 0.8574 | 0.95 |
| delivery | P4_energy_lo | all | 2016 | 16 | 69.32 | 100.5 | 155.1 |
| delivery | P4_actions_lo | all | 2016 | 2 | 5.997 | 8.111 | 12 |
| delivery | P4_recharges_lo | p4_necessary_recharges | 1444 | 0.02 | 1 | 1.134 | 2 |
| restricted | p4_saving_vs_p1_returned | p4_saves_vs_p1_returned | 179 | 1.4 | 7 | 21 | 21 |
| restricted | p4_saving_vs_p1_returned_rel | p4_saves_vs_p1_returned | 179 | 0.02397 | 0.2333 | 0.5676 | 0.5676 |
| restricted | p4_saving_vs_p1_worst | p4_saves_vs_p1_worst | 440 | 0.75 | 7 | 21 | 24 |
| restricted | p4_saving_vs_p1_worst_rel | p4_saves_vs_p1_worst | 440 | 0.01484 | 0.2333 | 0.5676 | 0.5676 |
| restricted | V_star | all | 2001 | 0.1548 | 0.95 | 1 | 1 |
| restricted | P4_energy_lo | all | 2001 | 8 | 24 | 45 | 82 |
| restricted | P4_actions_lo | all | 2001 | 1 | 2 | 3.75 | 6 |
| restricted | P4_recharges_lo | p4_necessary_recharges | 380 | 0.1 | 0.97 | 1 | 1 |

## Representative scenarios

### saving_vs_p1_returned #1: `F at_C & F at_CH` from (B, 100) — flag at 4/4 batteries

| set | success | discounted | energy | actions | recharges |
|---|---|---|---|---|---|
| P4 | 1 | 0.9025 | 31 | 3 | 0 |

### saving_vs_p1_returned #2: `F at_C & F at_CH` from (A, 100) — flag at 4/4 batteries

| set | success | discounted | energy | actions | recharges |
|---|---|---|---|---|---|
| P4 | 1 | 0.8574 | 39 | 4 | 0 |

### saving_vs_p1_worst #1: `F(at_A & F at_CH)` from (B, 25) — flag at 4/4 batteries

| set | success | discounted | energy | actions | recharges |
|---|---|---|---|---|---|
| P4 | 1 | 0.7738 | 40 | 6 | 1 |

### saving_vs_p1_worst #2: `F(at_B & F(at_A & F at_CH))` from (B, 25) — flag at 4/4 batteries

| set | success | discounted | energy | actions | recharges |
|---|---|---|---|---|---|
| P4 | 1 | 0.7738 | 40 | 6 | 1 |

### necessary_recharges #1: `F(at_C & F(at_F & F at_CH))` from (A, 50) — flag at 4/4 batteries

| set | success | discounted | energy | actions | recharges |
|---|---|---|---|---|---|
| P4 | 1 | 0.5688 | 133 | 12 | 2 |

### necessary_recharges #2: `F(at_C & F(at_F & F at_CH))` from (B, 25) — flag at 4/4 batteries

| set | success | discounted | energy | actions | recharges |
|---|---|---|---|---|---|
| P4 | 1 | 0.5987 | 125 | 11 | 2 |

