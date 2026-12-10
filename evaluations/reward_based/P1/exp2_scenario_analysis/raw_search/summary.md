# Optimal policy-set search (P1, reward-based formulation): grid_onediag.yaml, gamma 0.95

8820 scenarios (245 formulas x 9 locations x batteries [25, 50, 75, 100]); exact ranges over all optimal stationary randomized policies; 166 s on 20 workers. Notation: single value = fixed; [a, b] attained; (a = infimum not attained; ∞) = unbounded.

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

## P1: variability within the optimal set (% of comparative scenarios)

| family | battery | n | p1_success_variable | p1_energy_variable | p1_energy_spread_material | p1_actions_variable | p1_recharges_variable |
|---|---|---|---|---|---|---|---|
| all | all | 8193 | 0.01% | 44.2% | 41.14% | 5.72% | 5.71% |
| single | all | 288 | 0.0% | 30.56% | 30.56% | 1.74% | 1.74% |
| ordered | all | 2592 | 0.0% | 49.31% | 47.03% | 6.21% | 6.21% |
| unordered | all | 1296 | 0.0% | 44.44% | 43.21% | 4.17% | 4.09% |
| delivery | all | 2016 | 0.05% | 61.46% | 52.88% | 10.66% | 10.66% |
| restricted | all | 2001 | 0.0% | 21.99% | 21.89% | 1.7% | 1.7% |
| all | 25 | 2037 | 0.0% | 43.3% | 40.06% | 11.49% | 11.49% |
| all | 50 | 2052 | 0.0% | 42.11% | 38.65% | 6.92% | 6.97% |
| all | 75 | 2052 | 0.0% | 42.45% | 39.04% | 3.36% | 3.36% |
| all | 100 | 2052 | 0.05% | 48.93% | 46.83% | 1.17% | 1.07% |
| single | 25 | 72 | 0.0% | 22.22% | 22.22% | 6.94% | 6.94% |
| single | 50 | 72 | 0.0% | 25.0% | 25.0% | 0.0% | 0.0% |
| single | 75 | 72 | 0.0% | 36.11% | 36.11% | 0.0% | 0.0% |
| single | 100 | 72 | 0.0% | 38.89% | 38.89% | 0.0% | 0.0% |
| ordered | 25 | 648 | 0.0% | 51.7% | 50.0% | 14.35% | 14.35% |
| ordered | 50 | 648 | 0.0% | 46.76% | 44.14% | 7.72% | 7.72% |
| ordered | 75 | 648 | 0.0% | 43.36% | 40.43% | 2.16% | 2.16% |
| ordered | 100 | 648 | 0.0% | 55.4% | 53.55% | 0.62% | 0.62% |
| unordered | 25 | 324 | 0.0% | 43.52% | 41.98% | 9.88% | 9.88% |
| unordered | 50 | 324 | 0.0% | 40.12% | 38.27% | 5.56% | 5.86% |
| unordered | 75 | 324 | 0.0% | 42.28% | 41.05% | 0.62% | 0.62% |
| unordered | 100 | 324 | 0.0% | 51.85% | 51.54% | 0.62% | 0.0% |
| delivery | 25 | 504 | 0.0% | 61.11% | 51.39% | 14.68% | 14.68% |
| delivery | 50 | 504 | 0.0% | 64.48% | 54.96% | 14.09% | 14.09% |
| delivery | 75 | 504 | 0.0% | 59.72% | 50.6% | 10.32% | 10.32% |
| delivery | 100 | 504 | 0.2% | 60.52% | 54.56% | 3.57% | 3.57% |
| restricted | 25 | 489 | 0.0% | 16.77% | 16.56% | 6.13% | 6.13% |
| restricted | 50 | 504 | 0.0% | 17.46% | 17.46% | 0.6% | 0.6% |
| restricted | 75 | 504 | 0.0% | 25.0% | 24.8% | 0.2% | 0.2% |
| restricted | 100 | 504 | 0.0% | 28.57% | 28.57% | 0.0% | 0.0% |

## P1: lexicographic trade-offs (% of comparative scenarios)

| family | battery | n | p1_energy_actions_tradeoff | p1_energy_success_tradeoff |
|---|---|---|---|---|
| all | all | 8193 | 0.11% | 0.0% |
| single | all | 288 | 0.0% | 0.0% |
| ordered | all | 2592 | 0.0% | 0.0% |
| unordered | all | 1296 | 0.08% | 0.0% |
| delivery | all | 2016 | 0.4% | 0.0% |
| restricted | all | 2001 | 0.0% | 0.0% |
| all | 25 | 2037 | 0.0% | 0.0% |
| all | 50 | 2052 | 0.1% | 0.0% |
| all | 75 | 2052 | 0.24% | 0.0% |
| all | 100 | 2052 | 0.1% | 0.0% |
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
| unordered | 100 | 324 | 0.31% | 0.0% |
| delivery | 25 | 504 | 0.0% | 0.0% |
| delivery | 50 | 504 | 0.4% | 0.0% |
| delivery | 75 | 504 | 0.99% | 0.0% |
| delivery | 100 | 504 | 0.2% | 0.0% |
| restricted | 25 | 489 | 0.0% | 0.0% |
| restricted | 50 | 504 | 0.0% | 0.0% |
| restricted | 75 | 504 | 0.0% | 0.0% |
| restricted | 100 | 504 | 0.0% | 0.0% |

