# Report tables: P2 under the reward-based formulation

Environment `grid_onediag.yaml`. P2 maximizes the probability of success without discounting (γ = 1): a reward of 1
on entering the accepting set, so the value of a policy is its success probability. The discounted value is
reported at γ = 0.95 for comparison with P1; P2 does not optimize it. All paths below are relative to
`evaluations/planners/P2/`.

## Table 1. Theoretical ranges over P2's optimal policy set (Experiment 1)

| Mission | Specification | Initial state (location, battery) | V2 | Success probability | Discounted value (γ = 0.95) | Expected energy | Expected actions | Expected recharges | Unbounded by |
|---|---|---|---|---|---|---|---|---|---|
| M1 | `F at_CH2` | (CH, 100) | 1 | 1 | (0, 0.95] | [30, ∞) | [2, ∞) | [0, ∞) | energy_cycle (1 EC) |
| M2 | `F at_A` | (E, 100) | 1 | 1 | (0, 0.9025] | [24, ∞) | [3, ∞) | [0, ∞) | energy_cycle (1 EC) |
| M3 | `F at_F` | (B, 50) | 1 | 1 | (0, 0.8799] | [42, ∞) | [3.5, ∞) | [0.25, ∞) | energy_cycle (1 EC) |
| M4 | `F at_CH2` | (A, 100) | 1 | 1 | (0, 0.8574] | [46, ∞) | [4, ∞) | [0, ∞) | energy_cycle (1 EC) |
| M5 | `F(at_A & F at_CH)` | (CH2, 25) | 1 | 1 | (0, 0.7351] | [62, ∞) | [7, ∞) | [1, ∞) | energy_cycle (2 EC) |

P2's optimal set is every stationary randomized policy that uses only reachability-optimal actions and attains
V2(x₀). A single value means the metric is the same for every optimal policy. [a, b] means both bounds are
attained. (0, … means the infimum is approached but not attained. …, ∞) means unbounded: the set contains
policies that repeat an energy-consuming loop (EC = end component, here a charger round trip) for as long as
they like before finishing, without lowering the success probability. All five sets are certified, and V2 equals
an independent maximum-success LP in every mission.

The minimum-energy policies also have the fewest expected actions, except in M3: there they need 4 expected
actions, against P2's minimum of 3.5.

**Source.** `exp1_tradeoff_ranges/summary.csv`: columns `<metric>_lower`, `<metric>_upper`, `<metric>_range`,
`<metric>_unbounded_by`, `V2`, `V2_lp`, `ec_*`, `certified`, `minE_actions_min`.

**Cross-checks.** The ranges are identical in:
- `exp2_scenario_analysis/scenarios.csv`;
- `exp3_montecarlo/<mission>/<bXXX>/theory/ranges.csv`.

## Table 2. Global theoretical scenario analysis (Experiment 2)

