# Optimal policy-set search (P2, reward-based formulation): grid_onediag.yaml, gamma 0.95

8820 scenarios (245 formulas x 9 locations x batteries [25, 50, 75, 100]); exact ranges over all optimal stationary randomized policies; 440 s on 22 workers. Notation: single value = fixed; [a, b] attained; (a = infimum not attained; ∞) = unbounded.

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

## P2: variability within the optimal set (% of comparative scenarios)

| family | battery | n | p2_energy_variable | p2_energy_spread_material | p2_actions_variable | p2_recharges_variable |
|---|---|---|---|---|---|---|
| all | all | 8193 | 96.88% | 96.88% | 96.97% | 96.01% |
| single | all | 288 | 94.1% | 94.1% | 94.1% | 93.06% |
| ordered | all | 2592 | 99.07% | 99.07% | 99.07% | 98.96% |
| unordered | all | 1296 | 98.23% | 98.23% | 98.23% | 97.99% |
| delivery | all | 2016 | 99.9% | 99.9% | 99.9% | 99.9% |
| restricted | all | 2001 | 90.5% | 90.5% | 90.9% | 87.41% |
| all | 25 | 2037 | 90.57% | 90.57% | 90.67% | 90.67% |
| all | 50 | 2052 | 98.0% | 98.0% | 98.1% | 96.3% |
| all | 75 | 2052 | 99.27% | 99.27% | 99.37% | 98.1% |
| all | 100 | 2052 | 99.61% | 99.61% | 99.71% | 98.93% |
| single | 25 | 72 | 77.78% | 77.78% | 77.78% | 77.78% |
| single | 50 | 72 | 98.61% | 98.61% | 98.61% | 94.44% |
| single | 75 | 72 | 100.0% | 100.0% | 100.0% | 100.0% |
| single | 100 | 72 | 100.0% | 100.0% | 100.0% | 100.0% |
| ordered | 25 | 648 | 96.45% | 96.45% | 96.45% | 96.45% |
| ordered | 50 | 648 | 99.85% | 99.85% | 99.85% | 99.38% |
| ordered | 75 | 648 | 100.0% | 100.0% | 100.0% | 100.0% |
| ordered | 100 | 648 | 100.0% | 100.0% | 100.0% | 100.0% |
| unordered | 25 | 324 | 93.21% | 93.21% | 93.21% | 93.21% |
| unordered | 50 | 324 | 99.69% | 99.69% | 99.69% | 98.77% |
| unordered | 75 | 324 | 100.0% | 100.0% | 100.0% | 100.0% |
| unordered | 100 | 324 | 100.0% | 100.0% | 100.0% | 100.0% |
| delivery | 25 | 504 | 99.6% | 99.6% | 99.6% | 99.6% |
| delivery | 50 | 504 | 100.0% | 100.0% | 100.0% | 100.0% |
| delivery | 75 | 504 | 100.0% | 100.0% | 100.0% | 100.0% |
| delivery | 100 | 504 | 100.0% | 100.0% | 100.0% | 100.0% |
| restricted | 25 | 489 | 73.62% | 73.62% | 74.03% | 74.03% |
| restricted | 50 | 504 | 92.46% | 92.46% | 92.86% | 87.3% |
| restricted | 75 | 504 | 97.02% | 97.02% | 97.42% | 92.26% |
| restricted | 100 | 504 | 98.41% | 98.41% | 98.81% | 95.63% |

## P2: unboundedness and cycles (% of comparative scenarios)

