# Global theoretical scenario analysis (P4, reward-based formulation)

All 8,820 scenarios of the optimal policy-set search: environment `grid_onediag.yaml`, γ = 0.95, 245 LTL formulas × 9 initial locations × 4 initial battery levels (25, 50, 75, 100). For each scenario, the exact range of each metric over P4's set of optimal stationary (randomized) policies (infinite horizon; no simulation), and P4's energy against P1's. Raw source: `evaluations/planners/P4/exp2_scenario_analysis/raw_search/`.

**Formulation.** P4 keeps P1's optimal discounted reachability V* and minimizes the expected total energy from x₀ over the undiscounted occupation measures restricted to P1's certified optimal actions A*_d. Its optimal set is P1's minimum-energy face; its policy is the normalized optimal occupation measure (computed per scenario from x₀).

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

### Within P4's optimal set (same protocol as P1 and P2)

| Finding | Scenarios | Share |
|---|---|---|
| Success varies within P4's set | 0 / 8,193 | 0.0% |
| Energy varies within P4's set | 0 / 8,193 | 0.0% |
| Actions vary | 0 / 8,193 | 0.0% |
| Recharges vary | 0 / 8,193 | 0.0% |
| Trade-off: min energy vs min actions | 0 / 8,193 | 0.0% |
| Trade-off: min energy vs max success | 0 / 8,193 | 0.0% |
| Some P4 policy recharges | 3,625 / 8,193 | 44.2% |
| Every P4 policy recharges | 3,625 / 8,193 | 44.2% |
| P4 accepts a failure risk | 2,335 / 8,193 | 28.5% |
| P4 bounded in every metric | 8,193 / 8,193 | 100.0% |

### P4 against P1 (additional results)

| Finding | Scenarios | Share |
|---|---|---|
| P4 saves energy vs P1's returned policy | 1,698 / 8,193 | 20.7% |
| Material saving vs P1's returned policy | 1,617 / 8,193 | 19.7% |
| P1's returned policy is already energy-optimal | 6,495 / 8,193 | 79.3% |
| P4 saves energy vs P1's worst optimal policy | 3,621 / 8,193 | 44.2% |
| Material saving vs P1's worst optimal policy | 3,371 / 8,193 | 41.1% |
| Success differs from P1's returned policy | 1 / 8,193 | 0.0% |

### Magnitudes

| Quantity | Scenarios | Median | 90th pct | Max |
|---|---|---|---|---|
| Energy saved vs P1's worst optimal policy (energy units) | 3,621 | 7 | 21 | 59.28 |
| Energy saved vs P1's worst optimal policy (% of its energy) | 3,621 | 13.46 | 38.64 | 56.76 |
| Energy saved vs P1's returned policy (energy units) | 1,698 | 7 | 21 | 42 |
| Energy saved vs P1's returned policy (% of its energy) | 1,698 | 11.67 | 38.64 | 56.76 |
| Expected-actions spread within P4's set (max - min) | 0 | – | – | – |

## By family and initial battery

Share of comparable scenarios (%). Full table: `breakdown.csv`.

| Group | Comparable | Actions vary | Every policy recharges | Success < 1 | Saves vs P1 worst | Material vs P1 worst | Saves vs P1 returned | Material vs P1 returned | Median saving vs P1 worst (%) |
|---|---|---|---|---|---|---|---|---|---|
| all | 8,193 | 0.0 | 44.25 | 28.5 | 44.2 | 41.14 | 20.73 | 19.74 | 13.5 |
| single | 288 | 0.0 | 18.75 | 19.79 | 30.56 | 30.56 | 11.81 | 11.81 | 23.3 |
| ordered | 2,592 | 0.0 | 47.99 | 28.28 | 49.31 | 47.03 | 23.42 | 22.22 | 13.5 |
| unordered | 1,296 | 0.0 | 38.81 | 24.15 | 44.44 | 43.21 | 19.68 | 18.83 | 18.5 |
| delivery | 2,016 | 0.0 | 71.63 | 40.38 | 61.46 | 52.88 | 30.9 | 28.97 | 10.2 |
| restricted | 2,001 | 0.0 | 18.99 | 20.89 | 21.99 | 21.89 | 8.95 | 8.95 | 23.3 |
| battery 25 | 2,037 | 0.0 | 81.98 | 52.82 | 43.3 | 40.06 | 16.84 | 15.95 | 9.75 |
| battery 50 | 2,052 | 0.0 | 57.26 | 20.57 | 42.11 | 38.65 | 20.27 | 19.01 | 11.7 |
| battery 75 | 2,052 | 0.0 | 27.63 | 20.91 | 42.45 | 39.04 | 22.17 | 21.49 | 13.5 |
| battery 100 | 2,052 | 0.0 | 10.38 | 19.88 | 48.93 | 46.83 | 23.59 | 22.47 | 16.7 |

## Interpretation