| Quantity | Value |
|---|---|
| Scenarios (245 formulas × 9 locations × 4 batteries) | 8,820 |
| Comparable scenarios | 8,193 (92.9%) |
| Excluded: initially satisfied / initially violated / infeasible | 324 (3.7%) / 288 (3.3%) / 15 (0.2%) |
| Certified (P2's optimal actions numerically separated) | 8,193 / 8,193 (100%) |
| V2 equal to the independent maximum-success LP | 8,193 / 8,193 (100%; largest gap 6.7e-16) |
| **Unboundedness of P2's optimal set** (share of comparable scenarios) | |
| Expected energy unbounded | 7,858 (95.9%) |
| Expected actions unbounded | 7,866 (96.0%) |
| Expected recharges unbounded | 7,866 (96.0%) |
| Energy-consuming end component in the set (theoretical condition for P2_cycle) | 7,858 (95.9%) |
| Only zero-energy loops (actions unbounded, energy bounded) | 8 (0.1%) |
| Bounded in every metric | 327 (4.0%) |
| **Variability within P2's optimal set** | |
| Expected energy varies | 7,937 (96.9%) |
| Expected energy varies within a bounded range | 79 (1.0%) |
| Bounded energy spread, over those 79: median / 90th percentile / max | 32.0 / 61.6 / 83.1 units; 61.4% / 82.4% / 91.2% of the maximum |
| Discounted value (γ = 0.95) varies / has infimum 0 | 7,945 (97.0%) / 7,856 (95.9%) |
| **Trade-offs among P2's optimal policies** | |
| Minimum energy incompatible with minimum expected actions | 894 (10.9%); extra actions: median 0.41, max 3 |
| Minimum energy incompatible with maximum success | none possible: success is fixed at V2 over the set |
| **Recharges and risk** | |
| Every P2 policy recharges | 3,979 (48.6%) |
| V2 < 1 (failure unavoidable under every policy) | 687 (8.4%); V2 median 0.75, max 0.95 |

**Sources.**
- `exp2_scenario_analysis/summary.csv`: rows `status_*`, `certified`, `v2_lp_check` and `p2_*`, with columns
  `count`, `denominator`, `percent`, `median`, `p90` and `max`.
- Per-scenario values: `exp2_scenario_analysis/scenarios.csv`.
- Raw search output: `exp2_scenario_analysis/raw_search/scenarios.csv`.

### Table 2b (optional). By mission family and initial battery

Values are percentages of the comparable scenarios in each group. The median bounded energy spread is over the
scenarios whose energy varies within a bounded range ("–": no such scenario).

| Group | Comparable | Energy unbounded | Energy varies, bounded | Bounded in every metric | Min E vs min actions | Every policy recharges | V2 < 1 | Median bounded energy spread |
|---|---|---|---|---|---|---|---|---|
| All | 8,193 | 95.9 | 1.0 | 4.0 | 10.9 | 48.6 | 8.4 | 61.4% |
| Single `F at_X` | 288 | 93.1 | 1.0 | 6.9 | 3.1 | 22.2 | 7.3 | 61.4% |
| Ordered `F(at_X & F at_Y)` | 2,592 | 99.0 | 0.1 | 1.0 | 12.1 | 52.9 | 8.2 | 61.4% |
| Unordered `F at_X & F at_Y` | 1,296 | 98.0 | 0.2 | 2.0 | 9.6 | 42.0 | 8.1 | 61.4% |
| Delivery `F(at_X & F(at_Y & F at_CH))` | 2,016 | 99.9 | 0.0 | 0.1 | 19.4 | 77.0 | 8.3 | – |
| Restricted `!at_X U at_Y` | 2,001 | 87.0 | 3.5 | 12.6 | 2.8 | 22.4 | 9.0 | 61.9% |
| Battery 25 | 2,037 | 90.6 | 0.0 | 9.3 | 9.2 | 85.4 | 32.8 | – |
| Battery 50 | 2,052 | 96.2 | 1.8 | 3.7 | 10.3 | 62.3 | 0.8 | 61.4% |
| Battery 75 | 2,052 | 98.0 | 1.3 | 1.9 | 13.9 | 32.9 | 0.1 | 63.5% |
| Battery 100 | 2,052 | 98.8 | 0.8 | 1.1 | 10.2 | 14.0 | 0.0 | 74.1% |

**Source.** `exp2_scenario_analysis/breakdown.csv`: columns `*_pct` and `p2_energy_spread_pct_median`.

## Table 3. Monte Carlo evaluation of P2_minE and P2_cycle (Experiment 3)

Each policy was run for 1,000 episodes with seed 0 and an action limit of 1,000; no episode was truncated.

- `P2_minE` is the minimum-energy policy of P2's set (fewest expected actions among those).
- `P2_cycle` is P2_minE diverted into an energy-consuming charger cycle, which it leaves with probability ε = 0.1 on
  each visit. It is a representative of the unbounded part of the set, not a bound.

How to read a cell: `mean (99% CI) [exact value]`.
- Success uses a Wilson score interval.
- The other metrics use mean ± 2.576·s/√n.
- When the CI shows only one number, every episode had the same value.
- Every metric is averaged over all episodes, successful or not.

| Mission | Policy | Success | Discounted value | Energy | Actions | Recharges |
|---|---|---|---|---|---|---|
| M1 | P2_minE | 1.000 (0.993–1.000) [1.000] | 0.950 (0.950) [0.950] | 29.97 (29.62–30.33) [30.00] | 2.00 (2.00) [2.00] | 0.00 (0.00) [0.00] |
| M1 | P2_cycle | 1.000 (0.993–1.000) [1.000] | 0.413 (0.389–0.438) [0.416] | 177.37 (164.30–190.45) [174.00] | 29.58 (27.14–32.01) [29.00] | 9.19 (8.38–10.00) [9.00] |
| M2 | P2_minE | 1.000 (0.993–1.000) [1.000] | 0.902 (0.902) [0.902] | 24.07 (23.79–24.34) [24.00] | 3.00 (3.00) [3.00] | 0.00 (0.00) [0.00] |
| M2 | P2_cycle | 1.000 (0.993–1.000) [1.000] | 0.430 (0.405–0.454) [0.428] | 152.92 (140.76–165.08) [153.60] | 28.05 (25.77–30.33) [28.20] | 8.95 (8.18–9.71) [9.00] |
| M3 | P2_minE | 1.000 (0.993–1.000) [1.000] | 0.857 (0.857) [0.857] | 42.38 (41.18–43.58) [42.00] | 4.00 (4.00) [4.00] | 1.00 (1.00) [1.00] |
| M3 | P2_cycle | 1.000 (0.993–1.000) [1.000] | 0.373 (0.351–0.396) [0.375] | 189.82 (176.73–202.92) [186.00] | 31.58 (29.14–34.01) [31.00] | 10.19 (9.38–11.00) [10.00] |
| M4 | P2_minE | 1.000 (0.993–1.000) [1.000] | 0.857 (0.857) [0.857] | 46.23 (45.80–46.66) [46.00] | 4.00 (4.00) [4.00] | 0.00 (0.00) [0.00] |
| M4 | P2_cycle | 1.000 (0.993–1.000) [1.000] | 0.399 (0.376–0.423) [0.407] | 415.71 (380.06–451.37) [402.40] | 30.03 (27.61–32.45) [29.20] | 9.28 (8.47–10.09) [9.00] |
| M5 | P2_minE | 1.000 (0.993–1.000) [1.000] | 0.735 (0.735) [0.735] | 62.10 (61.61–62.59) [62.00] | 7.00 (7.00) [7.00] | 1.00 (1.00) [1.00] |
| M5 | P2_cycle | 1.000 (0.993–1.000) [1.000] | 0.320 (0.301–0.339) [0.322] | 466.96 (431.20–502.72) [458.00] | 34.58 (32.14–37.01) [34.00] | 10.19 (9.38–11.00) [10.00] |

**Notes.**
- P2_cycle was constructed in all five missions (`exp3_montecarlo/cycle_status.csv`, status `constructed`).
- Within each mission, the two policies share the random numbers (same seed).
- All 50 exact values (10 distinct policies × 5 metrics) lie inside their 99% CIs; the largest |z| is 1.37.

**Sources.**
- `exp3_montecarlo/summary.csv`: columns `<metric>_mean`, `<metric>_std`, `<metric>_ci99_low`,
  `<metric>_ci99_high`, `<metric>_theory`, `episodes` and `truncated_episodes`.
- Standard errors and z-scores: `exp3_montecarlo/montecarlo_comparison.csv`.
- Per-episode data: `exp3_montecarlo/<mission>/<bXXX>/results/<policy>/episodes.csv`.
- Selected policies: `exp3_montecarlo/<mission>/<bXXX>/policies/`; cycle construction:
  `exp3_montecarlo/cycle_status.csv`.