| family | battery | n | p2_energy_unbounded | p2_actions_unbounded | p2_recharges_unbounded | p2_all_unbounded | p2_bounded | p2_energy_cycle_exists | p2_energy_unbounded_by_energy_cycle | p2_only_free_loops |
|---|---|---|---|---|---|---|---|---|---|---|
| all | all | 8193 | 95.91% | 96.01% | 96.01% | 95.91% | 3.99% | 95.91% | 95.91% | 0.1% |
| single | all | 288 | 93.06% | 93.06% | 93.06% | 93.06% | 6.94% | 93.06% | 93.06% | 0.0% |
| ordered | all | 2592 | 98.96% | 98.96% | 98.96% | 98.96% | 1.04% | 98.96% | 98.96% | 0.0% |
| unordered | all | 1296 | 97.99% | 97.99% | 97.99% | 97.99% | 2.01% | 97.99% | 97.99% | 0.0% |
| delivery | all | 2016 | 99.9% | 99.9% | 99.9% | 99.9% | 0.1% | 99.9% | 99.9% | 0.0% |
| restricted | all | 2001 | 87.01% | 87.41% | 87.41% | 87.01% | 12.59% | 87.01% | 87.01% | 0.4% |
| all | 25 | 2037 | 90.57% | 90.67% | 90.67% | 90.57% | 9.33% | 90.57% | 90.57% | 0.1% |
| all | 50 | 2052 | 96.2% | 96.3% | 96.3% | 96.2% | 3.7% | 96.2% | 96.2% | 0.1% |
| all | 75 | 2052 | 98.0% | 98.1% | 98.1% | 98.0% | 1.9% | 98.0% | 98.0% | 0.1% |
| all | 100 | 2052 | 98.83% | 98.93% | 98.93% | 98.83% | 1.07% | 98.83% | 98.83% | 0.1% |
| single | 25 | 72 | 77.78% | 77.78% | 77.78% | 77.78% | 22.22% | 77.78% | 77.78% | 0.0% |
| single | 50 | 72 | 94.44% | 94.44% | 94.44% | 94.44% | 5.56% | 94.44% | 94.44% | 0.0% |
| single | 75 | 72 | 100.0% | 100.0% | 100.0% | 100.0% | 0.0% | 100.0% | 100.0% | 0.0% |
| single | 100 | 72 | 100.0% | 100.0% | 100.0% | 100.0% | 0.0% | 100.0% | 100.0% | 0.0% |
| ordered | 25 | 648 | 96.45% | 96.45% | 96.45% | 96.45% | 3.55% | 96.45% | 96.45% | 0.0% |
| ordered | 50 | 648 | 99.38% | 99.38% | 99.38% | 99.38% | 0.62% | 99.38% | 99.38% | 0.0% |
| ordered | 75 | 648 | 100.0% | 100.0% | 100.0% | 100.0% | 0.0% | 100.0% | 100.0% | 0.0% |
| ordered | 100 | 648 | 100.0% | 100.0% | 100.0% | 100.0% | 0.0% | 100.0% | 100.0% | 0.0% |
| unordered | 25 | 324 | 93.21% | 93.21% | 93.21% | 93.21% | 6.79% | 93.21% | 93.21% | 0.0% |
| unordered | 50 | 324 | 98.77% | 98.77% | 98.77% | 98.77% | 1.23% | 98.77% | 98.77% | 0.0% |
| unordered | 75 | 324 | 100.0% | 100.0% | 100.0% | 100.0% | 0.0% | 100.0% | 100.0% | 0.0% |
| unordered | 100 | 324 | 100.0% | 100.0% | 100.0% | 100.0% | 0.0% | 100.0% | 100.0% | 0.0% |
| delivery | 25 | 504 | 99.6% | 99.6% | 99.6% | 99.6% | 0.4% | 99.6% | 99.6% | 0.0% |
| delivery | 50 | 504 | 100.0% | 100.0% | 100.0% | 100.0% | 0.0% | 100.0% | 100.0% | 0.0% |
| delivery | 75 | 504 | 100.0% | 100.0% | 100.0% | 100.0% | 0.0% | 100.0% | 100.0% | 0.0% |
| delivery | 100 | 504 | 100.0% | 100.0% | 100.0% | 100.0% | 0.0% | 100.0% | 100.0% | 0.0% |
| restricted | 25 | 489 | 73.62% | 74.03% | 74.03% | 73.62% | 25.97% | 73.62% | 73.62% | 0.41% |
| restricted | 50 | 504 | 86.9% | 87.3% | 87.3% | 86.9% | 12.7% | 86.9% | 86.9% | 0.4% |
| restricted | 75 | 504 | 91.87% | 92.26% | 92.26% | 91.87% | 7.74% | 91.87% | 91.87% | 0.4% |
| restricted | 100 | 504 | 95.24% | 95.63% | 95.63% | 95.24% | 4.37% | 95.24% | 95.24% | 0.4% |

## P2: recharges, risk, discounting and trade-offs (% of comparative scenarios)