1. **P4 determines the behaviour.** Over P4's optimal set, success varies in 0.0% of scenarios, energy in 0.0%, expected actions in 0.0% and recharges in 0.0%; the minimum-energy policies miss P4's minimum actions in 0.0% and its maximum success in 0.0%. P4 is bounded in every metric in 100.0%.
2. **Energy saved against P1's set.** P4 consumes less than P1's most expensive optimal policy in 44.2% of scenarios (41.1% materially, ≥ 1 unit and ≥ 2%); where it does, the saving is median 13.5, 90th percentile 38.6, max 56.8 % of that policy's energy. This equals P1's energy spread (Experiment 2 of P1).
3. **Energy saved against the policy P1 returns.** P1's greedy tie-break happens to return a minimum-energy policy in 79.3% of scenarios; P4 saves energy in 20.7% (19.7% materially), by median 11.7, 90th percentile 38.6, max 56.8 % of the returned policy's energy where it does.
4. **Same reachability, same risk.** P4 keeps P1's discounted value V* in every scenario. Its success probability differs from that of P1's returned policy in 1 scenario(s) (where success varies within P1's set, discounted value being equal); P4's maximum success is below 1 in 28.5%, as for P1.
5. **Recharges.** Some P4 policy recharges in 44.2% of scenarios, every one does in 44.2%.

## Plots

- `plots/prevalence`: share of scenarios showing each property (within P4's set and against P1).
- `plots/by_battery`, `plots/by_family`: material savings against P1's worst and returned policies, and necessary recharges, by initial battery and mission family.
- `plots/magnitudes`: distributions of the relative energy saved against P1's worst and returned policies.
PNG and PDF versions of each.

## Definitions and numerical certification

**Bounds** (`scenarios.csv`, per metric): `lower`, `upper` and their status, as for P1.

**Certification.** `P4_certified` (raw `mask_separated`): P4's minimum-energy face is separated (every excluded A*_d action has a reduced cost above 1,000 times the tolerance), on top of P1's certified A*_d. 8,193 of 8,193 comparable scenarios are certified.

**Consistency.** In every comparable scenario the planner was run from x₀ and its own checks passed (its normalized policy uses only A*_d, terminates, keeps V*(x₀), and its exact energy equals the LP optimum and does not exceed that of P1's returned policy); the LP optimum equals P1's minimum energy (computed independently over P1's set), and the identities of P4's set hold (energy and discounted value fixed, discounted value = V*, every metric bounded, discounted value ≤ success, minimum energy = the planner's LP and policy energy). The normalized policy randomized at some state in 0 scenario(s); there were no errors. The five Experiment-1 missions have identical ranges here (5 checked).

**Flag definitions** (column names in `scenarios.csv`, rows of `summary.csv`):

- `p4_success_variable`: P4's optimal set contains policies with different success probabilities.
- `p4_energy_variable`: P4's optimal set contains policies with different expected energy (impossible by definition).
- `p4_actions_variable`: P4's expected actions are not fixed.
- `p4_recharges_variable`: P4's expected recharges are not fixed.
- `p4_energy_actions_tradeoff`: no P4 policy attains both the minimum energy and the minimum expected actions of P4's set.
- `p4_energy_success_tradeoff`: no P4 policy attains both the minimum energy and the maximum success of P4's set.
- `p4_recharges`: P4's maximum expected recharges are positive.
- `p4_necessary_recharges`: P4's minimum expected recharges are positive.
- `p4_success_below_one`: P4's maximum success over its set is below 1 (whether the risk is avoidable is not assessed here).
- `p4_bounded`: no metric is unbounded over P4's set.
- `p4_saves_vs_p1_returned`: P4's energy is below that of the policy the P1 planner returns (relative tolerance 1e-6).
- `p4_saves_material_vs_p1_returned`: the saving against P1's returned policy is >= 1 unit and >= 2% of that policy's energy.
- `p1_returned_energy_optimal`: the policy the P1 planner returns has P4's (minimum) energy.
- `p4_saves_vs_p1_worst`: P4's energy is below the maximum energy over P1's optimal set.
- `p4_saves_material_vs_p1_worst`: the saving against P1's most expensive optimal policy is >= 1 unit and >= 2% of its energy.
- `p4_success_differs_p1_returned`: P4's success probability differs from that of the policy the P1 planner returns.
- `p4_saving_vs_p1_worst`: energy saved vs P1's worst optimal policy (energy units).
- `p4_saving_vs_p1_worst_pct`: energy saved vs P1's worst optimal policy (% of its energy).
- `p4_saving_vs_p1_returned`: energy saved vs P1's returned policy (energy units).
- `p4_saving_vs_p1_returned_pct`: energy saved vs P1's returned policy (% of its energy).
- `p4_actions_spread`: expected-actions spread within P4's set (max - min).
- Tolerance for strict comparisons: 1e-09.
