# Report tables: P1 under the reward-based formulation

Environment `grid_onediag.yaml`, discount γ = 0.95. The discounted value uses the reward formulation: a reward of
1 on entering the accepting set, so a success after n actions is worth γ^(n−1). All paths below are relative to `evaluations/reward_based/P1/`.

## Table 1. Theoretical ranges over P1's optimal policy set (Experiment 1)

| Mission | Specification | Initial state (location, battery) | Success probability | Discounted value | Expected energy | Expected actions | Expected recharges |
|---|---|---|---|---|---|---|---|
| M1 | `F at_CH2` | (CH, 100) | 0.97 | 0.9700 | 17.55 | 1 | 0 |
| M2 | `F at_A` | (E, 100) | 1 | 0.9025 | [24.00, 45.00] | 3 | 0 |
| M3 | `F at_F` | (B, 50) | 1 | 0.8799 | [43.50, 45.00] | 3.5 | 0.5 |
| M4 | `F at_CH2` | (A, 100) | 0.97 | 0.8754 | [33.07, 53.44] | 3 | 0 |
| M5 | `F(at_A & F at_CH)` | (CH2, 25) | 0.97 | 0.7506 | [46.34, 87.08] | [5.85, 5.88] | [0.97, 1.00] |

A single value means the metric is the same for every optimal policy. [a, b] means both bounds are attained by
some optimal policy. Exact, infinite horizon. Every range is bounded, and all five sets are certified (the optimal
actions are numerically separated from the others).

**Source.** `exp1_tradeoff_ranges/summary.csv`: columns `<metric>_lower`, `<metric>_upper` and
`<metric>_range`, plus `certified`.

**Cross-checks.** The ranges are identical in:
- `exp2_scenario_analysis/scenarios.csv`;
- `exp3_montecarlo/<mission>/<bXXX>/theory/ranges.csv`.

## Table 2. Global theoretical scenario analysis (Experiment 2)