| family | battery | n | p2_recharges | p2_necessary_recharges | p2_success_below_one | p2_disc_inf_zero | p2_disc_inf_unattained | p2_energy_actions_tradeoff |
|---|---|---|---|---|---|---|---|---|
| all | all | 8193 | 96.01% | 48.57% | 8.39% | 95.89% | 96.01% | 10.91% |
| single | all | 288 | 93.06% | 22.22% | 7.29% | 92.71% | 93.06% | 3.12% |
| ordered | all | 2592 | 98.96% | 52.85% | 8.22% | 98.92% | 98.96% | 12.08% |
| unordered | all | 1296 | 97.99% | 41.98% | 8.1% | 97.92% | 97.99% | 9.57% |
| delivery | all | 2016 | 99.9% | 76.98% | 8.33% | 99.9% | 99.9% | 19.44% |
| restricted | all | 2001 | 87.41% | 22.44% | 9.0% | 87.06% | 87.41% | 2.8% |
| all | 25 | 2037 | 90.67% | 85.42% | 32.79% | 90.67% | 90.67% | 9.23% |
| all | 50 | 2052 | 96.3% | 62.28% | 0.83% | 96.3% | 96.3% | 10.28% |
| all | 75 | 2052 | 98.1% | 32.85% | 0.1% | 97.71% | 98.1% | 13.89% |
| all | 100 | 2052 | 98.93% | 13.99% | 0.0% | 98.83% | 98.93% | 10.23% |
| single | 25 | 72 | 77.78% | 63.89% | 29.17% | 77.78% | 77.78% | 0.0% |
| single | 50 | 72 | 94.44% | 25.0% | 0.0% | 94.44% | 94.44% | 6.94% |
| single | 75 | 72 | 100.0% | 0.0% | 0.0% | 98.61% | 100.0% | 5.56% |
| single | 100 | 72 | 100.0% | 0.0% | 0.0% | 100.0% | 100.0% | 0.0% |
| ordered | 25 | 648 | 96.45% | 93.21% | 32.87% | 96.45% | 96.45% | 10.19% |
| ordered | 50 | 648 | 99.38% | 71.6% | 0.0% | 99.38% | 99.38% | 9.26% |
| ordered | 75 | 648 | 100.0% | 35.8% | 0.0% | 99.85% | 100.0% | 16.67% |
| ordered | 100 | 648 | 100.0% | 10.8% | 0.0% | 100.0% | 100.0% | 12.19% |
| unordered | 25 | 324 | 93.21% | 89.2% | 32.41% | 93.21% | 93.21% | 6.48% |
| unordered | 50 | 324 | 98.77% | 59.88% | 0.0% | 98.77% | 98.77% | 8.95% |
| unordered | 75 | 324 | 100.0% | 16.98% | 0.0% | 99.69% | 100.0% | 16.36% |
| unordered | 100 | 324 | 100.0% | 1.85% | 0.0% | 100.0% | 100.0% | 6.48% |
| delivery | 25 | 504 | 99.6% | 99.6% | 33.33% | 99.6% | 99.6% | 19.25% |
| delivery | 50 | 504 | 100.0% | 92.86% | 0.0% | 100.0% | 100.0% | 18.06% |
| delivery | 75 | 504 | 100.0% | 74.01% | 0.0% | 100.0% | 100.0% | 19.05% |
| delivery | 100 | 504 | 100.0% | 41.47% | 0.0% | 100.0% | 100.0% | 21.43% |
| restricted | 25 | 489 | 74.03% | 61.15% | 32.92% | 74.03% | 74.03% | 0.82% |
| restricted | 50 | 504 | 87.3% | 26.59% | 3.37% | 87.3% | 87.3% | 5.16% |
| restricted | 75 | 504 | 92.26% | 2.78% | 0.4% | 91.27% | 92.26% | 4.76% |
| restricted | 100 | 504 | 95.63% | 0.4% | 0.0% | 95.24% | 95.63% | 0.4% |

## Distributions

