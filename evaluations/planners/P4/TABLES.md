# Report tables: P4 under the reward-based formulation

Environment `grid_onediag.yaml`, discount γ = 0.95. P4 keeps P1's optimal discounted reachability V* (reward 1 on
entering the accepting set, so a success after n actions is worth γ^(n−1)) and minimizes the expected total
energy among those policies, over undiscounted occupation measures. All paths below are relative to
`evaluations/planners/P4/`.

## Table 1. Theoretical ranges over P4's optimal policy set (Experiment 1)

| Mission | Specification | Initial state (location, battery) | Success probability | Discounted value | Expected energy | Expected actions | Expected recharges | P1 returned energy | P1 set energy | Saved vs P1 returned / worst |
|---|---|---|---|---|---|---|---|---|---|---|
| M1 | `F at_CH2` | (CH, 100) | 0.97 | 0.97 | 17.55 | 1 | 0 | 17.55 | [17.55, 17.55] | 0 / 0 |
| M2 | `F at_A` | (E, 100) | 1 | 0.9025 | 24 | 3 | 0 | 45 | [24, 45] | 21 / 21 |
| M3 | `F at_F` | (B, 50) | 1 | 0.8799 | 43.5 | 3.5 | 0.5 | 43.5 | [43.5, 45] | 0 / 1.5 |
| M4 | `F at_CH2` | (A, 100) | 0.97 | 0.8754 | 33.07 | 3 | 0 | 33.07 | [33.07, 53.44] | 0 / 20.37 |
| M5 | `F(at_A & F at_CH)` | (CH2, 25) | 0.97 | 0.7506 | 46.34 | 5.85 | 0.97 | 46.34 | [46.34, 87.08] | 0 / 40.74 |

A single value means the metric is the same for every optimal policy; every metric is fixed over P4's set in
all five missions. Exact, infinite horizon. All five sets are certified. *P1 returned energy* is the energy of the
policy the P1 planner returns (its tie-break); *P1 set energy* is the range over P1's optimal set. The last column
gives the energy P4 saves against each.

**Source.** `exp1_tradeoff_ranges/summary.csv`: columns `<metric>_lower`, `<metric>_upper`, `<metric>_range`,
`certified`, `lp_objective`, `P1_returned_energy`, `P1_set_energy_lo`, `P1_set_energy_hi`, `saving_vs_P1_returned`,
`saving_vs_P1_worst`.

**Cross-checks.** The ranges are identical in:
- `exp2_scenario_analysis/scenarios.csv`;
- `exp3_montecarlo/<mission>/<bXXX>/theory/ranges.csv`.

## Table 2. Global theoretical scenario analysis (Experiment 2)

