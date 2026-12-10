# Global theoretical scenario analysis (P1, reward-based formulation)

All 8,820 scenarios of the optimal policy-set search: environment `grid_onediag.yaml`, γ = 0.95, 245 LTL formulas × 9 initial locations × 4 initial battery levels (25, 50, 75, 100). For each scenario, the exact range of each metric over P1's set of discounted-reachability-optimal stationary (randomized) policies (infinite horizon; no simulation). Raw source: `evaluations/reward_based/P1/exp2_scenario_analysis/raw_search/`.

**Formulation.** Reward R = 1 on entering the accepting set (accepting DFA state, no physical failure), 0 otherwise; zero terminal continuation values; V^π = E[Σ_t γ^t r_t] = E[γ^(T−1) 1{success}].

| Family | Template | Formulas |
|---|---|---|
| single | `F at_X` | 9 |
| ordered | `F(at_X & F at_Y)` | 72 |
| unordered | `F at_X & F at_Y` | 36 |
| delivery | `F(at_X & F(at_Y & F at_CH))` | 56 |
| restricted | `!at_X U at_Y` | 72 |

## Scenario status

| Status | Scenarios | Share |
|---|---|---|
| Status: comparative | 8,193 / 8,820 | 92.9% |
| Status: initially_satisfied | 324 / 8,820 | 3.7% |
| Status: initially_violated | 288 / 8,820 | 3.3% |
| Status: infeasible | 15 / 8,820 | 0.2% |
| Status: error | 0 / 8,820 | 0.0% |

Initially satisfied, initially violated and infeasible scenarios are reported separately and excluded from the analysis. All findings below are over the 8,193 comparable scenarios.

## Main findings

| Finding | Scenarios | Share |
|---|---|---|
| Success varies within P1's set | 1 / 8,193 | 0.0% |
| Energy varies within P1's set | 3,621 / 8,193 | 44.2% |
| Material energy spread | 3,371 / 8,193 | 41.1% |
| Actions vary | 469 / 8,193 | 5.7% |
| Recharges vary | 468 / 8,193 | 5.7% |
| Trade-off: min energy vs min actions | 9 / 8,193 | 0.1% |
| Trade-off: min energy vs max success | 0 / 8,193 | 0.0% |
| Some P1 policy recharges | 3,626 / 8,193 | 44.3% |
| Every P1 policy recharges | 3,625 / 8,193 | 44.2% |
| P1 accepts a failure risk | 2,335 / 8,193 | 28.5% |
| P1 bounded in every metric | 8,193 / 8,193 | 100.0% |

### Magnitudes

| Quantity | Scenarios | Median | 90th pct | Max |
|---|---|---|---|---|
| Energy spread within P1's set (max - min, energy units) | 3,621 | 7 | 21 | 59.28 |
| Energy spread within P1's set (% of max) | 3,621 | 13.46 | 38.64 | 56.76 |
| Success spread within P1's set (max - min) | 1 | 0.03 | 0.03 | 0.03 |
| Expected-actions spread within P1's set (max - min) | 469 | 0.03 | 0.03 | 0.75 |
| Extra expected actions needed by the min-energy policies | 9 | 0.01125 | 0.198 | 0.75 |
| Success given up by the min-energy policies | 0 | – | – | – |

## By family and initial battery

Share of comparable scenarios (%). Full table: `breakdown.csv`.

| Group | Comparable | Energy varies | Material energy spread | Success varies | Actions vary | Min E vs min actions | Min E vs max success | Every policy recharges | Median energy spread (%) |
|---|---|---|---|---|---|---|---|---|---|
| all | 8,193 | 44.2 | 41.14 | 0.01 | 5.72 | 0.11 | 0.0 | 44.25 | 13.5 |
| single | 288 | 30.56 | 30.56 | 0.0 | 1.74 | 0.0 | 0.0 | 18.75 | 23.3 |
| ordered | 2,592 | 49.31 | 47.03 | 0.0 | 6.21 | 0.0 | 0.0 | 47.99 | 13.5 |
| unordered | 1,296 | 44.44 | 43.21 | 0.0 | 4.17 | 0.08 | 0.0 | 38.81 | 18.5 |
| delivery | 2,016 | 61.46 | 52.88 | 0.05 | 10.66 | 0.4 | 0.0 | 71.63 | 10.2 |
| restricted | 2,001 | 21.99 | 21.89 | 0.0 | 1.7 | 0.0 | 0.0 | 18.99 | 23.3 |
| battery 25 | 2,037 | 43.3 | 40.06 | 0.0 | 11.49 | 0.0 | 0.0 | 81.98 | 9.75 |
| battery 50 | 2,052 | 42.11 | 38.65 | 0.0 | 6.92 | 0.1 | 0.0 | 57.26 | 11.7 |
| battery 75 | 2,052 | 42.45 | 39.04 | 0.0 | 3.36 | 0.24 | 0.0 | 27.63 | 13.5 |
| battery 100 | 2,052 | 48.93 | 46.83 | 0.05 | 1.17 | 0.1 | 0.0 | 10.38 | 16.7 |