## P1: recharges, risk and boundedness (% of comparative scenarios)

| family | battery | n | p1_recharges | p1_necessary_recharges | p1_success_below_one | p1_bounded |
|---|---|---|---|---|---|---|
| all | all | 8193 | 44.26% | 44.25% | 28.5% | 100.0% |
| single | all | 288 | 18.75% | 18.75% | 19.79% | 100.0% |
| ordered | all | 2592 | 47.99% | 47.99% | 28.28% | 100.0% |
| unordered | all | 1296 | 38.89% | 38.81% | 24.15% | 100.0% |
| delivery | all | 2016 | 71.63% | 71.63% | 40.38% | 100.0% |
| restricted | all | 2001 | 18.99% | 18.99% | 20.89% | 100.0% |
| all | 25 | 2037 | 81.98% | 81.98% | 52.82% | 100.0% |
| all | 50 | 2052 | 57.31% | 57.26% | 20.57% | 100.0% |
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
| unordered | 50 | 324 | 54.01% | 53.7% | 16.67% | 100.0% |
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

## Distributions

| family | quantity | condition | n | min | median | p90 | max |
|---|---|---|---|---|---|---|---|
| all | p1_energy_spread | p1_energy_variable | 3621 | 0.03075 | 7 | 21 | 59.28 |
| all | p1_energy_spread_rel | p1_energy_variable | 3621 | 0.0004198 | 0.1346 | 0.3864 | 0.5676 |
| all | p1_success_spread | p1_success_variable | 1 | 0.03 | 0.03 | 0.03 | 0.03 |
| all | p1_actions_spread | p1_actions_variable | 469 | 0.000375 | 0.03 | 0.03 | 0.75 |
| all | p1_energy_actions_gap | p1_energy_actions_tradeoff | 9 | 0.00375 | 0.01125 | 0.75 | 0.75 |
| all | V_star | all | 8193 | 0.1548 | 0.8574 | 1 | 1 |
| all | P1_success_hi | all | 8193 | 0.2 | 1 | 1 | 1 |
| all | P1_actions_hi | all | 8193 | 1 | 3.852 | 6.97 | 12 |
| all | P1_energy_hi | all | 8193 | 8 | 50 | 90 | 171 |
| single | p1_energy_spread | p1_energy_variable | 88 | 1.5 | 7 | 21 | 24 |
| single | p1_energy_spread_rel | p1_energy_variable | 88 | 0.03333 | 0.2333 | 0.5676 | 0.5676 |
| single | p1_actions_spread | p1_actions_variable | 5 | 0.03 | 0.03 | 0.03 | 0.03 |
| single | V_star | all | 288 | 0.4287 | 0.95 | 1 | 1 |
| single | P1_success_hi | all | 288 | 0.485 | 1 | 1 | 1 |
| single | P1_actions_hi | all | 288 | 1 | 2 | 3.5 | 5 |
| single | P1_energy_hi | all | 288 | 8 | 30 | 50 | 74 |
| ordered | p1_energy_spread | p1_energy_variable | 1278 | 0.12 | 7 | 21.57 | 44.66 |
| ordered | p1_energy_spread_rel | p1_energy_variable | 1278 | 0.00171 | 0.1346 | 0.3721 | 0.5676 |
| ordered | p1_actions_spread | p1_actions_variable | 161 | 0.000375 | 0.03 | 0.03 | 0.0591 |
| ordered | V_star | all | 2592 | 0.3443 | 0.8574 | 0.95 | 1 |
| ordered | P1_success_hi | all | 2592 | 0.4704 | 1 | 1 | 1 |
| ordered | P1_actions_hi | all | 2592 | 1 | 4 | 6 | 9.28 |
| ordered | P1_energy_hi | all | 2592 | 8 | 53.36 | 85.94 | 135.1 |
| unordered | p1_energy_spread | p1_energy_variable | 576 | 0.375 | 10 | 21 | 31.5 |
| unordered | p1_energy_spread_rel | p1_energy_variable | 576 | 0.004167 | 0.185 | 0.3866 | 0.5676 |
| unordered | p1_actions_spread | p1_actions_variable | 54 | 0.0015 | 0.03 | 0.03 | 0.06 |
| unordered | p1_energy_actions_gap | p1_energy_actions_tradeoff | 1 | 0.06 | 0.06 | 0.06 | 0.06 |
| unordered | V_star | all | 1296 | 0.3492 | 0.8754 | 0.95 | 1 |
| unordered | P1_success_hi | all | 1296 | 0.4704 | 1 | 1 | 1 |
| unordered | P1_actions_hi | all | 1296 | 1 | 3 | 5 | 9 |
| unordered | P1_energy_hi | all | 1296 | 8 | 45 | 74 | 121.8 |
| delivery | p1_energy_spread | p1_energy_variable | 1239 | 0.03075 | 7 | 24.5 | 59.28 |
| delivery | p1_energy_spread_rel | p1_energy_variable | 1239 | 0.0004198 | 0.1022 | 0.313 | 0.5122 |
| delivery | p1_success_spread | p1_success_variable | 1 | 0.03 | 0.03 | 0.03 | 0.03 |
| delivery | p1_actions_spread | p1_actions_variable | 215 | 0.000375 | 0.03 | 0.03 | 0.75 |
| delivery | p1_energy_actions_gap | p1_energy_actions_tradeoff | 8 | 0.00375 | 0.01078 | 0.75 | 0.75 |
| delivery | V_star | all | 2016 | 0.2994 | 0.7641 | 0.8574 | 0.95 |
| delivery | P1_success_hi | all | 2016 | 0.4704 | 1 | 1 | 1 |
| delivery | P1_actions_hi | all | 2016 | 2 | 5.998 | 8.111 | 12 |
| delivery | P1_energy_hi | all | 2016 | 16 | 79.06 | 111.8 | 171 |
| restricted | p1_energy_spread | p1_energy_variable | 440 | 0.75 | 7 | 21 | 24 |
| restricted | p1_energy_spread_rel | p1_energy_variable | 440 | 0.01484 | 0.2333 | 0.5676 | 0.5676 |
| restricted | p1_actions_spread | p1_actions_variable | 34 | 0.03 | 0.03 | 0.03 | 0.03 |
| restricted | V_star | all | 2001 | 0.1548 | 0.95 | 1 | 1 |
| restricted | P1_success_hi | all | 2001 | 0.2 | 1 | 1 | 1 |
| restricted | P1_actions_hi | all | 2001 | 1 | 2 | 3.75 | 6 |
| restricted | P1_energy_hi | all | 2001 | 8 | 30 | 50 | 82 |