| Quantity | Value |
|---|---|
| Scenarios (245 formulas × 9 locations × 4 batteries) | 8,820 |
| Comparable scenarios | 8,193 (92.9%) |
| Excluded: initially satisfied / initially violated / infeasible | 324 (3.7%) / 288 (3.3%) / 15 (0.2%) |
| Certified (P4's minimum-energy face numerically separated) | 8,193 / 8,193 (100%) |
| **Variability within P4's optimal set** (share of comparable scenarios) | |
| Success probability varies | 0 (0%) |
| Expected energy varies | 0 (0%) |
| Expected actions vary | 0 (0%) |
| Expected recharges vary | 0 (0%) |
| Bounded in every metric | 8,193 (100%) |
| **Trade-offs among P4's optimal policies** | |
| Minimum energy incompatible with minimum expected actions | 0 (0%) |
| Minimum energy incompatible with maximum success | 0 (0%) |
| **Recharges and risk** | |
| Every P4 policy recharges | 3,625 (44.2%) |
| P4's maximum success below 1 | 2,335 (28.5%) |
| **P4 against P1 (additional results)** | |
| P4 saves energy against P1's most expensive optimal policy | 3,621 (44.2%); material (≥ 1 unit and ≥ 2%): 3,371 (41.1%) |
| Saving against P1's most expensive optimal policy: median / 90th percentile / max | 7.0 / 21.0 / 59.3 units; 13.5% / 38.6% / 56.8% |
| P4 saves energy against the policy the P1 planner returns | 1,698 (20.7%); material: 1,617 (19.7%) |
| Saving against P1's returned policy: median / 90th percentile / max | 7.0 / 21.0 / 42.0 units; 11.7% / 38.6% / 56.8% |
| The P1 planner's returned policy is already energy-optimal | 6,495 (79.3%) |
| Success differs from P1's returned policy | 1 (0.01%): `F(at_CH2 & F(at_C & F at_CH))` from (D, 100), success 1 against 0.97 |

**Sources.**
- `exp2_scenario_analysis/summary.csv`: rows `status_*`, `certified`, `p4_*` and `p1_returned_energy_optimal`,
  with columns `count`, `denominator`, `percent`, `median`, `p90` and `max`.
- Per-scenario values: `exp2_scenario_analysis/scenarios.csv` (including `P1_returned_energy`, `P1_set_energy_lo`,
  `P1_set_energy_hi`).
- Raw search output: `exp2_scenario_analysis/raw_search/scenarios.csv`.

### Table 2b (optional). By mission family and initial battery

Values are percentages of the comparable scenarios in each group. The median saving is relative to P1's most
expensive optimal policy, over the scenarios where P4 saves energy against it.

| Group | Comparable | Every policy recharges | Success < 1 | Saves vs P1 worst | Material vs P1 worst | Saves vs P1 returned | Material vs P1 returned | Median saving vs P1 worst |
|---|---|---|---|---|---|---|---|---|
| All | 8,193 | 44.2 | 28.5 | 44.2 | 41.1 | 20.7 | 19.7 | 13.5% |
| Single `F at_X` | 288 | 18.8 | 19.8 | 30.6 | 30.6 | 11.8 | 11.8 | 23.3% |
| Ordered `F(at_X & F at_Y)` | 2,592 | 48.0 | 28.3 | 49.3 | 47.0 | 23.4 | 22.2 | 13.5% |
| Unordered `F at_X & F at_Y` | 1,296 | 38.8 | 24.1 | 44.4 | 43.2 | 19.7 | 18.8 | 18.5% |
| Delivery `F(at_X & F(at_Y & F at_CH))` | 2,016 | 71.6 | 40.4 | 61.5 | 52.9 | 30.9 | 29.0 | 10.2% |
| Restricted `!at_X U at_Y` | 2,001 | 19.0 | 20.9 | 22.0 | 21.9 | 8.9 | 8.9 | 23.3% |
| Battery 25 | 2,037 | 82.0 | 52.8 | 43.3 | 40.1 | 16.8 | 15.9 | 9.7% |
| Battery 50 | 2,052 | 57.3 | 20.6 | 42.1 | 38.6 | 20.3 | 19.0 | 11.7% |
| Battery 75 | 2,052 | 27.6 | 20.9 | 42.5 | 39.0 | 22.2 | 21.5 | 13.5% |
| Battery 100 | 2,052 | 10.4 | 19.9 | 48.9 | 46.8 | 23.6 | 22.5 | 16.7% |

**Source.** `exp2_scenario_analysis/breakdown.csv`: columns `*_pct` and `p4_saving_vs_p1_worst_pct_median`.

## Table 3. Monte Carlo evaluation of P4_minA and P4_maxA (Experiment 3)

Each policy was run for 1,000 episodes with seed 0 and an action limit of 1,000; no episode was truncated.

How to read a cell: `mean (99% CI) [exact value]`.
- Success uses a Wilson score interval.
- The other metrics use mean ± 2.576·s/√n.
- When the CI shows only one number, every episode had the same value.
- Every metric is averaged over all episodes, successful or not.

| Mission | Policy | Success | Discounted value | Energy | Actions | Recharges |
|---|---|---|---|---|---|---|
| M1 | P4_minA = P4_maxA | 0.972 (0.955–0.983) [0.970] | 0.972 (0.959–0.985) [0.970] | 17.38 (16.24–18.52) [17.55] | 1.000 (1.000) [1.000] | 0.000 (0.000) [0.000] |
| M2 | P4_minA = P4_maxA | 1.000 (0.993–1.000) [1.000] | 0.902 (0.902) [0.902] | 24.07 (23.79–24.34) [24.00] | 3.000 (3.000) [3.000] | 0.000 (0.000) [0.000] |
| M3 | P4_minA = P4_maxA | 1.000 (0.993–1.000) [1.000] | 0.880 (0.878–0.882) [0.880] | 43.88 (42.98–44.78) [43.50] | 3.495 (3.454–3.536) [3.500] | 0.495 (0.454–0.536) [0.500] |
| M4 | P4_minA = P4_maxA | 0.966 (0.948–0.978) [0.970] | 0.872 (0.858–0.885) [0.875] | 33.43 (32.38–34.47) [33.07] | 3.000 (3.000) [3.000] | 0.000 (0.000) [0.000] |
| M5 | P4_minA = P4_maxA | 0.968 (0.950–0.980) [0.970] | 0.749 (0.738–0.760) [0.751] | 46.46 (46.01–46.91) [46.34] | 5.840 (5.768–5.912) [5.850] | 0.968 (0.954–0.982) [0.970] |

**Notes.**
- **The selections coincide.** Expected actions are fixed over P4's set in all five missions, so P4_minA and
  P4_maxA are the same policy and were simulated once per mission (5 distinct policies, 10 selections).
- **P4 = P1_minE.** In every mission this policy is the same as P1_minE in P1's Experiment 3: the saved policies
  list the same action on every reachable state. It is also the P4 planner's own policy, the normalized optimal
  occupation measure (`exp3_montecarlo/coincidences.csv`). With the same seed, the 1,000 episodes are identical
  to P1_minE's, episode by episode, so this table repeats P1's P1_minE rows.
- All 25 exact values (5 distinct policies × 5 metrics) lie inside their 99% CIs; the largest |z| is 1.08.

**Sources.**
- `exp3_montecarlo/summary.csv`: columns `<metric>_mean`, `<metric>_std`, `<metric>_ci99_low`,
  `<metric>_ci99_high`, `<metric>_theory`, `episodes` and `truncated_episodes`.
- Standard errors and z-scores: `exp3_montecarlo/montecarlo_comparison.csv`.
- Per-episode data: `exp3_montecarlo/<mission>/<bXXX>/results/<policy>/episodes.csv`.
- Selected policies: `exp3_montecarlo/<mission>/<bXXX>/policies/`; coincidences: `exp3_montecarlo/coincidences.csv`.