| family | quantity | condition | n | min | median | p90 | max |
|---|---|---|---|---|---|---|---|
| all | p2_energy_spread | p2_energy_variable_bounded | 79 | 6.4 | 32 | 66 | 83.12 |
| all | p2_energy_spread_rel | p2_energy_variable_bounded | 79 | 0.1649 | 0.6145 | 0.8252 | 0.9122 |
| all | p2_actions_spread | p2_actions_variable_bounded | 79 | 1 | 2.5 | 7.27 | 9.82 |
| all | p2_energy_actions_gap | p2_energy_actions_tradeoff | 894 | 0.009375 | 0.4137 | 1 | 3 |
| all | V2 | all | 8193 | 0.2 | 1 | 1 | 1 |
| all | V2_lp_gap | all | 8193 | 0 | 0 | 0 | 6.661e-16 |
| all | P2_energy_lo | all | 8193 | 8 | 46 | 85 | 154 |
| all | P2_actions_lo | all | 8193 | 1 | 4 | 7 | 13 |
| all | P2_recharges_lo | p2_necessary_recharges | 3979 | 0.01562 | 1 | 1 | 2 |
| single | p2_energy_spread | p2_energy_variable_bounded | 3 | 13 | 25.5 | 34.5 | 34.5 |
| single | p2_energy_spread_rel | p2_energy_variable_bounded | 3 | 0.3714 | 0.6145 | 0.8118 | 0.8118 |
| single | p2_actions_spread | p2_actions_variable_bounded | 3 | 2.25 | 2.5 | 4 | 4 |
| single | p2_energy_actions_gap | p2_energy_actions_tradeoff | 9 | 0.1 | 0.5 | 2.5 | 2.5 |
| single | V2 | all | 288 | 0.5 | 1 | 1 | 1 |
| single | V2_lp_gap | all | 288 | 0 | 0 | 0 | 4.441e-16 |
| single | P2_energy_lo | all | 288 | 8 | 27 | 45 | 60 |
| single | P2_actions_lo | all | 288 | 1 | 2 | 4 | 6 |
| single | P2_recharges_lo | p2_necessary_recharges | 64 | 0.25 | 0.9375 | 1 | 1 |
| ordered | p2_energy_spread | p2_energy_variable_bounded | 3 | 13 | 25.5 | 34.5 | 34.5 |
| ordered | p2_energy_spread_rel | p2_energy_variable_bounded | 3 | 0.3714 | 0.6145 | 0.8118 | 0.8118 |
| ordered | p2_actions_spread | p2_actions_variable_bounded | 3 | 2.25 | 2.5 | 4 | 4 |
| ordered | p2_energy_actions_gap | p2_energy_actions_tradeoff | 313 | 0.01875 | 0.275 | 1 | 3 |
| ordered | V2 | all | 2592 | 0.5 | 1 | 1 | 1 |
| ordered | V2_lp_gap | all | 2592 | 0 | 0 | 0 | 4.441e-16 |
| ordered | P2_energy_lo | all | 2592 | 8 | 52 | 79 | 117 |
| ordered | P2_actions_lo | all | 2592 | 1 | 4 | 7 | 10.27 |
| ordered | P2_recharges_lo | p2_necessary_recharges | 1370 | 0.01562 | 1 | 1 | 1.469 |
| unordered | p2_energy_spread | p2_energy_variable_bounded | 3 | 13 | 25.5 | 34.5 | 34.5 |
| unordered | p2_energy_spread_rel | p2_energy_variable_bounded | 3 | 0.3714 | 0.6145 | 0.8118 | 0.8118 |
| unordered | p2_actions_spread | p2_actions_variable_bounded | 3 | 2.25 | 2.5 | 4 | 4 |
| unordered | p2_energy_actions_gap | p2_energy_actions_tradeoff | 124 | 0.025 | 0.7656 | 1 | 2.5 |
| unordered | V2 | all | 1296 | 0.5 | 1 | 1 | 1 |
| unordered | V2_lp_gap | all | 1296 | 0 | 0 | 0 | 6.661e-16 |
| unordered | P2_energy_lo | all | 1296 | 8 | 44 | 65 | 103 |
| unordered | P2_actions_lo | all | 1296 | 1 | 3.5 | 6 | 9 |
| unordered | P2_recharges_lo | p2_necessary_recharges | 544 | 0.03125 | 1 | 1 | 1 |
| delivery | p2_energy_actions_gap | p2_energy_actions_tradeoff | 392 | 0.009375 | 0.3375 | 1 | 2.775 |
| delivery | V2 | all | 2016 | 0.5 | 1 | 1 | 1 |
| delivery | V2_lp_gap | all | 2016 | 0 | 0 | 1.11e-16 | 4.441e-16 |
| delivery | P2_energy_lo | all | 2016 | 16 | 76 | 106 | 154 |
| delivery | P2_actions_lo | all | 2016 | 2 | 6 | 9 | 13 |
| delivery | P2_recharges_lo | p2_necessary_recharges | 1552 | 0.01562 | 1 | 1.188 | 2 |
| restricted | p2_energy_spread | p2_energy_variable_bounded | 70 | 6.4 | 33.56 | 66 | 83.12 |
| restricted | p2_energy_spread_rel | p2_energy_variable_bounded | 70 | 0.1649 | 0.6193 | 0.8252 | 0.9122 |
| restricted | p2_actions_spread | p2_actions_variable_bounded | 70 | 1 | 2.85 | 7.27 | 9.82 |
| restricted | p2_energy_actions_gap | p2_energy_actions_tradeoff | 56 | 0.1 | 0.5 | 2.5 | 3 |
| restricted | V2 | all | 2001 | 0.2 | 1 | 1 | 1 |
| restricted | V2_lp_gap | all | 2001 | 0 | 0 | 0 | 4.441e-16 |
| restricted | P2_energy_lo | all | 2001 | 8 | 27 | 46 | 81 |
| restricted | P2_actions_lo | all | 2001 | 1 | 2 | 4 | 7 |
| restricted | P2_recharges_lo | p2_necessary_recharges | 449 | 0.05 | 1 | 1 | 1.125 |