## Representative scenarios

### energy_spread #1: `F(at_A & F at_CH)` from (B, 25) — flag at 4/4 batteries

| set | success | discounted | energy | actions | recharges |
|---|---|---|---|---|---|
| P1 | 1 | 0.7738 | [40, 82] | 6 | 1 |

### energy_spread #2: `F(at_B & F(at_A & F at_CH))` from (B, 25) — flag at 4/4 batteries

| set | success | discounted | energy | actions | recharges |
|---|---|---|---|---|---|
| P1 | 1 | 0.7738 | [40, 82] | 6 | 1 |

### success_spread #1: `F(at_CH2 & F(at_C & F at_CH))` from (D, 100) — flag at 1/4 batteries

| set | success | discounted | energy | actions | recharges |
|---|---|---|---|---|---|
| P1 | [0.97, 1] | 0.713 | [95, 104.5] | [6.85, 7.6] | [0.6, 1] |

### energy_vs_actions #1: `F(at_CH2 & F(at_C & F at_CH))` from (D, 100) — flag at 1/4 batteries

| set | success | discounted | energy | actions | recharges |
|---|---|---|---|---|---|
| P1 | [0.97, 1] | 0.713 | [95, 104.5] | [6.85, 7.6] | [0.6, 1] |

### energy_vs_actions #2: `F at_A & F at_CH2` from (C, 100) — flag at 1/4 batteries

| set | success | discounted | energy | actions | recharges |
|---|---|---|---|---|---|
| P1 | 0.97 | 0.7901 | [62.17, 84.24] | [4.94, 5] | 0 |

### necessary_recharges #1: `F(at_C & F(at_F & F at_CH))` from (A, 50) — flag at 4/4 batteries

| set | success | discounted | energy | actions | recharges |
|---|---|---|---|---|---|
| P1 | 1 | 0.5688 | [133, 171] | 12 | 2 |

### necessary_recharges #2: `F(at_C & F(at_F & F at_CH))` from (B, 25) — flag at 4/4 batteries

| set | success | discounted | energy | actions | recharges |
|---|---|---|---|---|---|
| P1 | 1 | 0.5987 | [125, 142] | 11 | 2 |