| Quantity | Value |
|---|---|
| Scenarios (245 formulas × 9 locations × 4 batteries) | 8,820 |
| Comparable scenarios | 8,193 (92.9%) |
| Excluded: initially satisfied / initially violated / infeasible | 324 (3.7%) / 288 (3.3%) / 15 (0.2%) |
| Certified (P1's optimal actions numerically separated) | 8,193 / 8,193 (100%) |
| **Variability within P1's optimal set** (share of comparable scenarios) | |
| Success probability varies | 1 (0.01%) |
| Expected energy varies | 3,621 (44.2%) |
| Material energy spread (≥ 1 unit and ≥ 2% of the maximum) | 3,371 (41.1%) |
| Expected actions vary | 469 (5.7%) |
| Expected recharges vary | 468 (5.7%) |
| Bounded in every metric | 8,193 (100%) |
| **Energy spread (max − min), over the 3,621 scenarios where energy varies** | |
| Absolute: median / 90th percentile / max (energy units) | 7.0 / 21.0 / 59.3 |
| Relative to the maximum: median / 90th percentile / max | 13.5% / 38.6% / 56.8% |
| **Trade-offs among P1's optimal policies** | |
| Minimum energy incompatible with minimum expected actions | 9 (0.11%); extra actions: median 0.011, max 0.75 |
| Minimum energy incompatible with maximum success | 0 (0%) |
| Expected-actions spread, over the 469 scenarios where actions vary | median 0.03, max 0.75 |
| **Recharges and risk** | |
| Every P1 policy recharges | 3,625 (44.2%) |
| P1's maximum success below 1 | 2,335 (28.5%) |

**Sources.**
- `exp2_scenario_analysis/summary.csv`: rows `status_*`, `certified` and `p1_*`, with columns
  `count`, `denominator`, `percent`, `median`, `p90` and `max`.
- Per-scenario values: `exp2_scenario_analysis/scenarios.csv`.
- Raw search output: `exp2_scenario_analysis/raw_search/scenarios.csv`.

### Table 2b (optional). By mission family and initial battery

Values are percentages of the comparable scenarios in each group.

| Group | Comparable | Energy varies | Material energy spread | Actions vary | Every policy recharges | Max success < 1 | Median energy spread |
|---|---|---|---|---|---|---|---|
| All | 8,193 | 44.2 | 41.1 | 5.7 | 44.2 | 28.5 | 13.5% |
| Single `F at_X` | 288 | 30.6 | 30.6 | 1.7 | 18.8 | 19.8 | 23.3% |
| Ordered `F(at_X & F at_Y)` | 2,592 | 49.3 | 47.0 | 6.2 | 48.0 | 28.3 | 13.5% |
| Unordered `F at_X & F at_Y` | 1,296 | 44.4 | 43.2 | 4.2 | 38.8 | 24.2 | 18.5% |
| Delivery `F(at_X & F(at_Y & F at_CH))` | 2,016 | 61.5 | 52.9 | 10.7 | 71.6 | 40.4 | 10.2% |
| Restricted `!at_X U at_Y` | 2,001 | 22.0 | 21.9 | 1.7 | 19.0 | 20.9 | 23.3% |
| Battery 25 | 2,037 | 43.3 | 40.1 | 11.5 | 82.0 | 52.8 | 9.7% |
| Battery 50 | 2,052 | 42.1 | 38.7 | 6.9 | 57.3 | 20.6 | 11.7% |
| Battery 75 | 2,052 | 42.5 | 39.0 | 3.4 | 27.6 | 20.9 | 13.5% |
| Battery 100 | 2,052 | 48.9 | 46.8 | 1.2 | 10.4 | 19.9 | 16.7% |

**Source.** `exp2_scenario_analysis/breakdown.csv`: columns `*_pct` and
`p1_energy_spread_pct_median`.

## Table 3. Monte Carlo evaluation of P1_minE and P1_maxE (Experiment 3)

Each policy was run for 1,000 episodes with seed 0 and an action limit of 1,000; no episode was truncated.

How to read a cell: `mean (99% CI) [exact value]`.
- Success uses a Wilson score interval.
- The other metrics use mean ± 2.576·s/√n.
- When the CI shows only one number, every episode had the same value.
- Every metric is averaged over all episodes, successful or not.

| Mission | Policy | Success | Discounted value | Energy | Actions | Recharges |
|---|---|---|---|---|---|---|
| M1 | P1_minE = P1_maxE | 0.972 (0.955–0.983) [0.970] | 0.972 (0.959–0.985) [0.970] | 17.38 (16.24–18.52) [17.55] | 1.000 (1.000) [1] | 0.000 (0.000) [0] |
| M2 | P1_minE | 1.000 (0.993–1.000) [1.000] | 0.9025 (0.9025) [0.9025] | 24.07 (23.79–24.34) [24.00] | 3.000 (3.000) [3] | 0.000 (0.000) [0] |
| M2 | P1_maxE | 1.000 (0.993–1.000) [1.000] | 0.9025 (0.9025) [0.9025] | 45.12 (44.69–45.55) [45.00] | 3.000 (3.000) [3] | 0.000 (0.000) [0] |
| M3 | P1_minE | 1.000 (0.993–1.000) [1.000] | 0.880 (0.878–0.882) [0.880] | 43.88 (42.98–44.78) [43.50] | 3.495 (3.454–3.536) [3.5] | 0.495 (0.454–0.536) [0.5] |
| M3 | P1_maxE | 1.000 (0.993–1.000) [1.000] | 0.880 (0.878–0.882) [0.880] | 45.18 (44.74–45.62) [45.00] | 3.495 (3.454–3.536) [3.5] | 0.495 (0.454–0.536) [0.5] |
| M4 | P1_minE | 0.966 (0.948–0.978) [0.970] | 0.872 (0.859–0.885) [0.875] | 33.43 (32.38–34.47) [33.07] | 3.000 (3.000) [3] | 0.000 (0.000) [0] |
| M4 | P1_maxE | 0.966 (0.948–0.978) [0.970] | 0.872 (0.859–0.885) [0.875] | 53.76 (52.95–54.57) [53.44] | 3.000 (3.000) [3] | 0.000 (0.000) [0] |
| M5 | P1_minE | 0.968 (0.950–0.980) [0.970] | 0.749 (0.738–0.760) [0.751] | 46.46 (46.01–46.91) [46.34] | 5.840 (5.768–5.912) [5.85] | 0.968 (0.954–0.982) [0.97] |
| M5 | P1_maxE | 0.968 (0.950–0.980) [0.970] | 0.749 (0.738–0.760) [0.751] | 87.23 (86.15–88.31) [87.08] | 5.840 (5.768–5.912) [5.85] | 0.968 (0.954–0.982) [0.97] |

**Notes.**
- In M1, energy is fixed over P1's set, so both selections are the same policy and were simulated once.
- Within each mission, the two policies share the random numbers (same seed). This is why their success, actions
  and recharges are identical.
- All 45 exact values (9 distinct policies × 5 metrics) lie inside their 99% CIs; the largest |z| is 1.08.

**Sources.**
- `exp3_montecarlo/summary.csv`: columns `<metric>_mean`, `<metric>_std`, `<metric>_ci99_low`,
  `<metric>_ci99_high`, `<metric>_theory`, `episodes` and `truncated_episodes`.
- Standard errors and z-scores: `exp3_montecarlo/montecarlo_comparison.csv`.
- Per-episode data: `exp3_montecarlo/<mission>/<bXXX>/results/<policy>/episodes.csv`.
- Selected policies: `exp3_montecarlo/<mission>/<bXXX>/policies/`.