## Representative scenarios

### energy_unbounded_by_cycle #1: `F at_A & F at_B` from (C, 100) — flag at 4/4 batteries

| set | success | discounted | energy | actions | recharges |
|---|---|---|---|---|---|
| P2 | 1 | (0, 0.95] | [30, ∞) | [2, ∞) | [0, ∞) |

### energy_unbounded_by_cycle #2: `F at_A & F at_B` from (CH, 100) — flag at 4/4 batteries

| set | success | discounted | energy | actions | recharges |
|---|---|---|---|---|---|
| P2 | 1 | (0, 0.95] | [16, ∞) | [2, ∞) | [0, ∞) |

### only_free_loops #1: `!at_E U at_G` from (CH2, 100) — flag at 4/4 batteries

| set | success | discounted | energy | actions | recharges |
|---|---|---|---|---|---|
| P2 | 1 | (0, 1] | 8 | [1, ∞) | [0, ∞) |

### only_free_loops #2: `!at_G U at_E` from (CH2, 100) — flag at 4/4 batteries

| set | success | discounted | energy | actions | recharges |
|---|---|---|---|---|---|
| P2 | 1 | (0, 1] | 22 | [1, ∞) | [0, ∞) |

### bounded_energy_spread #1: `!at_CH2 U at_CH` from (B, 100) — flag at 3/4 batteries

| set | success | discounted | energy | actions | recharges |
|---|---|---|---|---|---|
| P2 | 1 | [0.6049, 1] | [8, 91.12] | [1, 10.82] | 0 |

### bounded_energy_spread #2: `!at_CH2 U at_CH` from (E, 100) — flag at 3/4 batteries

| set | success | discounted | energy | actions | recharges |
|---|---|---|---|---|---|
| P2 | 1 | [0.6896, 1] | [8, 91.06] | [1, 8.273] | 0 |

### energy_vs_actions #1: `!at_CH U at_B` from (CH2, 75) — flag at 4/4 batteries

| set | success | discounted | energy | actions | recharges |
|---|---|---|---|---|---|
| P2 | 1 | (0, 0.9025] | [58, ∞) | [3, ∞) | [0, ∞) |

### energy_vs_actions #2: `F(at_G & F(at_D & F at_CH))` from (A, 25) — flag at 4/4 batteries

| set | success | discounted | energy | actions | recharges |
|---|---|---|---|---|---|
| P2 | 1 | (0, 0.7259] | [103, ∞) | [7.25, ∞) | [1.25, ∞) |

### necessary_recharges #1: `F(at_B & F(at_F & F at_CH))` from (G, 25) — flag at 4/4 batteries

| set | success | discounted | energy | actions | recharges |
|---|---|---|---|---|---|
| P2 | 1 | (0, 0.5987] | [125, ∞) | [11, ∞) | [2, ∞) |

### necessary_recharges #2: `F(at_A & F(at_CH2 & F at_CH))` from (CH2, 25) — flag at 4/4 batteries

| set | success | discounted | energy | actions | recharges |
|---|---|---|---|---|---|
| P2 | 1 | (0, 0.5688] | [122, ∞) | [12, ∞) | [2, ∞) |