## Interpretation

1. **P1 does not determine energy.** In 44.2% of comparable scenarios, equally optimal P1 policies consume different expected energy (41.1% with a material spread, ≥ 1 unit and ≥ 2%). Where energy varies, the spread is a median 13.5% of the most expensive optimal policy's energy (90th percentile 38.6%, up to 56.8%).
2. **Other metrics.** Success varies within P1's set in 0.0% of scenarios, expected actions in 5.7%, expected recharges in 5.7%. The discounted value is fixed by definition.
3. **Lexicographic trade-offs.** In 0.1% of scenarios no P1 policy attains both P1's minimum energy and its minimum expected actions; in 0.0% none attains both the minimum energy and the maximum success.
4. **Boundedness.** P1 is bounded in every metric in 100.0% of scenarios: its optimal set has no end component, as the theory requires (a closed nonterminal class earns no reward, so it would have value 0).
5. **Recharges and risk.** Some P1 policy recharges in 44.3% of scenarios, every one does in 44.2%; P1's maximum success is below 1 in 28.5% (this does not say whether the risk could be avoided: maximum success probability is not computed here).

## Plots

- `plots/prevalence`: share of scenarios showing each property of P1's optimal set.
- `plots/by_battery`, `plots/by_family`: the three headline trade-offs by initial battery and mission family.
- `plots/magnitudes`: distributions of the energy spread and of the success spread within P1's set.
PNG and PDF versions of each.

## Definitions and numerical certification

**Bounds** (`scenarios.csv`, per metric): `lower`, `upper` and their status. `attained`: some optimal policy achieves it. `not attained`: approached arbitrarily closely but never reached. `unbounded` (upper = inf): no finite bound.

**Certification.** `P1_certified` (raw `mask_separated`): the set of optimal actions is separated, i.e. every excluded action is worse than the optimum by more than 1,000 times the numerical tolerance, so no near-optimal action could have been misclassified. `P1_mask_min_excluded_gap` is the smallest such gap and `P1_mask_max_included_deficit` the largest deficit of an included action. 8,193 of 8,193 comparable scenarios are certified.

**Consistency.** Every comparable scenario passed four identities implied by the definitions (P1's discounted value is fixed and equals V*, its minimum energy equals the minimum-energy face LP, every metric is bounded, and the discounted value does not exceed the success probability); there were no errors. The five Experiment-1 missions have identical ranges here (5 checked).

**Flag definitions** (column names in `scenarios.csv`, rows of `summary.csv`):

- `p1_success_variable`: P1's optimal set contains policies with different success probabilities.
- `p1_energy_variable`: P1's optimal set contains policies with different expected energy.
- `p1_energy_spread_material`: P1's max energy - min energy >= 1 unit and >= 2% of the max.
- `p1_actions_variable`: P1's expected actions are not fixed.
- `p1_recharges_variable`: P1's expected recharges are not fixed.
- `p1_energy_actions_tradeoff`: no P1 policy attains both the minimum energy and the minimum expected actions of P1's set.
- `p1_energy_success_tradeoff`: no P1 policy attains both the minimum energy and the maximum success of P1's set.
- `p1_recharges`: P1's maximum expected recharges are positive.
- `p1_necessary_recharges`: P1's minimum expected recharges are positive.
- `p1_success_below_one`: P1's maximum success over its set is below 1 (whether the risk is avoidable is not assessed here).
- `p1_bounded`: no metric is unbounded over P1's set.
- `p1_energy_spread`: energy spread within p1's set (max - min, energy units).
- `p1_energy_spread_pct`: energy spread within p1's set (% of max).
- `p1_success_spread`: success spread within p1's set (max - min).
- `p1_actions_spread`: expected-actions spread within p1's set (max - min).
- `p1_energy_actions_gap`: extra expected actions needed by the min-energy policies.
- `p1_energy_success_gap`: success given up by the min-energy policies.
- Tolerance for strict comparisons: 1e-09.
